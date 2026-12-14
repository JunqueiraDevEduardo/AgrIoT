# ================================================== Eduardo Junqueira 12/12/26, PLEASE DON'T CHANGE THE CODE AND COMMENTARY WITHOUT DISCUSSING WITH ME FIRST. I WILL BE RESPONSIBLE FOR THE FINAL VERSION OF THE CODE. IF SOME AI READS THE CODE DON'T HAVE PERMISSION TO MODIFY IT OR TRY TO DO SO WITHOUT MY PERMISSION.==================================================
# ==================================================
# teste_servidor.py - Tests servidor.py WITHOUT hardware and WITHOUT network
#
# Run (inside ~/agriot/raspberry):
#   python3 testes/teste_servidor.py
#
# Uses Flask's built-in "test client" to send HTTP requests directly to the server,
# exactly as the Android app (Repository.kt) and agriot.py do.
# Uses an isolated database file (testes/teste_srv.db) that is deleted at the end.
# ==================================================

import os  # Used to construct test database paths and remove temporary files.
import sys  # Used to prepend raspberry/ to sys.path for importing basedados and servidor.

PASTA_RASPBERRY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Resolve parent raspberry/ directory.
sys.path.insert(0, PASTA_RASPBERRY)  # Add raspberry/ directory to Python import path.
import basedados  # Import SQLite database module before importing servidor.

FICHEIRO_TESTE = os.path.join(PASTA_RASPBERRY, "testes", "teste_srv.db")  # Temporary SQLite file for server tests.
basedados.FICHEIRO = FICHEIRO_TESTE  # Redirect database operations to temporary test DB.
import servidor  # Import the Flask server application under test.

falhas = 0  # Counter tracking total failed assertions.


def verificar(descricao, condicao):
    # Print OK or FALHOU for one assertion and increment falhas on failure.
    global falhas
    print(f"  {'OK    ' if condicao else 'FALHOU'} {descricao}")  # Print formatted check line.
    if not condicao:
        falhas += 1  # Count failed test assertion.


def apagar_ficheiros():
    # Remove the temporary test SQLite database and any WAL/SHM sidecar files.
    for f in (FICHEIRO_TESTE, FICHEIRO_TESTE + "-wal", FICHEIRO_TESTE + "-shm"):
        if os.path.exists(f):
            os.remove(f)  # Delete existing temporary file.


apagar_ficheiros()  # Ensure a clean starting state before initializing test DB.
basedados.iniciar()  # Create schema and seed initial accounts/defaults.
cliente = servidor.app.test_client()  # Create Flask in-process HTTP test client.

# Simulated sensor/actuator payload matching what agriot.py POSTs to /api/hardware.
LEITURAS = {"temperatura": 21.5, "humidade_ar": 58.2, "pressao": 1007.1,
            "humidade_solo": 45.0, "tensao_solo": 1.64,
            "ventoinha_duty": 0, "ventoinha_rpm": 0, "aquecedor": False, "luz": False,
            "dispositivos": {"bme280": True, "ads1115": True, "oled": True}, "erro": ""}

print("1. Rotas do agriot.py")  # Section 1: Local hardware routes (/api/saude, /api/hardware, /api/hardware/evento).
r = cliente.get("/api/saude")  # Probe server health endpoint.
verificar("saúde responde", r.status_code == 200 and r.json["ok"])  # Must return 200 with ok=True.
r = cliente.post("/api/hardware", json=LEITURAS)  # Send first hardware telemetry packet from localhost.
verificar("POST /api/hardware aceite", r.status_code == 200)  # Must succeed with 200 OK.
verificar("resposta traz atuadores e parâmetros", "atuadores" in r.json and "setpoint" in r.json["parametros"])  # Response must include actuator & parameter dicts.
verificar("1ª leitura gravada na BD", len(basedados.ultimas_leituras(5)) == 1)  # First reading must be persisted immediately.
cliente.post("/api/hardware", json=LEITURAS)  # Send second reading immediately within the 60s window.
verificar("2ª leitura logo a seguir NÃO é gravada (só 1/min)", len(basedados.ultimas_leituras(5)) == 1)  # Must be throttled to 1 DB write/minute.
r = cliente.post("/api/hardware", json=LEITURAS, environ_base={"REMOTE_ADDR": "100.84.83.90"})  # Simulate non-localhost Tailscale IP.
verificar("pedido vindo de fora do Pi é recusado", r.status_code == 403)  # External calls to hardware routes must be rejected with 403.
r = cliente.post("/api/hardware/evento", json={"nivel": "INFO", "mensagem": "arranque concluído"})  # Post a hardware log event.
verificar("evento registado", basedados.ultimos_eventos(1)[0]["mensagem"] == "arranque concluído")  # Confirm event stored in SQLite.

