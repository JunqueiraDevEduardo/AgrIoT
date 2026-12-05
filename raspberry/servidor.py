# ==================================================
# servidor.py - Servidor AgrIoT (Flask) - Camada 2 do relatório
#
# Correr (dentro de ~/agriot/raspberry):
#   python3 servidor.py        -> escuta em 0.0.0.0:5000
#   (a app usa http://100.94.67.33:5000 pela rede Tailscale)
#
# É o ÚNICO programa que mexe na base de dados (basedados.py).
#
# Rotas usadas pela APP (iguais às do android/AgrIoTV2/server/app.py,
# para a app funcionar sem mudar nada):
#   POST   /api/login
#   GET    /api/sensores
#   GET    /api/atuadores
#   PUT    /api/atuadores/<nome>       (luz, ventoinha, aquecedor, pid, histerese)
#   PUT    /api/atuadores/pwm          (ventoinha manual com duty)
#   GET/PUT /api/pid
#   GET/PUT /api/histerese
#   GET/POST/PUT/DELETE /api/utilizadores   (só admin)
#   GET    /api/relatorio/<estufa>          (só admin)
#
# Rotas usadas pelo AGRIOT.PY (só aceites a partir do próprio Pi, 127.0.0.1):
#   GET    /api/saude                   -> {"ok": true}   (o Flask está vivo?)
#   POST   /api/hardware                -> envia leituras, recebe comandos da app
#   POST   /api/hardware/evento         -> regista um evento no log
# ==================================================

import secrets
import threading
import time
from functools import wraps

from flask import Flask, g, jsonify, request

import basedados

PORTA = 5000
INTERVALO_GRAVACAO = 60      # segundos entre leituras gravadas na base de dados
TEMPO_OFFLINE = 10           # sem notícias do agriot.py há mais de 10 s -> hardware offline
DUTY_MANUAL_DEFEITO = 50.0   # duty quando a app liga a ventoinha manual sem dizer o valor

LIMITES = {                  # valores aceites vindos da app
    "setpoint": (5.0, 45.0),
    "h": (0.1, 10.0),
    "kp": (0.0, 1000.0),
    "ki": (0.0, 1000.0),
    "kd": (0.0, 1000.0),
}

app = Flask(__name__)
app.json.ensure_ascii = False   # acentos legíveis no JSON

tokens = {}                  # token -> id do utilizador (em memória: reiniciar o servidor obriga a novo login)
lock = threading.Lock()

# último estado enviado pelo agriot.py (fica em memória; à base de dados vai 1 vez por minuto)
hardware = {
    "temperatura": None, "humidade_ar": None, "pressao": None,
    "humidade_solo": None, "tensao_solo": None,
    "ventoinha_duty": 0.0, "ventoinha_rpm": 0, "aquecedor": False, "luz": False,
    "dispositivos": {},      # {"bme280": True, "ads1115": True, "oled": True}
    "erro": "",
}
ultimo_contacto = 0.0        # hora (time.time) do último POST do agriot.py
ultima_gravacao = 0.0
ultimo_solo_valido = None    # a app precisa sempre de um número para o solo
gravacoes = 0


# ------------------------------------------------------------ funções auxiliares
def hardware_online():
    return time.time() - ultimo_contacto < TEMPO_OFFLINE


def numero(d, chave):
    # lê um número do JSON; devolve None se não vier ou não for número
    try:
        return float(d[chave])
    except (KeyError, TypeError, ValueError):
        return None


def limitar(nome, valor):
    minimo, maximo = LIMITES[nome]
    return max(minimo, min(maximo, valor))


def corpo_json():
    d = request.get_json(silent=True)
    if not isinstance(d, dict):
        return {}
    return d


def registar(nivel, mensagem):
    try:
        basedados.registar_evento("servidor", nivel, mensagem)
    except Exception as e:
        print("[servidor] não consegui registar evento:", e)


