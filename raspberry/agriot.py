# ==================================================
# agriot.py - Programa central do hardware da estufa AgrIoT
#
# Debug (dentro de ~/agriot/raspberry), com o servidor.py já a correr:
#   python3 agriot.py
#
# Segue os fluxogramas do relatório (figuras 3.1 e 3.2), com estas correções:
#   - ciclo de controlo de 2 s (o servidor grava na BD 1 vez por minuto)
#   - leitura de temperatura inválida -> relé DESLIGADO (segurança)
#   - modos manuais (ventoinha e aquecedor comandados pela app)
#   - relé e ventoinha nunca ligados ao mesmo tempo
#
# agriot.py não está a interagir com a base de dados: apenas comunica com o servidor.py por HTTP (127.0.0.1:5000).
# Se o servidor.py não responder, continua a controlar com os últimos valores recebidos.
# ==================================================

#modules
import json
import os
import signal
import sys
import time
#extensive library for opening URLs
import urllib.request

#package sensors 
PASTA = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(PASTA, "sensores"))

#files sensors 

# Os atuadores primeiro: ao serem importados ficam logo desligados (estado seguro)
import aquecimento
import ventoinha
import led
import bme280
import ADC_1115
import botao
import oled

# ------------------------------------------------------------ configuração
TS = 2.0                          # período do ciclo de controlo (s)
SERVIDOR = "http://127.0.0.1:5000"
TIMEOUT_HTTP = 1.5                # s
ESPERA_SERVIDOR = 30              # s a esperar pelo servidor no arranque
FICHEIRO_LOG = os.path.join(PASTA, "agriot.log")

TEMP_MIN_VALIDA = -10.0           # leituras fora disto são consideradas inválidas
TEMP_MAX_VALIDA = 60.0
TEMP_SEGURANCA = 45.0             # acima disto o relé desliga SEMPRE
AMOSTRAS_SOLO = 5                 # leituras do solo por ciclo (usa-se a mediana)
VARIACAO_SOLO_MAX = 0.10          # V; se as amostras variarem mais, o solo é inválido
CICLOS_REINICIAR_BME = 15         # se o BME280 falhar, tenta reiniciá-lo a cada 15 ciclos (30 s)

# ------------------------------------------------------------ estado
# comandos da app (valores seguros até o servidor responder)
atuadores = {"luz": False, "ventoinha": False, "aquecedor": False, "pid": False, "histerese": False}
parametros = {"setpoint": 25.0, "h": 1.0, "kp": 10.0, "ki": 0.1, "kd": 0.0, "duty_manual": 0.0}

# estado real dos atuadores (o que está mesmo aplicado)
rele_ligado = False
duty_atual = 0.0

# memória do PID
soma_erro = 0.0
erro_anterior = None

dispositivos = {"bme280": False, "ads1115": False, "oled": False}
servidor_ok = False
erro_atual = ""


# ------------------------------------------------------------ registo (log)
def evento(nivel, mensagem):
    # escreve no terminal, no ficheiro agriot.log e (se der) no servidor
    linha = time.strftime("%Y-%m-%d %H:%M:%S") + f" [{nivel}] {mensagem}"
    print(linha)
    try:
        with open(FICHEIRO_LOG, "a") as f:
            f.write(linha + "\n")
    except OSError:
        pass
    pedido_http("/api/hardware/evento", {"nivel": nivel, "mensagem": mensagem})


# ------------------------------------------------------------ comunicação com o servidor
def pedido_http(caminho, dados=None):
    # GET se dados for None, senão POST com JSON. Devolve o JSON da resposta ou None se falhar.
    try:
        if dados is None:
            req = urllib.request.Request(SERVIDOR + caminho)
        else:
            corpo = json.dumps(dados).encode()
            req = urllib.request.Request(SERVIDOR + caminho, data=corpo,
                                         headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=TIMEOUT_HTTP) as resposta:
            return json.loads(resposta.read().decode())
    except Exception:
        return None


# ------------------------------------------------------------ leituras
def ler_temperatura():
    # devolve (T, HR, P) ou (None, None, None) se o BME280 falhar ou der valores absurdos
    try:
        t, h, p = bme280.ler_bme280()
    except Exception:
        return None, None, None
    if not (TEMP_MIN_VALIDA < t < TEMP_MAX_VALIDA) or not (300 < p < 1100):
        return None, None, None
    return t, h, p


