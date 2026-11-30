"""
Servidor Central AgrIoT (Flask + SQLite) - Raspberry Pi 3 Model B+.

Interliga os sensores e atuadores da pasta ~/agriot/raspberry/sensores:
  - bme280.py      -> Temperatura, Humidade do Ar, Pressão Atmosférica
  - ADC_1115.py    -> Humidade do Solo (sensor capacitivo em canal A0)
  - aquecimento.py -> Controlo do Relé / Aquecedor (Histerese ou manual)
  - ventoinha.py   -> Controlo PWM da ventoinha e Tacómetro (RPM)
  - oled_paginas.py / oled.py / oled_simples.py -> Visualização no ecrã OLED 128x64

Ciclo de controlo em tempo real: TS = 2.0 s (time.sleep(2)).
"""
import math
import os
import random
import secrets
import socket
import sqlite3
import sys
import threading
import time
from functools import wraps

from flask import Flask, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

# ------------------------------------------------------------ resolução de módulos
# Garante que os scripts de sensores no Raspberry Pi são encontrados e importados
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DIRETORIAS_BUSCA = [
    SCRIPT_DIR,
    os.path.join(SCRIPT_DIR, "sensores"),
    os.path.expanduser("~/agriot/raspberry/sensores"),
    os.path.expanduser("~/agriot/raspberry"),
]
for d in DIRETORIAS_BUSCA:
    if os.path.exists(d) and d not in sys.path:
        sys.path.insert(0, d)

# Importação dos módulos do Raspberry Pi com deteção automática
bme_mod = None
try:
    import bme280 as bme_mod
    print("[HW] Módulo bme280.py carregado com sucesso.")
except Exception as e:
    print(f"[HW] bme280.py não importado ({e}). Modo simulação ativo para BME280.")

adc_mod = None
try:
    import ADC_1115 as adc_mod
    print("[HW] Módulo ADC_1115.py carregado com sucesso.")
except Exception as e:
    print(f"[HW] ADC_1115.py não importado ({e}). Modo simulação ativo para ADC_1115.")

aquec_mod = None
try:
    import aquecimento as aquec_mod
    print("[HW] Módulo aquecimento.py carregado com sucesso.")
except Exception as e:
    print(f"[HW] aquecimento.py não importado ({e}). Modo simulação ativo para aquecimento.")

vent_mod = None
try:
    import ventoinha as vent_mod
    print("[HW] Módulo ventoinha.py carregado com sucesso.")
except Exception as e:
    print(f"[HW] ventoinha.py não importado ({e}). Modo simulação ativo para ventoinha.")

oled_mod = None
for nome_oled in ("oled_paginas", "oled", "oled_simples"):
    try:
        oled_mod = __import__(nome_oled)
        print(f"[HW] Módulo {nome_oled}.py carregado com sucesso.")
        break
    except Exception:
        pass
if not oled_mod:
    print("[HW] Módulo OLED não detetado. Visualização no display ignorada.")