# ------------------------------------------------------------ autenticação
def requer_login(apenas_admin=False):
    def decorador(funcao):
        @wraps(funcao)
        def verificar(*args, **kwargs):
            token = request.headers.get("Authorization", "").replace("Bearer ", "")
            uid = tokens.get(token)
            if uid is None:
                return jsonify(erro="Sessão inválida"), 401
            u = basedados.obter_utilizador(uid)
            if u is None or not u["ativo"]:
                return jsonify(erro="Conta desativada"), 403
            if apenas_admin and u["perfil"] != "admin":
                return jsonify(erro="Operação reservada a administradores"), 403
            g.user = u
            return funcao(*args, **kwargs)
        return verificar
    return decorador


def apenas_local(funcao):
    # rotas do agriot.py: só aceites a partir do próprio Raspberry Pi
    @wraps(funcao)
    def verificar(*args, **kwargs):
        if request.remote_addr not in ("127.0.0.1", "::1"):
            return jsonify(erro="Só acessível a partir do Raspberry Pi"), 403
        return funcao(*args, **kwargs)
    return verificar


@app.post("/api/login")
def login():
    d = corpo_json()
    uid = str(d.get("id", "")).strip().upper()
    if not basedados.verificar_password(uid, str(d.get("password", ""))):
        return jsonify(erro="ID ou palavra-passe incorretos"), 401
    u = basedados.obter_utilizador(uid)
    if not u["ativo"]:
        return jsonify(erro="Conta desativada"), 403
    token = secrets.token_hex(16)
    tokens[token] = uid
    registar("INFO", f"login {uid}")
    return jsonify(token=token, **u)


# ------------------------------------------------------------ sensores
@app.get("/api/sensores")
@requer_login()
def sensores():
    with lock:
        hw = dict(hardware)
        solo_ok = hw["humidade_solo"] is not None
        solo = hw["humidade_solo"] if solo_ok else ultimo_solo_valido
    historico = basedados.historico_temperatura()
    t = hw["temperatura"]
    if len(historico) < 2 and t is not None:
        historico = [round(t, 2)] * 2   # o gráfico da app precisa de pelo menos 2 pontos
    # NOTA: a app (Repository.kt) exige números; se ainda não houver leituras manda 0.
    # Os campos *_valida e "online" são extra, para a app poder usar mais tarde.
    return jsonify(
        temperatura=round(t, 2) if t is not None else 0.0,
        humidade_ar=round(hw["humidade_ar"], 2) if hw["humidade_ar"] is not None else 0.0,
        humidade_solo=round(solo, 1) if solo is not None else 0.0,
        pressao=round(hw["pressao"], 1) if hw["pressao"] is not None else 0.0,
        historico=historico,
        temperatura_valida=t is not None,
        humidade_solo_valida=solo_ok,
        online=hardware_online(),
    )


# ------------------------------------------------------------ atuadores
def atuadores_json():
    # O que a app mostra nos interruptores:
    #   - luz e modos MANUAIS -> o que foi pedido (o interruptor não "salta" para trás
    #     enquanto o agriot.py ainda não aplicou o comando, o que demora até 2 s)
    #   - modos AUTOMÁTICOS (PID / histerese) -> o estado real, porque quem decide é o controlo
    #   - RPM -> sempre o valor real medido
    # Os campos *_real têm sempre o estado real enviado pelo agriot.py.
    pedidos = basedados.obter_atuadores()
    p = basedados.obter_parametros()
    online = hardware_online()
    with lock:
        hw = dict(hardware)
    duty_real = (hw["ventoinha_duty"] or 0.0) if online else 0.0
    aquecedor_real = bool(hw["aquecedor"]) if online else False
    luz_real = bool(hw["luz"]) if online else False
    rpm = int(hw["ventoinha_rpm"] or 0) if online else 0

    luz = pedidos["luz"]
    if pedidos["pid"]:
        duty = duty_real
        ventoinha = duty > 0
    else:
        duty = p["duty_manual"] if pedidos["ventoinha"] else 0.0
        ventoinha = pedidos["ventoinha"]
    if pedidos["histerese"]:
        aquecedor = aquecedor_real
    else:
        aquecedor = pedidos["aquecedor"]

    return {
        "luz": luz,
        "ventoinha": ventoinha,
        "aquecedor": aquecedor,
        "pid": pedidos["pid"],
        "histerese": pedidos["histerese"],
        "ventoinha_duty": round(duty, 1),
        "ventoinha_rpm": rpm,
        "pwm": pedidos["ventoinha"] and not pedidos["pid"],
        "online": online,
        "luz_real": luz_real,
        "aquecedor_real": aquecedor_real,
        "ventoinha_duty_real": round(duty_real, 1),
    }


