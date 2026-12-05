# ==================================================
# basedados.py - Base de dados SQLite do AgrIoT
#
# Só o servidor.py (Flask) chama estas funções (relatório, secção 3.1).
# O agriot.py NUNCA mexe aqui: fala com o servidor por HTTP.
#
# Ficheiro: ~/agriot/raspberry/agriot.db (criado sozinho na 1ª vez)
#
# Tabelas:
#   utilizadores -> contas da app (password guardada como hash)
#   leituras     -> histórico dos sensores e atuadores (1 linha por minuto)
#   atuadores    -> o que a app pediu: luz, pid, histerese, ventoinha e aquecedor manuais
#   parametros   -> setpoint, h, kp, ki, kd, duty manual da ventoinha
#   eventos      -> registo (log) de arranques, erros, etc.
#
# Cada função abre e fecha a sua própria ligação: assim pode ser usada
# por vários pedidos do Flask ao mesmo tempo sem problemas.
# ==================================================

import os
import sqlite3
import time

from werkzeug.security import check_password_hash, generate_password_hash

PASTA = os.path.dirname(os.path.abspath(__file__))
FICHEIRO = os.path.join(PASTA, "agriot.db")

DIAS_A_GUARDAR = 30   # leituras e eventos mais antigos são apagados

# valores iniciais (só usados na primeira vez que a base de dados é criada)
UTILIZADORES_INICIAIS = [
    # id,        nome,          perfil,       estufa,      ativo, password
    ("ADM-001", "Administrador", "admin",      "Estufa #1", 1, "admin123"),
    ("CLI-001", "Cliente 001",   "utilizador", "Estufa #1", 1, "1234"),
]
ATUADORES_INICIAIS = {"luz": 0, "ventoinha": 0, "aquecedor": 0, "pid": 0, "histerese": 0}
PARAMETROS_INICIAIS = {"setpoint": 25.0, "h": 1.0, "kp": 10.0, "ki": 0.1, "kd": 0.0, "duty_manual": 0.0}


def ligar():
    # abre uma ligação; as linhas devolvidas podem ser lidas como dicionário: linha["nome"]
    c = sqlite3.connect(FICHEIRO, timeout=10)
    c.row_factory = sqlite3.Row
    return c


# ------------------------------------------------------------ criação
def iniciar():
    c = ligar()
    # WAL: permite ler enquanto se escreve e aguenta melhor cortes de energia
    c.execute("PRAGMA journal_mode=WAL")

    c.execute("""CREATE TABLE IF NOT EXISTS utilizadores (
                     id      TEXT PRIMARY KEY,
                     nome    TEXT,
                     perfil  TEXT,
                     estufa  TEXT,
                     ativo   INTEGER,
                     hash    TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS leituras (
                     id             INTEGER PRIMARY KEY AUTOINCREMENT,
                     ts             INTEGER,
                     temperatura    REAL,
                     humidade_ar    REAL,
                     humidade_solo  REAL,
                     pressao        REAL,
                     ventoinha_duty REAL,
                     ventoinha_rpm  INTEGER,
                     aquecedor      INTEGER,
                     luz            INTEGER)""")
    c.execute("CREATE INDEX IF NOT EXISTS idx_leituras_ts ON leituras (ts)")
    c.execute("""CREATE TABLE IF NOT EXISTS atuadores (
                     nome    TEXT PRIMARY KEY,
                     estado  INTEGER)""")
    c.execute("""CREATE TABLE IF NOT EXISTS parametros (
                     nome    TEXT PRIMARY KEY,
                     valor   REAL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS eventos (
                     id       INTEGER PRIMARY KEY AUTOINCREMENT,
                     ts       INTEGER,
                     origem   TEXT,
                     nivel    TEXT,
                     mensagem TEXT)""")

    # utilizadores iniciais (só se a tabela estiver vazia)
    if c.execute("SELECT COUNT(*) FROM utilizadores").fetchone()[0] == 0:
        for uid, nome, perfil, estufa, ativo, pw in UTILIZADORES_INICIAIS:
            c.execute("INSERT INTO utilizadores VALUES (?,?,?,?,?,?)",
                      (uid, nome, perfil, estufa, ativo, generate_password_hash(pw)))

    # atuadores e parâmetros: cria os que faltarem, mantém os que já existem
    for nome, valor in ATUADORES_INICIAIS.items():
        c.execute("INSERT OR IGNORE INTO atuadores VALUES (?,?)", (nome, valor))
    for nome, valor in PARAMETROS_INICIAIS.items():
        c.execute("INSERT OR IGNORE INTO parametros VALUES (?,?)", (nome, valor))

    # estado seguro no arranque: ventoinha e aquecedor MANUAIS começam desligados
    # (luz, pid, histerese e os parâmetros são recuperados do que estava guardado)
    c.execute("UPDATE atuadores SET estado=0 WHERE nome IN ('ventoinha', 'aquecedor')")
    c.execute("UPDATE parametros SET valor=0 WHERE nome='duty_manual'")

    c.commit()
    c.close()