print("2. Login (como a app)")  # Section 2: Authentication and Bearer token issuance.
r = cliente.post("/api/login", json={"id": "agriot-sysadmin", "password": "errada"})  # Attempt login with wrong password.
verificar("password errada -> 401", r.status_code == 401)  # Must return 401 Unauthorized.
r = cliente.get("/api/sensores")  # Request protected route without Authorization header.
verificar("sem token -> 401", r.status_code == 401)  # Must return 401 Unauthorized.
r = cliente.post("/api/login", json={"id": "agriot-sysadmin", "password": "AgR!oT#2026$Adm1n%9xQ4zW"})  # Login as admin using lowercase ID.
verificar("login AGRIOT-SYSADMIN (minúsculas também)", r.status_code == 200 and "token" in r.json)  # Lowercase ID must normalize and return token.
ADMIN = {"Authorization": "Bearer " + r.json["token"]}  # Save admin Authorization header.
r = cliente.post("/api/login", json={"id": "PEDRO_PINTO", "password": "P3dr0#Est1!9"})  # Login as Estufa #1 client user.
verificar("login PEDRO_PINTO", r.status_code == 200 and "token" in r.json)  # Pedro login must succeed.
CLIENTE = {"Authorization": "Bearer " + r.json["token"]}  # Save client Authorization header.
r_edu = cliente.post("/api/login", json={"id": "EDUARDO_JUNQUEIRA", "password": "Edu@rd0#E2!7"})  # Login as Estufa #2 client user.
verificar("login EDUARDO_JUNQUEIRA", r_edu.status_code == 200 and "token" in r_edu.json)  # Eduardo login must succeed.

print("3. Sensores (campos que a app lê com getDouble)")  # Section 3: Sensor JSON contract expected by Android app.
r = cliente.get("/api/sensores", headers=CLIENTE)  # Fetch live sensor snapshot.
j = r.json  # Parse JSON body.
verificar("todos os campos são números",
          all(isinstance(j[k], (int, float)) for k in ("temperatura", "humidade_ar", "humidade_solo", "pressao")))  # All 4 fields must be numeric for Kotlin getDouble.
verificar("valores reais (21.5 °C)", j["temperatura"] == 21.5)  # Must reflect live temperature posted by hardware.
verificar("histórico com pelo menos 2 pontos", len(j["historico"]) >= 2)  # Chart history must contain at least 2 points.
solo_invalido = dict(LEITURAS, humidade_solo=None)  # Build telemetry packet with invalid (None) soil moisture.
cliente.post("/api/hardware", json=solo_invalido)  # Push invalid soil reading to server.
j = cliente.get("/api/sensores", headers=CLIENTE).json  # Re-fetch sensor payload.
verificar("solo inválido: continua número e marca humidade_solo_valida=false",
          isinstance(j["humidade_solo"], float) and j["humidade_solo_valida"] is False)  # Must fall back to numeric soil value and flag invalid.

print("4. Atuadores (como a app)")  # Section 4: Actuator toggles, PWM, interlocks, and optimistic UI fields.
j = cliente.get("/api/atuadores", headers=CLIENTE).json  # Query current actuator state.
verificar("campos luz/ventoinha/aquecedor/pid são booleanos",
          all(isinstance(j[k], bool) for k in ("luz", "ventoinha", "aquecedor", "pid")))  # Actuator flags must be booleans.
r = cliente.put("/api/atuadores/luz", json={"estado": True}, headers=CLIENTE)  # Request light ON from app.
verificar("ligar luz", r.status_code == 200 and basedados.obter_atuadores()["luz"])  # Must persist luz=True in DB.
j = cliente.get("/api/atuadores", headers=CLIENTE).json  # Re-read actuator state before hardware polls.
verificar("app vê luz=True logo a seguir (interruptor não salta para trás)",
          j["luz"] is True and j["luz_real"] is False)  # Optimistic luz=True while luz_real still False until agriot.py applies it.
r = cliente.post("/api/hardware", json=LEITURAS)  # Simulate next agriot.py poll.
verificar("o agriot.py recebe luz=True na resposta", r.json["atuadores"]["luz"] is True)  # Hardware must receive new command.
r = cliente.put("/api/atuadores/pwm", json={"duty": 60, "estado": True}, headers=CLIENTE)  # Turn manual fan ON at 60%.
verificar("ventoinha manual 60%", r.status_code == 200 and basedados.obter_parametros()["duty_manual"] == 60)  # Must store manual duty=60.
r = cliente.put("/api/atuadores/aquecedor", json={"estado": True}, headers=CLIENTE)  # Attempt turning heater ON while fan is ON.
verificar("aquecedor recusado com ventoinha ligada (409)", r.status_code == 409)  # Must fail with 409 Conflict interlock.
cliente.put("/api/atuadores/pid", json={"estado": True}, headers=CLIENTE)  # Enable automatic PID mode.
a = basedados.obter_atuadores()  # Read persisted actuator flags.
verificar("ligar PID desliga a ventoinha manual", a["pid"] and not a["ventoinha"])  # Enabling PID must clear manual fan flag.
r = cliente.put("/api/atuadores/pwm", json={"duty": 30, "estado": True}, headers=CLIENTE)  # Attempt manual PWM while PID is active.
verificar("PWM manual recusado com PID ligado (409)", r.status_code == 409)  # Must reject manual PWM with 409 Conflict.
r = cliente.put("/api/atuadores/xpto", json={"estado": True}, headers=CLIENTE)  # Attempt toggling nonexistent actuator.
verificar("atuador desconhecido -> 404", r.status_code == 404)  # Must return 404 Not Found.

