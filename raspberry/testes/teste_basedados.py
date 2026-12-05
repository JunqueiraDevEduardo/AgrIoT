# ==================================================
# teste_basedados.py - Testa todas as funções do basedados.py
#
# Correr (dentro de ~/agriot/raspberry):
#   python3 testes/teste_basedados.py
#
# Usa um ficheiro à parte (testes/teste.db) que é apagado no fim,
# por isso NÃO mexe na base de dados verdadeira (agriot.db).
# ==================================================

import os
import sys

PASTA_RASPBERRY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PASTA_RASPBERRY)
import basedados

FICHEIRO_TESTE = os.path.join(PASTA_RASPBERRY, "testes", "teste.db")
basedados.FICHEIRO = FICHEIRO_TESTE   # usa o ficheiro de teste em vez do agriot.db

falhas = 0


def verificar(descricao, condicao):
    global falhas
    print(f"  {'OK    ' if condicao else 'FALHOU'} {descricao}")
    if not condicao:
        falhas += 1


for f in (FICHEIRO_TESTE, FICHEIRO_TESTE + "-wal", FICHEIRO_TESTE + "-shm"):
    if os.path.exists(f):
        os.remove(f)

print("1. Criar a base de dados")
basedados.iniciar()
basedados.iniciar()   # 2ª vez não pode duplicar nada
verificar("ficheiro criado", os.path.exists(FICHEIRO_TESTE))
verificar("2 utilizadores iniciais", len(basedados.listar_utilizadores()) == 2)

print("2. Login")
verificar("ADM-001 / admin123 aceite", basedados.verificar_password("ADM-001", "admin123"))
verificar("password errada recusada", not basedados.verificar_password("ADM-001", "errada"))
verificar("utilizador inexistente recusado", not basedados.verificar_password("XPTO", "1234"))
verificar("ADM-001 é admin", basedados.obter_utilizador("ADM-001")["perfil"] == "admin")

print("3. Gestão de utilizadores")
verificar("criar CLI-009", basedados.criar_utilizador("CLI-009", "abc", "utilizador", "Estufa #1"))
verificar("não deixa criar repetido", not basedados.criar_utilizador("CLI-009", "x", "utilizador", "Estufa #1"))
basedados.editar_utilizador("CLI-009", "utilizador", "Estufa #2", False, nova_password="nova")
u = basedados.obter_utilizador("CLI-009")
verificar("editar estufa e desativar", u["estufa"] == "Estufa #2" and u["ativo"] is False)
verificar("nova password funciona", basedados.verificar_password("CLI-009", "nova"))
basedados.eliminar_utilizador("CLI-009")
verificar("eliminar", basedados.obter_utilizador("CLI-009") is None)

print("4. Atuadores e parâmetros")
basedados.definir_atuador("luz", True)
basedados.definir_atuador("pid", True)
basedados.definir_atuador("aquecedor", True)
basedados.definir_parametro("setpoint", 27.5)
basedados.definir_parametro("duty_manual", 60)
verificar("luz ligada", basedados.obter_atuadores()["luz"] is True)
verificar("setpoint 27.5", basedados.obter_parametros()["setpoint"] == 27.5)

print("5. Arranque seguro (simula reinício do Pi)")
basedados.iniciar()
a = basedados.obter_atuadores()
p = basedados.obter_parametros()
verificar("aquecedor manual volta a desligado", a["aquecedor"] is False)
verificar("duty manual volta a 0", p["duty_manual"] == 0)
verificar("luz e pid recuperados", a["luz"] is True and a["pid"] is True)
verificar("setpoint recuperado", p["setpoint"] == 27.5)

print("6. Leituras")
basedados.guardar_leitura({"temperatura": 21.0, "humidade_ar": 58, "humidade_solo": 40, "pressao": 1007,
                           "ventoinha_duty": 0, "ventoinha_rpm": 0, "aquecedor": True, "luz": True})
basedados.guardar_leitura({"temperatura": 23.0, "humidade_ar": 57, "humidade_solo": None, "pressao": 1007,
                           "ventoinha_duty": 30, "ventoinha_rpm": 1245, "aquecedor": False, "luz": True})
ult = basedados.ultimas_leituras(2)
verificar("2 leituras guardadas", len(ult) == 2)
verificar("solo inválido fica NULL", ult[0]["humidade_solo"] is None)
verificar("histórico com valores", len(basedados.historico_temperatura()) >= 1)
mn, mx, md = basedados.estatisticas_temperatura()
verificar("mín 21 / máx 23 / média 22", mn == 21.0 and mx == 23.0 and md == 22.0)

print("7. Eventos")
basedados.registar_evento("agriot", "INFO", "arranque iniciado")
basedados.registar_evento("agriot", "ERRO", "BME280 não responde")
ev = basedados.ultimos_eventos(5)
verificar("2 eventos, mais recente primeiro", len(ev) == 2 and ev[0]["nivel"] == "ERRO")

print("8. Limpeza")
basedados.apagar_antigos()
verificar("leituras recentes não são apagadas", len(basedados.ultimas_leituras(5)) == 2)

for f in (FICHEIRO_TESTE, FICHEIRO_TESTE + "-wal", FICHEIRO_TESTE + "-shm"):
    if os.path.exists(f):
        os.remove(f)

print()
print("TUDO OK" if falhas == 0 else f"{falhas} TESTE(S) FALHARAM")