@app.get("/api/atuadores")
@requer_login()
def get_atuadores():
    return jsonify(atuadores_json())


@app.put("/api/atuadores/pwm")
@requer_login()
def set_pwm():
    d = corpo_json()
    a = basedados.obter_atuadores()
    if a["pid"]:
        return jsonify(erro="A ventoinha está sob controlo PID"), 409
    duty = numero(d, "duty") or 0.0
    duty = max(0.0, min(100.0, duty))
    ligado = bool(d.get("estado", duty > 0))
    if not ligado:
        duty = 0.0
    if ligado and a["aquecedor"]:
        return jsonify(erro="Desligue primeiro o aquecedor (não trabalham em simultâneo)"), 409
    basedados.definir_parametro("duty_manual", duty)
    basedados.definir_atuador("ventoinha", ligado)
    registar("INFO", f"{g.user['id']}: ventoinha manual {'ON' if ligado else 'OFF'} {duty:.0f}%")
    with lock:
        rpm = hardware["ventoinha_rpm"]
    return jsonify(nome="ventoinha", estado=ligado, duty=duty, rpm=rpm)


@app.put("/api/atuadores/<nome>")
@requer_login()
def set_atuador(nome):
    a = basedados.obter_atuadores()
    if nome not in a:
        return jsonify(erro="Atuador desconhecido"), 404
    valor = bool(corpo_json().get("estado"))

    if nome == "ventoinha" and a["pid"]:
        return jsonify(erro="A ventoinha está sob controlo PID"), 409
    if nome == "aquecedor" and a["histerese"]:
        return jsonify(erro="O aquecedor está sob controlo por histerese"), 409
    if nome == "ventoinha" and valor and a["aquecedor"]:
        return jsonify(erro="Desligue primeiro o aquecedor (não trabalham em simultâneo)"), 409
    if nome == "aquecedor" and valor and a["ventoinha"]:
        return jsonify(erro="Desligue primeiro a ventoinha (não trabalham em simultâneo)"), 409

    basedados.definir_atuador(nome, valor)
    if nome == "ventoinha":
        duty = basedados.obter_parametros()["duty_manual"]
        if valor and duty <= 0:
            basedados.definir_parametro("duty_manual", DUTY_MANUAL_DEFEITO)
        if not valor:
            basedados.definir_parametro("duty_manual", 0.0)
    # ao ligar ou desligar o controlo automático, o atuador manual volta a desligado
    if nome == "pid":
        basedados.definir_atuador("ventoinha", False)
        basedados.definir_parametro("duty_manual", 0.0)
    if nome == "histerese":
        basedados.definir_atuador("aquecedor", False)

    registar("INFO", f"{g.user['id']}: {nome} {'ON' if valor else 'OFF'}")
    j = atuadores_json()
    return jsonify(nome=nome, estado=valor, ventoinha_duty=j["ventoinha_duty"], ventoinha_rpm=j["ventoinha_rpm"])


# ------------------------------------------------------------ PID e histerese
@app.get("/api/pid")
@requer_login()
def get_pid():
    p = basedados.obter_parametros()
    return jsonify(setpoint=p["setpoint"], kp=p["kp"], ki=p["ki"], kd=p["kd"])


@app.put("/api/pid")
@requer_login()
def set_pid():
    d = corpo_json()
    for k in ("setpoint", "kp", "ki", "kd"):
        v = numero(d, k)
        if v is not None:
            basedados.definir_parametro(k, limitar(k, v))
    p = basedados.obter_parametros()
    registar("INFO", f"{g.user['id']}: PID Tset={p['setpoint']} Kp={p['kp']} Ki={p['ki']} Kd={p['kd']}")
    return get_pid()


@app.get("/api/histerese")
@requer_login()
def get_hist():
    p = basedados.obter_parametros()
    return jsonify(setpoint=p["setpoint"], h=p["h"])