def ler_solo():
    # lê várias vezes e usa a mediana
    # devolve (humidade %, tensão, ads_responde); humidade e tensão = None se inválidas
    tensoes = []
    for i in range(AMOSTRAS_SOLO):
        try:
            v, raw = ADC_1115.read_adc()
            tensoes.append(v)
        except Exception:
            return None, None, False   # o ADS1115 não responde no I2C
    tensoes.sort()
    if tensoes[-1] - tensoes[0] > VARIACAO_SOLO_MAX:
        return None, None, True    # ADS ok, mas o sensor está instável -> não se mostra um valor falso
    v = tensoes[len(tensoes) // 2]
    humidade = (ADC_1115.TENSAO_SECO - v) / (ADC_1115.TENSAO_SECO - ADC_1115.TENSAO_MOLHADO) * 100.0
    humidade = max(0.0, min(100.0, humidade))
    return humidade, v, True


# ------------------------------------------------------------ controlo
def calcular_histerese(t, ligado):
    # liga se T < Tset - h; desliga se T >= Tset; entre os dois mantém
    if t < parametros["setpoint"] - parametros["h"]:
        return True
    if t >= parametros["setpoint"]:
        return False
    return ligado


def calcular_pid(t, dt):
    # e = T - Tset; u = Kp*e + Ki*soma(e*dt) + Kd*(e - e_ant)/dt; limitado a 0-100 %
    # só atua se T > Tset (a ventoinha só consegue arrefecer)
    global soma_erro, erro_anterior
    e = t - parametros["setpoint"]
    if e <= 0:
        soma_erro = 0.0
        erro_anterior = e
        return 0.0
    derivada = 0.0 if erro_anterior is None else (e - erro_anterior) / dt
    nova_soma = soma_erro + e * dt
    u = parametros["kp"] * e + parametros["ki"] * nova_soma + parametros["kd"] * derivada
    if 0.0 < u < 100.0:
        soma_erro = nova_soma      # anti-windup: só acumula se a saída não estiver saturada
    erro_anterior = e
    return max(0.0, min(100.0, u))


def reiniciar_pid():
    global soma_erro, erro_anterior
    soma_erro = 0.0
    erro_anterior = None


# ------------------------------------------------------------ fecho limpo
def terminar(sinal=None, frame=None):
    raise KeyboardInterrupt   # o systemd manda SIGTERM ao parar; trata-se igual ao Ctrl+C


signal.signal(signal.SIGTERM, terminar)

# ================================================================ ARRANQUE (figura 3.1)
# 1. atuadores já estão desligados (feito ao importar aquecimento, ventoinha e led)
aquecimento.desligar()
ventoinha.definir_velocidade(0)
led.desligar()

# 2. ecrã primeiro, para poder mostrar o progresso
dispositivos["oled"] = oled.iniciar()
oled.mensagem("AgrIoT", "a arrancar...")

# 3. esperar pelo servidor (se arrancarem juntos, o Flask pode demorar uns segundos)
print("A procurar o servidor em", SERVIDOR)
inicio = time.time()
while time.time() - inicio < ESPERA_SERVIDOR:
    if pedido_http("/api/saude") is not None:
        servidor_ok = True
        break
    time.sleep(2)

evento("INFO", "arranque iniciado")
if not servidor_ok:
    evento("AVISO", "servidor Flask indisponível; a controlar com os valores por defeito")

# 4. sensores I2C
try:
    bme280.init_bme280()
    dispositivos["bme280"] = ler_temperatura()[0] is not None
except Exception:
    dispositivos["bme280"] = False
try:
    ADC_1115.read_adc()
    dispositivos["ads1115"] = True
except Exception:
    dispositivos["ads1115"] = False

em_falta = [nome for nome, ok in dispositivos.items() if not ok]
if em_falta:
    erro_atual = "falha: " + ", ".join(em_falta)
    evento("ERRO", "dispositivos I2C sem resposta: " + ", ".join(em_falta) + " -> modo degradado")
    oled.mensagem("MODO DEGRADADO", erro_atual)
    time.sleep(3)

# 5. botão muda a página do OLED
botao.quando_premido(oled.proxima_pagina)

evento("INFO", "arranque concluído" + (" (modo degradado)" if em_falta else ""))

# ================================================================ CICLO (figura 3.2)
ventoinha.ler_rpm()            # limpa o contador do tacómetro
ultimo_ciclo = time.time()
ciclo = 0

try:
    while True:
        inicio_ciclo = time.time()
        dt = max(0.5, inicio_ciclo - ultimo_ciclo)
        ultimo_ciclo = inicio_ciclo
        ciclo += 1

        # ---- 1. ler sensores
        t, hr, p = ler_temperatura()
        if t is None and ciclo % CICLOS_REINICIAR_BME == 0:
            try:
                bme280.init_bme280()       # o sensor pode ter voltado a ser ligado
                t, hr, p = ler_temperatura()
            except Exception:
                pass
        solo, tensao_solo, ads_ok = ler_solo()
        rpm = ventoinha.ler_rpm()

        # avisa só quando o estado do BME280 muda (para não encher o log)
        if (t is not None) != dispositivos["bme280"]:
            dispositivos["bme280"] = t is not None
            if t is None:
                evento("ERRO", "BME280 sem leitura válida -> aquecimento desligado")
            else:
                evento("INFO", "BME280 voltou a responder")
        if ads_ok != dispositivos["ads1115"]:
            dispositivos["ads1115"] = ads_ok
            evento("INFO" if ads_ok else "ERRO", "ADS1115 " + ("voltou a responder" if ads_ok else "não responde"))
        em_falta = [nome for nome, ok in dispositivos.items() if not ok]
        erro_atual = ("falha: " + ", ".join(em_falta)) if em_falta else ""

        # ---- 2. enviar ao servidor e receber os comandos da app
        resposta = pedido_http("/api/hardware", {
            "temperatura": t, "humidade_ar": hr, "pressao": p,
            "humidade_solo": solo, "tensao_solo": tensao_solo,
            "ventoinha_duty": duty_atual, "ventoinha_rpm": int(rpm),
            "aquecedor": rele_ligado, "luz": atuadores["luz"],
            "dispositivos": dispositivos, "erro": erro_atual,
        })
        if resposta is not None:
            if not servidor_ok:
                evento("INFO", "comunicação com o servidor restabelecida")
            servidor_ok = True
            pid_antes = atuadores["pid"]
            atuadores.update(resposta["atuadores"])
            parametros.update(resposta["parametros"])
            if atuadores["pid"] and not pid_antes:
                reiniciar_pid()
        elif servidor_ok:
            servidor_ok = False
            print(time.strftime("%H:%M:%S"), "[AVISO] servidor não responde; mantenho os últimos valores")

        # ---- 3. aquecimento (relé)
        novo_rele = False
        if t is None:
            novo_rele = False                          # sem temperatura não se aquece
        elif atuadores["histerese"]:
            novo_rele = calcular_histerese(t, rele_ligado)
        elif atuadores["aquecedor"]:
            novo_rele = True                           # manual (app)
        if t is not None and t >= TEMP_SEGURANCA:
            novo_rele = False                          # proteção contra sobreaquecimento

        # ---- 4. ventoinha (PWM)
        if atuadores["pid"]:
            novo_duty = calcular_pid(t, dt) if t is not None else 0.0
        else:
            reiniciar_pid()
            novo_duty = parametros["duty_manual"] if atuadores["ventoinha"] else 0.0
        novo_duty = max(0.0, min(100.0, novo_duty))

        # ---- 5. nunca os dois ao mesmo tempo: na dúvida, desliga o aquecimento
        if novo_rele and novo_duty > 0:
            novo_rele = False
            if rele_ligado:
                evento("AVISO", "relé desligado: ventoinha ligada ao mesmo tempo")

        # ---- 6. aplicar
        if novo_rele != rele_ligado:
            if novo_rele:
                aquecimento.ligar()
            else:
                aquecimento.desligar()
            rele_ligado = novo_rele
        if novo_duty != duty_atual:
            ventoinha.definir_velocidade(novo_duty)
            duty_atual = novo_duty
        led.definir(atuadores["luz"])

        # ---- 7. OLED e terminal
        oled.atualizar({
            "temperatura": t, "humidade_ar": hr, "pressao": p,
            "humidade_solo": solo, "tensao_solo": tensao_solo,
            "ventoinha_duty": duty_atual, "ventoinha_rpm": rpm,
            "aquecedor": rele_ligado, "luz": atuadores["luz"],
            "setpoint": parametros["setpoint"],
            "pid": atuadores["pid"], "histerese": atuadores["histerese"],
            "servidor": servidor_ok, "erro": erro_atual,
        })
        texto_t = f"{t:5.2f}C" if t is not None else "  --  "
        texto_solo = f"{solo:5.1f}%" if solo is not None else "  --  "
        print(f"{time.strftime('%H:%M:%S')} T={texto_t} Tset={parametros['setpoint']:.1f} "
              f"solo={texto_solo} | rele={'ON ' if rele_ligado else 'off'} "
              f"vent={duty_atual:5.1f}% {rpm:4.0f}rpm | "
              f"pid={'ON' if atuadores['pid'] else 'off'} hist={'ON' if atuadores['histerese'] else 'off'} "
              f"luz={'ON' if atuadores['luz'] else 'off'} | servidor={'ok' if servidor_ok else 'FALHA'}")

        # ---- 8. esperar até ao fim do período
        espera = TS - (time.time() - inicio_ciclo)
        if espera > 0:
            time.sleep(espera)

except KeyboardInterrupt:
    pass

finally:
    # estado seguro ao sair (Ctrl+C, systemctl stop ou erro)
    aquecimento.desligar()
    ventoinha.definir_velocidade(0)
    led.desligar()
    oled.mensagem("AgrIoT", "parado")
    evento("INFO", "programa terminado; atuadores desligados")