def obter_ip():
    """Obtém o IP ativo (Wi-Fi, Ethernet ou Tailscale) para mostrar no OLED e no terminal."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


DB = "agriot.db"
TS = 2.0  # período de controlo e amostragem em tempo real: time.sleep(2)
app = Flask(__name__)
tokens = {}
lock = threading.Lock()

# ------------------------------------------------------------ estado partilhado
estado = {"luz": False, "ventoinha": False, "aquecedor": False, "pid": False, "histerese": False}
params = {"setpoint": 28.0, "h": 2.0, "kp": 12.0, "ki": 0.4, "kd": 2.0}
ultima = {"temperatura": 24.0, "humidade_ar": 60.0, "humidade_solo": 40.0, "pressao": 1013.0}
vent = {"duty": 0.0, "rpm": 0}


# ------------------------------------------------------------ interface de hardware
class Hardware:
    V_SECO = 2.55      # tensão ao ar (sensor capacitivo seco)
    V_MOLHADO = 1.15   # tensão dentro de água (sensor molhado)

    def __init__(self):
        self.t = 24.0
        self.last = time.time()
        self.heater = False
        self.duty = 0.0

    @property
    def tem_bme(self):
        return bme_mod is not None

    @property
    def tem_adc(self):
        return adc_mod is not None

    @property
    def tem_aquec(self):
        return aquec_mod is not None

    @property
    def tem_vent(self):
        return vent_mod is not None

    @property
    def tem_oled(self):
        return oled_mod is not None

    def ler(self):
        t, h_ar, p, h_solo = None, None, None, None

        # 1. Leitura BME280 (temperatura, humidade do ar, pressão)
        if bme_mod:
            try:
                res = None
                for fn_name in ("ler", "read_data", "get_sensor_data", "ler_dados"):
                    if hasattr(bme_mod, fn_name):
                        res = getattr(bme_mod, fn_name)()
                        break
                if isinstance(res, dict):
                    t = res.get("temperatura") or res.get("temperature") or res.get("temp")
                    h_ar = res.get("humidade") or res.get("humidade_ar") or res.get("humidity")
                    p = res.get("pressao") or res.get("pressure")
                elif isinstance(res, (list, tuple)) and len(res) >= 3:
                    t, h_ar, p = res[0], res[1], res[2]

                if t is None and hasattr(bme_mod, "temperatura"):
                    attr = getattr(bme_mod, "temperatura")
                    t = attr() if callable(attr) else attr
                if h_ar is None and hasattr(bme_mod, "humidade"):
                    attr = getattr(bme_mod, "humidade")
                    h_ar = attr() if callable(attr) else attr
                if p is None and hasattr(bme_mod, "pressao"):
                    attr = getattr(bme_mod, "pressao")
                    p = attr() if callable(attr) else attr
            except Exception as e:
                print(f"[HW AVISO] Erro ao ler bme280: {e}")

        # 2. Leitura ADS1115 (humidade do solo)
        if adc_mod:
            try:
                val = None
                for fn_name in ("ler_solo", "ler_humidade", "ler", "read_soil", "read_adc"):
                    if hasattr(adc_mod, fn_name):
                        fn = getattr(adc_mod, fn_name)
                        val = fn(0) if fn_name == "read_adc" else fn()
                        break
                if val is not None:
                    # Se retornar tensão (entre ~0.5V e 3.3V), converte para %
                    if 0.5 <= val <= 3.5:
                        h_solo = max(0.0, min(100.0, (self.V_SECO - val) / (self.V_SECO - self.V_MOLHADO) * 100.0))
                    else:
                        h_solo = max(0.0, min(100.0, float(val)))
            except Exception as e:
                print(f"[HW AVISO] Erro ao ler ADC_1115: {e}")

        # 3. Fallbacks seguros caso algum sensor físico esteja desligado
        now = time.time()
        dt = min(30.0, now - self.last)
        self.last = now
        t_eq = 24.0 + 6.0 * math.sin(now / 900.0) + (14.0 if self.heater else 0.0)
        self.t += ((t_eq - self.t) - 0.15 * self.duty) * dt / 120.0

        if t is None:
            t = self.t + random.uniform(-0.05, 0.05)
        if h_ar is None:
            h_ar = 62.0 + 4.0 * math.sin(now / 900.0) + random.uniform(-0.3, 0.3)
        if h_solo is None:
            v_solo = 1.9 + 0.15 * math.sin(now / 1500.0) + random.uniform(-0.01, 0.01)
            h_solo = max(0.0, min(100.0, (self.V_SECO - v_solo) / (self.V_SECO - self.V_MOLHADO) * 100.0))
        if p is None:
            p = 1013.0 + random.uniform(-0.5, 0.5)

        return {
            "temperatura": round(float(t), 2),
            "humidade_ar": round(float(h_ar), 2),
            "humidade_solo": round(float(h_solo), 2),
            "pressao": round(float(p), 2),
        }

    def atuar_rele(self, ligado: bool):
        self.heater = ligado
        if aquec_mod:
            try:
                if hasattr(aquec_mod, "atuar"):
                    aquec_mod.atuar(ligado)
                elif hasattr(aquec_mod, "set_estado"):
                    aquec_mod.set_estado(ligado)
                elif ligado and hasattr(aquec_mod, "ligar"):
                    aquec_mod.ligar()
                elif not ligado and hasattr(aquec_mod, "desligar"):
                    aquec_mod.desligar()
            except Exception as e:
                print(f"[HW AVISO] Erro em aquecimento.py: {e}")

    def atuar_ventoinha(self, duty: float):
        self.duty = max(0.0, min(100.0, float(duty)))
        if vent_mod:
            try:
                for fn_name in ("set_duty", "definir_pwm", "atuar", "set_pwm"):
                    if hasattr(vent_mod, fn_name):
                        getattr(vent_mod, fn_name)(self.duty)
                        return
                if self.duty > 0 and hasattr(vent_mod, "ligar"):
                    vent_mod.ligar()
                elif self.duty <= 0 and hasattr(vent_mod, "desligar"):
                    vent_mod.desligar()
            except Exception as e:
                print(f"[HW AVISO] Erro em ventoinha.py: {e}")

    def rpm(self):
        if vent_mod:
            try:
                for fn_name in ("ler_rpm", "get_rpm", "rpm"):
                    if hasattr(vent_mod, fn_name):
                        attr = getattr(vent_mod, fn_name)
                        return int(attr() if callable(attr) else attr)
            except Exception as e:
                print(f"[HW AVISO] Erro ao ler RPM: {e}")
        return int(600 + self.duty * 38) if self.duty > 0 else 0

    def atualizar_oled(self, dados: dict):
        if not oled_mod:
            return
        try:
            for fn_name in ("atualizar", "mostrar", "mostrar_pagina", "desenhar"):
                if hasattr(oled_mod, fn_name):
                    getattr(oled_mod, fn_name)(dados)
                    break
        except Exception:
            pass


hw = Hardware()


# ------------------------------------------------------------ base de dados
def db():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    d = g.pop("db", None)
    if d:
        d.close()


def init_db():
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS utilizadores (id TEXT PRIMARY KEY, nome TEXT, perfil TEXT,"
              " estufa TEXT, ativo INTEGER, hash TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS leituras (ts INTEGER, temperatura REAL, humidade_ar REAL,"
              " humidade_solo REAL, pressao REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS atuadores (nome TEXT PRIMARY KEY, estado INTEGER)")
    c.execute("CREATE TABLE IF NOT EXISTS parametros (nome TEXT PRIMARY KEY, valor REAL)")
    if c.execute("SELECT COUNT(*) FROM utilizadores").fetchone()[0] == 0:
        for i, n, p, e, a, pw in [
            ("ADM-001", "Eduardo", "admin", "Estufa #1", 1, "admin123"),
            ("CLI-001", "Cliente 001", "utilizador", "Estufa #1", 1, "1234"),
            ("CLI-002", "Cliente 002", "utilizador", "Estufa #2", 1, "1234"),
            ("CLI-003", "Cliente 003", "utilizador", "Estufa #2", 0, "1234"),
        ]:
            c.execute("INSERT INTO utilizadores VALUES (?,?,?,?,?,?)", (i, n, p, e, a, generate_password_hash(pw)))
    for nome, v in c.execute("SELECT nome, estado FROM atuadores"):
        if nome in estado:
            estado[nome] = bool(v)
    estado["aquecedor"] = False
    estado["ventoinha"] = False
    for nome, v in c.execute("SELECT nome, valor FROM parametros"):
        if nome in params:
            params[nome] = v
    c.commit()
    c.close()


def guardar_parametros():
    c = sqlite3.connect(DB)
    for k, v in params.items():
        c.execute("INSERT OR REPLACE INTO parametros VALUES (?,?)", (k, v))
    c.commit()
    c.close()


# ------------------------------------------------------------ autenticação
def requer(admin=False):
    def deco(fn):
        @wraps(fn)
        def wrap(*a, **kw):
            tok = request.headers.get("Authorization", "").replace("Bearer ", "")
            uid = tokens.get(tok)
            if not uid:
                return jsonify(erro="Sessão inválida"), 401
            u = db().execute("SELECT * FROM utilizadores WHERE id=?", (uid,)).fetchone()
            if not u or not u["ativo"]:
                return jsonify(erro="Conta desativada"), 403
            if admin and u["perfil"] != "admin":
                return jsonify(erro="Operação reservada a administradores"), 403
            g.user = u
            return fn(*a, **kw)
        return wrap
    return deco


def user_json(r):
    return {"id": r["id"], "nome": r["nome"], "perfil": r["perfil"], "estufa": r["estufa"], "ativo": bool(r["ativo"])}


@app.post("/api/login")
def login():
    d = request.get_json(force=True)
    uid = str(d.get("id", "")).strip().upper()
    r = db().execute("SELECT * FROM utilizadores WHERE id=?", (uid,)).fetchone()
    if not r or not check_password_hash(r["hash"], d.get("password", "")):
        return jsonify(erro="ID ou palavra-passe incorretos"), 401
    if not r["ativo"]:
        return jsonify(erro="Conta desativada"), 403
    tok = secrets.token_hex(16)
    tokens[tok] = r["id"]
    return jsonify(token=tok, **user_json(r))


# ------------------------------------------------------------ sensores / atuadores / controlo
@app.get("/api/sensores")
@requer()
def sensores():
    rows = db().execute(
        "SELECT ts/1800 AS b, AVG(temperatura) AS t FROM leituras WHERE ts > ? GROUP BY b ORDER BY b",
        (int(time.time()) - 86400,),
    ).fetchall()
    with lock:
        cur = dict(ultima)
    return jsonify(**cur, historico=[round(r["t"], 2) for r in rows] or [cur["temperatura"]] * 2)


@app.get("/api/atuadores")
@requer()
def get_atuadores():
    with lock:
        return jsonify(**estado, ventoinha_duty=round(vent["duty"], 1), ventoinha_rpm=vent["rpm"])


@app.put("/api/atuadores/<nome>")
@requer()
def set_atuador(nome):
    if nome not in estado:
        return jsonify(erro="Atuador desconhecido"), 404
    d_body = request.get_json(force=True)
    val = bool(d_body.get("estado"))
    with lock:
        if nome == "ventoinha" and estado["pid"]:
            return jsonify(erro="A ventoinha está sob controlo PID"), 409
        if nome == "aquecedor" and estado["histerese"]:
            return jsonify(erro="O aquecedor está sob controlo por histerese"), 409
        estado[nome] = val
        if nome == "ventoinha":
            duty = float(d_body.get("duty", 50.0 if val else 0.0)) if val else 0.0
            vent["duty"] = duty
            hw.atuar_ventoinha(vent["duty"])
            vent["rpm"] = hw.rpm()
        if nome == "aquecedor":
            hw.atuar_rele(val)
        if nome in ("pid", "histerese") and not val:
            if nome == "pid":
                estado["ventoinha"] = False
                vent["duty"] = 0.0
                hw.atuar_ventoinha(0.0)
                vent["rpm"] = 0
            else:
                estado["aquecedor"] = False
                hw.atuar_rele(False)
    db().execute("INSERT OR REPLACE INTO atuadores VALUES (?,?)", (nome, int(val)))
    db().commit()
    return jsonify(nome=nome, estado=val, ventoinha_duty=vent["duty"], ventoinha_rpm=vent["rpm"])


@app.put("/api/atuadores/pwm")
@requer()
def set_pwm():
    d = request.get_json(force=True)
    with lock:
        if estado["pid"]:
            return jsonify(erro="A ventoinha está sob controlo PID"), 409
        duty = float(d.get("duty", 0.0))
        duty = max(0.0, min(100.0, duty))
        ligado = bool(d.get("estado", duty > 0))
        if not ligado:
            duty = 0.0
        estado["ventoinha"] = ligado
        vent["duty"] = duty
        hw.atuar_ventoinha(duty)
        vent["rpm"] = hw.rpm()
    db().execute("INSERT OR REPLACE INTO atuadores VALUES (?,?)", ("ventoinha", int(ligado)))
    db().commit()
    return jsonify(nome="ventoinha", estado=ligado, duty=duty, rpm=vent["rpm"])


@app.get("/api/pid")
@requer()
def get_pid():
    with lock:
        return jsonify(**{k: params[k] for k in ("setpoint", "kp", "ki", "kd")})


@app.put("/api/pid")
@requer()
def set_pid():
    d = request.get_json(force=True)
    with lock:
        for k in ("setpoint", "kp", "ki", "kd"):
            if k in d:
                params[k] = float(d[k])
    guardar_parametros()
    return get_pid()


@app.get("/api/histerese")
@requer()
def get_hist():
    with lock:
        return jsonify(setpoint=params["setpoint"], h=params["h"])


@app.put("/api/histerese")
@requer()
def set_hist():
    d = request.get_json(force=True)
    with lock:
        if "setpoint" in d:
            params["setpoint"] = float(d["setpoint"])
        if "h" in d:
            params["h"] = max(0.1, float(d["h"]))
    guardar_parametros()
    return get_hist()


# ------------------------------------------------------------ utilizadores (admin)
@app.get("/api/utilizadores")
@requer(admin=True)
def listar():
    return jsonify([user_json(r) for r in db().execute("SELECT * FROM utilizadores ORDER BY id")])


@app.post("/api/utilizadores")
@requer(admin=True)
def criar():
    d = request.get_json(force=True)
    uid = str(d.get("id", "")).strip().upper()
    if not uid or not d.get("password"):
        return jsonify(erro="ID e palavra-passe obrigatórios"), 400
    if db().execute("SELECT 1 FROM utilizadores WHERE id=?", (uid,)).fetchone():
        return jsonify(erro="Já existe um utilizador com esse ID"), 409
    db().execute("INSERT INTO utilizadores VALUES (?,?,?,?,1,?)",
                 (uid, uid, d.get("perfil", "utilizador"), d.get("estufa", "Estufa #1"), generate_password_hash(d["password"])))
    db().commit()
    return jsonify(id=uid), 201


@app.put("/api/utilizadores/<uid>")
@requer(admin=True)
def editar(uid):
    d = request.get_json(force=True)
    if uid == g.user["id"] and (d.get("perfil") != "admin" or not d.get("ativo", True)):
        return jsonify(erro="Não pode remover o seu próprio acesso de administrador"), 400
    if not db().execute("SELECT 1 FROM utilizadores WHERE id=?", (uid,)).fetchone():
        return jsonify(erro="Utilizador não encontrado"), 404
    db().execute("UPDATE utilizadores SET perfil=?, estufa=?, ativo=? WHERE id=?",
                 (d.get("perfil", "utilizador"), d.get("estufa", "Estufa #1"), int(bool(d.get("ativo", True))), uid))
    if d.get("password"):
        db().execute("UPDATE utilizadores SET hash=? WHERE id=?", (generate_password_hash(d["password"]), uid))
    db().commit()
    return jsonify(id=uid)


@app.delete("/api/utilizadores/<uid>")
@requer(admin=True)
def eliminar(uid):
    if uid == g.user["id"]:
        return jsonify(erro="A conta em sessão não pode ser eliminada"), 400
    db().execute("DELETE FROM utilizadores WHERE id=?", (uid,))
    db().commit()
    return jsonify(id=uid)


# ------------------------------------------------------------ relatórios das estufas (admin)
@app.get("/api/relatorio/<estufa>")
@requer(admin=True)
def get_relatorio(estufa):
    rows = db().execute(
        "SELECT AVG(temperatura) AS t_avg, MIN(temperatura) AS t_min, MAX(temperatura) AS t_max FROM leituras WHERE ts > ?",
        (int(time.time()) - 86400,),
    ).fetchone()
    with lock:
        cur = dict(ultima)
        cur_estado = dict(estado)
        cur_vent = dict(vent)
        cur_params = dict(params)
    u_rows = db().execute("SELECT * FROM utilizadores WHERE estufa=?", (estufa,)).fetchall()
    utilizadores = [user_json(r) for r in u_rows]

    t_avg = round(rows["t_avg"] if rows and rows["t_avg"] is not None else cur["temperatura"], 1)
    t_min = round(rows["t_min"] if rows and rows["t_min"] is not None else cur["temperatura"], 1)
    t_max = round(rows["t_max"] if rows and rows["t_max"] is not None else cur["temperatura"], 1)

    alertas = []
    if cur["temperatura"] > cur_params["setpoint"] + 3.0:
        alertas.append(f"Temperatura elevada ({cur['temperatura']:.1f} °C) excede o setpoint ({cur_params['setpoint']:.1f} °C).")
    if cur["humidade_solo"] < 30.0:
        alertas.append(f"Humidade do solo reduzida ({cur['humidade_solo']:.1f} %). Sugerida rega.")
    if any(not u["ativo"] for u in utilizadores):
        alertas.append("Existem contas desativadas atribuídas a esta estufa.")

    diag = {
        "Sensor BME280 (I2C 0x76)": "Operacional (Hardware real)" if hw.tem_bme else "Simulado / Verifique ligação I2C",
        "Conversor ADS1115 (I2C 0x48)": "Canal A0 válido (Hardware real)" if hw.tem_adc else "Simulado (1.15 V - 2.55 V)",
        "PWM Ventoinha (GPIO12)": f"Ativo a {cur_vent['duty']:.0f} % (25 kHz)" if cur_estado["ventoinha"] else "Desligada (Repouso)",
        "Tacómetro (GPIO13)": f"{cur_vent['rpm']} RPM detetadas" if cur_estado["ventoinha"] else "0 RPM",
        "Relé Aquecedor (GPIO17)": "Ativo" if cur_estado["aquecedor"] else "Desligado",
        "Display OLED SSD1306 (I2C 0x3C)": "Ativo (Hardware real)" if hw.tem_oled else "Emulação / Não detetado"
    }

    return jsonify(
        estufa=estufa,
        data_hora=time.strftime("%d/%m/%Y %H:%M:%S"),
        online=True,
        temperatura=round(cur["temperatura"], 1),
        temp_min=t_min,
        temp_max=t_max,
        temp_media=t_avg,
        humidade_ar=round(cur["humidade_ar"], 1),
        humidade_solo=round(cur["humidade_solo"], 1),
        pressao=round(cur["pressao"], 1),
        luz=cur_estado["luz"],
        ventoinha=cur_estado["ventoinha"],
        ventoinha_duty=cur_vent["duty"],
        ventoinha_rpm=cur_vent["rpm"],
        aquecedor=cur_estado["aquecedor"],
        pid=cur_estado["pid"],
        histerese=cur_estado["histerese"],
        pid_setpoint=cur_params["setpoint"],
        pid_kp=cur_params["kp"],
        pid_ki=cur_params["ki"],
        pid_kd=cur_params["kd"],
        hist_setpoint=cur_params["setpoint"],
        hist_h=cur_params["h"],
        utilizadores=utilizadores,
        alertas=alertas,
        diagnostico=diag
    )


# ------------------------------------------------------------ ciclo de controlo em tempo real
def controlo():
    """Ciclo de controlo em tempo real a cada TS = 2.0 s (time.sleep(2))."""
    c = sqlite3.connect(DB)
    hw.atuar_rele(False)
    hw.atuar_ventoinha(0.0)
    soma, ant, primeiro, ultimo_log = 0.0, 0.0, True, 0.0
    ip_atual = obter_ip()

    while True:
        r = hw.ler()
        with lock:
            ultima.update(r)
            p = dict(params)
            pid_on, hist_on = estado["pid"], estado["histerese"]
            rele = estado["aquecedor"]
            cur_duty = vent["duty"]
            cur_rpm = vent["rpm"]

        T = r["temperatura"]

        # Registo na base de dados SQLite (a cada 60s)
        if time.time() - ultimo_log >= 60:
            c.execute("INSERT INTO leituras VALUES (?,?,?,?,?)",
                      (int(time.time()), T, r["humidade_ar"], r["humidade_solo"], r["pressao"]))
            c.commit()
            ultimo_log = time.time()

        # 1. Histerese: Aquecimento por relé
        if hist_on:
            if not rele and T < p["setpoint"] - p["h"]:
                rele = True
            elif rele and T >= p["setpoint"]:
                rele = False
            hw.atuar_rele(rele)

        # 2. PID: Ventoinha por PWM
        if pid_on:
            e = T - p["setpoint"]
            if e <= 0:
                u, soma, ant, primeiro = 0.0, 0.0, e, False
            else:
                d = 0.0 if primeiro else (e - ant) / TS
                cand = soma + e
                bruta = p["kp"] * e + p["ki"] * TS * cand + p["kd"] * d
                if bruta <= 100:
                    soma = cand
                u, ant, primeiro = max(0.0, min(100.0, bruta)), e, False
            hw.atuar_ventoinha(u)
            with lock:
                vent["duty"], vent["rpm"] = u, hw.rpm()
                estado["ventoinha"] = u > 0
                cur_duty, cur_rpm = vent["duty"], vent["rpm"]
        else:
            soma, ant, primeiro = 0.0, 0.0, True
            with lock:
                if estado["ventoinha"]:
                    vent["rpm"] = hw.rpm()
                    cur_duty, cur_rpm = vent["duty"], vent["rpm"]

        # 3. Proteção mútua (relé e ventoinha nunca atuam em simultâneo)
        with lock:
            estado["aquecedor"] = rele
            if rele and vent["duty"] > 0 and pid_on:
                rele = False
                estado["aquecedor"] = False
                hw.atuar_rele(False)

        # 4. Atualização do Display OLED local
        hw.atualizar_oled({
            "temperatura": T,
            "humidade_ar": r["humidade_ar"],
            "humidade_solo": r["humidade_solo"],
            "pressao": r["pressao"],
            "rele": rele,
            "duty": cur_duty,
            "rpm": cur_rpm,
            "pid": pid_on,
            "histerese": hist_on,
            "setpoint": p["setpoint"],
            "ip": ip_atual
        })

        time.sleep(TS)


if __name__ == "__main__":
    init_db()
    threading.Thread(target=controlo, daemon=True).start()
    print(f"[*] Servidor AgrIoT pronto em http://0.0.0.0:5000 (IP Local: {obter_ip()})")
    app.run(host="0.0.0.0", port=5000)