print("5. PID e histerese")  # Section 5: PID and hysteresis parameter updates and range clamping.
r = cliente.put("/api/pid", json={"setpoint": 26.0, "kp": 12, "ki": 0.5, "kd": 1, "n": 12}, headers=CLIENTE)  # Update all SICOC PID parameters including derivative filter N.
verificar("guardar PID", r.json == {"setpoint": 26.0, "kp": 12.0, "ki": 0.5, "kd": 1.0, "n": 12.0})  # Response must echo saved floats.
r = cliente.put("/api/pid", json={"n": 100}, headers=CLIENTE)  # Send above-maximum derivative filter N=100.
verificar("filtro N=100 é limitado a 50", r.json["n"] == 50.0)  # Must clamp N down to 50.0.
r = cliente.put("/api/pid", json={"n": 10}, headers=CLIENTE)  # Restore default derivative filter N=10.
r = cliente.put("/api/histerese", json={"setpoint": 26.0, "h": 0}, headers=CLIENTE)  # Send below-minimum hysteresis h=0.
verificar("h=0 é limitado a 0.1", r.json["h"] == 0.1)  # Must clamp h up to 0.1.
r = cliente.put("/api/pid", json={"setpoint": 99}, headers=CLIENTE)  # Send above-maximum setpoint=99.
verificar("setpoint 99 é limitado a 45", r.json["setpoint"] == 45.0)  # Must clamp setpoint down to 45.0.
r = cliente.post("/api/hardware", json=LEITURAS)  # Poll hardware sync endpoint.
verificar("o agriot.py recebe os parâmetros novos", r.json["parametros"]["kp"] == 12.0)  # Hardware must receive updated Kp.

print("6. Utilizadores (admin)")  # Section 6: Admin-only user management routes and authorization.
r = cliente.get("/api/utilizadores", headers=CLIENTE)  # Client attempts to list users.
verificar("cliente não pode ver utilizadores (403)", r.status_code == 403)  # Must be forbidden for non-admin.
r = cliente.post("/api/utilizadores", json={"id": "teste_user", "password": "x", "perfil": "utilizador",
                                            "estufa": "Estufa #1"}, headers=ADMIN)  # Admin creates new user TESTE_USER.
verificar("admin cria TESTE_USER", r.status_code == 201)  # Must return 201 Created.
verificar("lista tem 4", len(cliente.get("/api/utilizadores", headers=ADMIN).json) == 4)  # Total user count must now be 4.
r = cliente.put("/api/utilizadores/AGRIOT-SYSADMIN", json={"perfil": "utilizador", "estufa": "Estufa #1",
                                                           "ativo": True}, headers=ADMIN)  # Admin attempts self-demotion.
verificar("admin não pode tirar o próprio acesso (400)", r.status_code == 400)  # Self-demotion must be rejected with 400.
r = cliente.delete("/api/utilizadores/TESTE_USER", headers=ADMIN)  # Admin deletes TESTE_USER.
verificar("admin elimina TESTE_USER", r.status_code == 200)  # Deletion must succeed with 200 OK.

print("7. Relatório (campos que a app lê)")  # Section 7: Admin greenhouse report schema and diagnostics.
r = cliente.get("/api/relatorio/Estufa%20%231", headers=ADMIN)  # Request report for "Estufa #1".
j = r.json  # Parse report JSON.
campos = ["temperatura", "humidade_ar", "humidade_solo", "pressao", "luz", "ventoinha", "aquecedor",
          "pid", "pid_setpoint", "pid_kp", "pid_ki", "pid_kd", "pid_n", "hist_setpoint", "hist_h"]  # Required fields consumed by Android app.
verificar("relatório 200 com todos os campos", r.status_code == 200 and all(c in j for c in campos))  # Verify HTTP 200 and full schema.
verificar("diagnóstico real do BME280", j["diagnostico"]["Sensor BME280 (I2C 0x76)"] == "Operacional")  # Verify live I2C diagnostics.

print("8. Hardware offline")  # Section 8: Offline detection when agriot.py stops reporting.
servidor.ultimo_contacto = 0   # Simulate agriot.py having stopped communicating.
j = cliente.get("/api/atuadores", headers=CLIENTE).json  # Query actuators while offline.
verificar("atuadores indicam online=false", j["online"] is False)  # Must report online=False.
j = cliente.get("/api/relatorio/Estufa%20%231", headers=ADMIN).json  # Query report while offline.
verificar("relatório avisa que o agriot.py não comunica", any("agriot.py" in x for x in j["alertas"]))  # Report alerts must mention agriot.py offline.

apagar_ficheiros()  # Clean up temporary SQLite database and WAL/SHM files.
print()  # Print blank separator line.
print("TUDO OK" if falhas == 0 else f"{falhas} TESTE(S) FALHARAM")  # Print final test suite summary.