# ------------------------------------------------------------ utilizadores
def _utilizador_dict(linha):
    return {"id": linha["id"], "nome": linha["nome"], "perfil": linha["perfil"],
            "estufa": linha["estufa"], "ativo": bool(linha["ativo"])}


def obter_utilizador(uid):
    # devolve o dicionário do utilizador ou None se não existir
    c = ligar()
    linha = c.execute("SELECT * FROM utilizadores WHERE id=?", (uid,)).fetchone()
    c.close()
    if linha is None:
        return None
    return _utilizador_dict(linha)


def verificar_password(uid, password):
    c = ligar()
    linha = c.execute("SELECT hash FROM utilizadores WHERE id=?", (uid,)).fetchone()
    c.close()
    if linha is None:
        return False
    return check_password_hash(linha["hash"], password)


def listar_utilizadores(estufa=None):
    c = ligar()
    if estufa is None:
        linhas = c.execute("SELECT * FROM utilizadores ORDER BY id").fetchall()
    else:
        linhas = c.execute("SELECT * FROM utilizadores WHERE estufa=? ORDER BY id", (estufa,)).fetchall()
    c.close()
    return [_utilizador_dict(l) for l in linhas]


def criar_utilizador(uid, password, perfil, estufa):
    # devolve False se já existir um utilizador com esse id
    if obter_utilizador(uid) is not None:
        return False
    c = ligar()
    c.execute("INSERT INTO utilizadores VALUES (?,?,?,?,1,?)",
              (uid, uid, perfil, estufa, generate_password_hash(password)))
    c.commit()
    c.close()
    return True


def editar_utilizador(uid, perfil, estufa, ativo, nova_password=None):
    c = ligar()
    c.execute("UPDATE utilizadores SET perfil=?, estufa=?, ativo=? WHERE id=?",
              (perfil, estufa, int(bool(ativo)), uid))
    if nova_password:
        c.execute("UPDATE utilizadores SET hash=? WHERE id=?", (generate_password_hash(nova_password), uid))
    c.commit()
    c.close()


def eliminar_utilizador(uid):
    c = ligar()
    c.execute("DELETE FROM utilizadores WHERE id=?", (uid,))
    c.commit()
    c.close()


# ------------------------------------------------------------ leituras
def guardar_leitura(d):
    # d = dicionário com as chaves das colunas; se faltar alguma (ou for None) fica NULL
    # (ex.: humidade_solo = None quando o sensor de solo dá leituras inválidas)
    c = ligar()
    c.execute("""INSERT INTO leituras (ts, temperatura, humidade_ar, humidade_solo, pressao,
                                       ventoinha_duty, ventoinha_rpm, aquecedor, luz)
                 VALUES (?,?,?,?,?,?,?,?,?)""",
              (int(time.time()), d.get("temperatura"), d.get("humidade_ar"), d.get("humidade_solo"),
               d.get("pressao"), d.get("ventoinha_duty"), d.get("ventoinha_rpm"),
               int(bool(d.get("aquecedor"))), int(bool(d.get("luz")))))
    c.commit()
    c.close()