@app.put("/api/histerese")
@requer_login()
def set_hist():
    d = corpo_json()
    for k in ("setpoint", "h"):
        v = numero(d, k)
        if v is not None:
            basedados.definir_parametro(k, limitar(k, v))
    p = basedados.obter_parametros()
    registar("INFO", f"{g.user['id']}: histerese Tset={p['setpoint']} h={p['h']}")
    return get_hist()


# ------------------------------------------------------------ utilizadores (admin)
@app.get("/api/utilizadores")
@requer_login(apenas_admin=True)
def listar():
    return jsonify(basedados.listar_utilizadores())


@app.post("/api/utilizadores")
@requer_login(apenas_admin=True)
def criar():
    d = corpo_json()
    uid = str(d.get("id", "")).strip().upper()
    if not uid or not d.get("password"):
        return jsonify(erro="ID e palavra-passe obrigatórios"), 400
    perfil = "admin" if d.get("perfil") == "admin" else "utilizador"
    if not basedados.criar_utilizador(uid, str(d["password"]), perfil, d.get("estufa", "Estufa #1")):
        return jsonify(erro="Já existe um utilizador com esse ID"), 409
    registar("INFO", f"{g.user['id']}: criou utilizador {uid}")
    return jsonify(id=uid), 201


@app.put("/api/utilizadores/<uid>")
@requer_login(apenas_admin=True)
def editar(uid):
    d = corpo_json()
    perfil = "admin" if d.get("perfil") == "admin" else "utilizador"
    ativo = bool(d.get("ativo", True))
    if uid == g.user["id"] and (perfil != "admin" or not ativo):
        return jsonify(erro="Não pode remover o seu próprio acesso de administrador"), 400
    if basedados.obter_utilizador(uid) is None:
        return jsonify(erro="Utilizador não encontrado"), 404
    basedados.editar_utilizador(uid, perfil, d.get("estufa", "Estufa #1"), ativo, d.get("password"))
    registar("INFO", f"{g.user['id']}: editou utilizador {uid}")
    return jsonify(id=uid)


@app.delete("/api/utilizadores/<uid>")
@requer_login(apenas_admin=True)
def eliminar(uid):
    if uid == g.user["id"]:
        return jsonify(erro="A conta em sessão não pode ser eliminada"), 400
    basedados.eliminar_utilizador(uid)
    for t in [t for t, u in tokens.items() if u == uid]:
        del tokens[t]   # termina as sessões abertas desse utilizador
    registar("INFO", f"{g.user['id']}: eliminou utilizador {uid}")
    return jsonify(id=uid)


