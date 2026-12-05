# ==================================================
# teste_servidor.py - Testa o servidor.py SEM hardware e SEM rede
#
# Correr (dentro de ~/agriot/raspberry):
#   python3 testes/teste_servidor.py
#
# Usa o "cliente de teste" do Flask: faz os pedidos diretamente ao servidor,
# exatamente como a app (Repository.kt) e o agriot.py os vão fazer.
# Usa uma base de dados à parte (testes/teste_srv.db), apagada no fim.
# ==================================================

import os
import sys

PASTA_RASPBERRY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PASTA_RASPBERRY)
import basedados

FICHEIRO_TESTE = os.path.join(PASTA_RASPBERRY, "testes", "teste_srv.db")
basedados.FICHEIRO = FICHEIRO_TESTE
import servidor

falhas = 0


def verificar(descricao, condicao):
    global falhas
    print(f"  {'OK    ' if condicao else 'FALHOU'} {descricao}")
    if not condicao:
        falhas += 1


def apagar_ficheiros():
    for f in (FICHEIRO_TESTE, FICHEIRO_TESTE + "-wal", FICHEIRO_TESTE + "-shm"):
        if os.path.exists(f):
            os.remove(f)


apagar_ficheiros()
basedados.iniciar()
cliente = servidor.app.test_client()

# leituras que o agriot.py vai enviar
LEITURAS = {"temperatura": 21.5, "humidade_ar": 58.2, "pressao": 1007.1,
            "humidade_solo": 45.0, "tensao_solo": 1.64,
            "ventoinha_duty": 0, "ventoinha_rpm": 0, "aquecedor": False, "luz": False,
            "dispositivos": {"bme280": True, "ads1115": True, "oled": True}, "erro": ""}

print("1. Rotas do agriot.py")
r = cliente.get("/api/saude")
verificar("saúde responde", r.status_code == 200 and r.json["ok"])
r = cliente.post("/api/hardware", json=LEITURAS)
verificar("POST /api/hardware aceite", r.status_code == 200)
verificar("resposta traz atuadores e parâmetros", "atuadores" in r.json and "setpoint" in r.json["parametros"])
verificar("1ª leitura gravada na BD", len(basedados.ultimas_leituras(5)) == 1)
cliente.post("/api/hardware", json=LEITURAS)
verificar("2ª leitura logo a seguir NÃO é gravada (só 1/min)", len(basedados.ultimas_leituras(5)) == 1)
r = cliente.post("/api/hardware", json=LEITURAS, environ_base={"REMOTE_ADDR": "100.84.83.90"})
verificar("pedido vindo de fora do Pi é recusado", r.status_code == 403)
r = cliente.post("/api/hardware/evento", json={"nivel": "INFO", "mensagem": "arranque concluído"})
verificar("evento registado", basedados.ultimos_eventos(1)[0]["mensagem"] == "arranque concluído")

print("2. Login (como a app)")
r = cliente.post("/api/login", json={"id": "adm-001", "password": "errada"})
verificar("password errada -> 401", r.status_code == 401)
r = cliente.get("/api/sensores")
verificar("sem token -> 401", r.status_code == 401)
r = cliente.post("/api/login", json={"id": "adm-001", "password": "admin123"})
verificar("login ADM-001 (minúsculas também)", r.status_code == 200 and "token" in r.json)
ADMIN = {"Authorization": "Bearer " + r.json["token"]}
r = cliente.post("/api/login", json={"id": "CLI-001", "password": "1234"})
CLIENTE = {"Authorization": "Bearer " + r.json["token"]}

print("3. Sensores (campos que a app lê com getDouble)")
r = cliente.get("/api/sensores", headers=CLIENTE)
j = r.json
verificar("todos os campos são números",
          all(isinstance(j[k], (int, float)) for k in ("temperatura", "humidade_ar", "humidade_solo", "pressao")))
verificar("valores reais (21.5 °C)", j["temperatura"] == 21.5)
verificar("histórico com pelo menos 2 pontos", len(j["historico"]) >= 2)
solo_invalido = dict(LEITURAS, humidade_solo=None)
cliente.post("/api/hardware", json=solo_invalido)
j = cliente.get("/api/sensores", headers=CLIENTE).json
verificar("solo inválido: continua número e marca humidade_solo_valida=false",
          isinstance(j["humidade_solo"], float) and j["humidade_solo_valida"] is False)

print("4. Atuadores (como a app)")
j = cliente.get("/api/atuadores", headers=CLIENTE).json
verificar("campos luz/ventoinha/aquecedor/pid são booleanos",
          all(isinstance(j[k], bool) for k in ("luz", "ventoinha", "aquecedor", "pid")))