def historico_temperatura(horas=24, intervalo_min=30):
    # média da temperatura em blocos de 30 min nas últimas 24 h (gráfico do ecrã Sensores)
    bloco = intervalo_min * 60
    c = ligar()
    linhas = c.execute("""SELECT ts / ? AS b, AVG(temperatura) AS t FROM leituras
                          WHERE ts > ? AND temperatura IS NOT NULL
                          GROUP BY b ORDER BY b""",
                       (bloco, int(time.time()) - horas * 3600)).fetchall()
    c.close()
    return [round(l["t"], 2) for l in linhas]


def estatisticas_temperatura(horas=24):
    # devolve (mínima, máxima, média) ou (None, None, None) se não houver leituras
    c = ligar()
    l = c.execute("""SELECT MIN(temperatura) AS mn, MAX(temperatura) AS mx, AVG(temperatura) AS md
                     FROM leituras WHERE ts > ?""", (int(time.time()) - horas * 3600,)).fetchone()
    c.close()
    return l["mn"], l["mx"], l["md"]


def ultimas_leituras(n=10):
    c = ligar()
    linhas = c.execute("SELECT * FROM leituras ORDER BY id DESC LIMIT ?", (n,)).fetchall()
    c.close()
    return [dict(l) for l in linhas]


# ------------------------------------------------------------ atuadores (pedidos da app)
def obter_atuadores():
    # devolve {"luz": False, "ventoinha": False, ...}
    c = ligar()
    linhas = c.execute("SELECT nome, estado FROM atuadores").fetchall()
    c.close()
    return {l["nome"]: bool(l["estado"]) for l in linhas}


def definir_atuador(nome, estado):
    c = ligar()
    c.execute("INSERT OR REPLACE INTO atuadores VALUES (?,?)", (nome, int(bool(estado))))
    c.commit()
    c.close()


# ------------------------------------------------------------ parâmetros
def obter_parametros():
    # devolve {"setpoint": 25.0, "h": 1.0, "kp": ..., "ki": ..., "kd": ..., "duty_manual": ...}
    c = ligar()
    linhas = c.execute("SELECT nome, valor FROM parametros").fetchall()
    c.close()
    return {l["nome"]: l["valor"] for l in linhas}


def definir_parametro(nome, valor):
    c = ligar()
    c.execute("INSERT OR REPLACE INTO parametros VALUES (?,?)", (nome, float(valor)))
    c.commit()
    c.close()


# ------------------------------------------------------------ eventos (log)
def registar_evento(origem, nivel, mensagem):
    # origem: "agriot" ou "servidor" | nivel: "INFO", "AVISO" ou "ERRO"
    c = ligar()
    c.execute("INSERT INTO eventos (ts, origem, nivel, mensagem) VALUES (?,?,?,?)",
              (int(time.time()), origem, nivel, mensagem))
    c.commit()
    c.close()


def ultimos_eventos(n=20):
    c = ligar()
    linhas = c.execute("SELECT * FROM eventos ORDER BY id DESC LIMIT ?", (n,)).fetchall()
    c.close()
    return [dict(l) for l in linhas]


# ------------------------------------------------------------ manutenção
def apagar_antigos():
    # apaga leituras e eventos com mais de DIAS_A_GUARDAR dias (para o cartão SD não encher)
    limite = int(time.time()) - DIAS_A_GUARDAR * 86400
    c = ligar()
    c.execute("DELETE FROM leituras WHERE ts < ?", (limite,))
    c.execute("DELETE FROM eventos WHERE ts < ?", (limite,))
    c.commit()
    c.close()


if __name__ == "__main__":
    # correr "python3 basedados.py" só cria a base de dados (se não existir) e mostra o conteúdo
    iniciar()
    print("Base de dados:", FICHEIRO)
    print("Utilizadores:", listar_utilizadores())
    print("Atuadores:   ", obter_atuadores())
    print("Parâmetros:  ", obter_parametros())
    print("Últimas leituras:", ultimas_leituras(3))
    print("Últimos eventos: ", ultimos_eventos(5))