# ------------------------------------------------------------ relatório (admin)
@app.get("/api/relatorio/<estufa>")
@requer_login(apenas_admin=True)
def relatorio(estufa):
    with lock:
        hw = dict(hardware)
        disp = dict(hardware["dispositivos"])
    a = atuadores_json()
    p = basedados.obter_parametros()
    online = hardware_online()
    t = hw["temperatura"] if hw["temperatura"] is not None else 0.0
    mn, mx, md = basedados.estatisticas_temperatura()

    alertas = []
    if not online:
        alertas.append("O programa de controlo (agriot.py) não está a comunicar com o servidor.")
    if hw["erro"]:
        alertas.append("Erro no hardware: " + hw["erro"])
    if hw["temperatura"] is not None and hw["temperatura"] > p["setpoint"] + 3.0:
        alertas.append(f"Temperatura elevada ({t:.1f} °C) acima do setpoint ({p['setpoint']:.1f} °C).")
    if hw["humidade_solo"] is None:
        alertas.append("Leitura da humidade do solo inválida ou instável.")
    elif hw["humidade_solo"] < 30.0:
        alertas.append(f"Humidade do solo reduzida ({hw['humidade_solo']:.1f} %). Sugerida rega.")
    utilizadores = basedados.listar_utilizadores(estufa)
    if any(not u["ativo"] for u in utilizadores):
        alertas.append("Existem contas desativadas atribuídas a esta estufa.")

    def ok(chave, texto_ok):
        if not online:
            return "Sem informação (hardware offline)"
        if chave not in disp:
            return "Sem informação"
        return texto_ok if disp[chave] else "NÃO RESPONDE"

    diagnostico = {
        "Sensor BME280 (I2C 0x76)": ok("bme280", "Operacional"),
        "Conversor ADS1115 (I2C 0x48)": ok("ads1115", "Operacional"),
        "Display OLED SSD1306 (I2C 0x3C)": ok("oled", "Operacional"),
        # diagnóstico: sempre o estado REAL aplicado no hardware
        "PWM Ventoinha (GPIO12)": f"{a['ventoinha_duty_real']:.0f} % (25 kHz)" if a["ventoinha_duty_real"] > 0 else "Desligada",
        "Tacómetro (GPIO13)": f"{a['ventoinha_rpm']} RPM",
        "Relé Aquecedor (GPIO17)": "Ligado" if a["aquecedor_real"] else "Desligado",
        "LED (GPIO16)": "Ligado" if a["luz_real"] else "Desligado",
    }

    return jsonify(
        estufa=estufa,
        data_hora=time.strftime("%d/%m/%Y %H:%M:%S"),
        online=online,
        temperatura=round(t, 1),
        temp_min=round(mn if mn is not None else t, 1),
        temp_max=round(mx if mx is not None else t, 1),
        temp_media=round(md if md is not None else t, 1),
        humidade_ar=round(hw["humidade_ar"] or 0.0, 1),
        humidade_solo=round(hw["humidade_solo"] if hw["humidade_solo"] is not None else (ultimo_solo_valido or 0.0), 1),
        pressao=round(hw["pressao"] or 0.0, 1),
        luz=a["luz"],
        ventoinha=a["ventoinha"],
        ventoinha_duty=a["ventoinha_duty"],
        ventoinha_rpm=a["ventoinha_rpm"],
        aquecedor=a["aquecedor"],
        pid=a["pid"],
        histerese=a["histerese"],
        pid_setpoint=p["setpoint"],
        pid_kp=p["kp"],
        pid_ki=p["ki"],
        pid_kd=p["kd"],
        hist_setpoint=p["setpoint"],
        hist_h=p["h"],
        utilizadores=utilizadores,
        alertas=alertas,
        diagnostico=diagnostico,
    )


# ------------------------------------------------------------ rotas do agriot.py
@app.get("/api/saude")
@apenas_local
def saude():
    return jsonify(ok=True)


@app.post("/api/hardware")
@apenas_local
def receber_hardware():
    # o agriot.py manda as leituras e o estado real; recebe de volta os comandos da app
    global ultimo_contacto, ultima_gravacao, ultimo_solo_valido, gravacoes
    d = corpo_json()
    with lock:
        for chave in ("temperatura", "humidade_ar", "pressao", "humidade_solo", "tensao_solo",
                      "ventoinha_duty", "ventoinha_rpm"):
            hardware[chave] = numero(d, chave)   # None se inválido
        hardware["aquecedor"] = bool(d.get("aquecedor"))
        hardware["luz"] = bool(d.get("luz"))
        if isinstance(d.get("dispositivos"), dict):
            hardware["dispositivos"] = d["dispositivos"]
        hardware["erro"] = str(d.get("erro") or "")
        if hardware["humidade_solo"] is not None:
            ultimo_solo_valido = hardware["humidade_solo"]
        ultimo_contacto = time.time()
        gravar = time.time() - ultima_gravacao >= INTERVALO_GRAVACAO
        if gravar:
            ultima_gravacao = time.time()
            copia = dict(hardware)

    if gravar:
        basedados.guardar_leitura(copia)
        gravacoes += 1
        if gravacoes % 1440 == 0:   # mais ou menos 1 vez por dia
            basedados.apagar_antigos()

    return jsonify(atuadores=basedados.obter_atuadores(), parametros=basedados.obter_parametros())


@app.post("/api/hardware/evento")
@apenas_local
def receber_evento():
    d = corpo_json()
    nivel = str(d.get("nivel", "INFO")).upper()
    basedados.registar_evento("agriot", nivel, str(d.get("mensagem", "")))
    return jsonify(ok=True)


# ------------------------------------------------------------ arranque
if __name__ == "__main__":
    basedados.iniciar()
    basedados.apagar_antigos()
    registar("INFO", "servidor iniciado")
    print(f"[servidor] base de dados: {basedados.FICHEIRO}")
    print(f"[servidor] a escutar em 0.0.0.0:{PORTA}")
    app.run(host="0.0.0.0", port=PORTA, threaded=True)