r = cliente.put("/api/atuadores/luz", json={"estado": True}, headers=CLIENTE)
verificar("ligar luz", r.status_code == 200 and basedados.obter_atuadores()["luz"])
j = cliente.get("/api/atuadores", headers=CLIENTE).json
verificar("app vê luz=True logo a seguir (interruptor não salta para trás)",
          j["luz"] is True and j["luz_real"] is False)
r = cliente.post("/api/hardware", json=LEITURAS)
verificar("o agriot.py recebe luz=True na resposta", r.json["atuadores"]["luz"] is True)
r = cliente.put("/api/atuadores/pwm", json={"duty": 60, "estado": True}, headers=CLIENTE)
verificar("ventoinha manual 60%", r.status_code == 200 and basedados.obter_parametros()["duty_manual"] == 60)
r = cliente.put("/api/atuadores/aquecedor", json={"estado": True}, headers=CLIENTE)
verificar("aquecedor recusado com ventoinha ligada (409)", r.status_code == 409)
cliente.put("/api/atuadores/pid", json={"estado": True}, headers=CLIENTE)
a = basedados.obter_atuadores()
verificar("ligar PID desliga a ventoinha manual", a["pid"] and not a["ventoinha"])
r = cliente.put("/api/atuadores/pwm", json={"duty": 30, "estado": True}, headers=CLIENTE)
verificar("PWM manual recusado com PID ligado (409)", r.status_code == 409)
r = cliente.put("/api/atuadores/xpto", json={"estado": True}, headers=CLIENTE)
verificar("atuador desconhecido -> 404", r.status_code == 404)

print("5. PID e histerese")
r = cliente.put("/api/pid", json={"setpoint": 26.0, "kp": 12, "ki": 0.5, "kd": 1}, headers=CLIENTE)
verificar("guardar PID", r.json == {"setpoint": 26.0, "kp": 12.0, "ki": 0.5, "kd": 1.0})
r = cliente.put("/api/histerese", json={"setpoint": 26.0, "h": 0}, headers=CLIENTE)
verificar("h=0 é limitado a 0.1", r.json["h"] == 0.1)
r = cliente.put("/api/pid", json={"setpoint": 99}, headers=CLIENTE)
verificar("setpoint 99 é limitado a 45", r.json["setpoint"] == 45.0)
r = cliente.post("/api/hardware", json=LEITURAS)
verificar("o agriot.py recebe os parâmetros novos", r.json["parametros"]["kp"] == 12.0)

print("6. Utilizadores (admin)")
r = cliente.get("/api/utilizadores", headers=CLIENTE)
verificar("cliente não pode ver utilizadores (403)", r.status_code == 403)
r = cliente.post("/api/utilizadores", json={"id": "cli-002", "password": "x", "perfil": "utilizador",
                                            "estufa": "Estufa #1"}, headers=ADMIN)
verificar("admin cria CLI-002", r.status_code == 201)
verificar("lista tem 3", len(cliente.get("/api/utilizadores", headers=ADMIN).json) == 3)
r = cliente.put("/api/utilizadores/ADM-001", json={"perfil": "utilizador", "estufa": "Estufa #1",
                                                   "ativo": True}, headers=ADMIN)
verificar("admin não pode tirar o próprio acesso (400)", r.status_code == 400)
r = cliente.delete("/api/utilizadores/CLI-002", headers=ADMIN)
verificar("admin elimina CLI-002", r.status_code == 200)

print("7. Relatório (campos que a app lê)")
r = cliente.get("/api/relatorio/Estufa%20%231", headers=ADMIN)
j = r.json
campos = ["temperatura", "humidade_ar", "humidade_solo", "pressao", "luz", "ventoinha", "aquecedor",
          "pid", "pid_setpoint", "pid_kp", "pid_ki", "pid_kd", "hist_setpoint", "hist_h"]
verificar("relatório 200 com todos os campos", r.status_code == 200 and all(c in j for c in campos))
verificar("diagnóstico real do BME280", j["diagnostico"]["Sensor BME280 (I2C 0x76)"] == "Operacional")

print("8. Hardware offline")
servidor.ultimo_contacto = 0   # simula o agriot.py parado
j = cliente.get("/api/atuadores", headers=CLIENTE).json
verificar("atuadores indicam online=false", j["online"] is False)
j = cliente.get("/api/relatorio/Estufa%20%231", headers=ADMIN).json
verificar("relatório avisa que o agriot.py não comunica", any("agriot.py" in x for x in j["alertas"]))

apagar_ficheiros()
print()
print("TUDO OK" if falhas == 0 else f"{falhas} TESTE(S) FALHARAM")
