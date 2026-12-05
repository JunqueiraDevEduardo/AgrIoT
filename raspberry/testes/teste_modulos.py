# ==================================================
# teste_modulos.py - Testa os módulos de sensores/ todos juntos,
# chamados da mesma forma que o agriot.py os vai chamar.
#
# Correr (dentro de ~/agriot/raspberry):
#   python3 testes/teste_modulos.py
#
# Durante 60 s, de 2 em 2 s:
#   - lê BME280, solo e RPM e mostra no terminal e no OLED
#   - o botão muda a página do OLED
#   - o LED pisca a cada ciclo
#   - a ventoinha sobe 0 -> 25 -> 50 -> 75 -> 100 % a cada 12 s
# O relé NÃO é ligado neste teste. Ctrl+C para parar.
# ==================================================

import os
import sys
import time

PASTA_RASPBERRY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PASTA_RASPBERRY, "sensores"))

import bme280
import ADC_1115
import ventoinha
import aquecimento
import led
import botao
import oled

TS = 2
DURACAO = 60

bme280.init_bme280()
oled.iniciar()
oled.mensagem("AgrIoT", "teste de modulos")
botao.quando_premido(oled.proxima_pagina)
aquecimento.desligar()
time.sleep(1)
ventoinha.ler_rpm()   # limpa o contador

inicio = time.time()
try:
    while time.time() - inicio < DURACAO:
        segundos = time.time() - inicio
        duty = min(100, int(segundos // 12) * 25)
        ventoinha.definir_velocidade(duty)

        t, h, p = bme280.ler_bme280()
        solo, tensao, raw = ADC_1115.read_soil_moisture()
        rpm = ventoinha.ler_rpm()
        led.definir(not led.estado())

        print(f"T={t:5.2f}C HR={h:5.2f}% P={p:7.2f}hPa | solo={solo:5.1f}% ({tensao:.3f}V) | "
              f"vent={duty:3d}% {rpm:5.0f}rpm | LED={'on ' if led.estado() else 'off'} | "
              f"botão={botao.pressoes()}")

        oled.atualizar({"temperatura": t, "humidade_ar": h, "pressao": p,
                        "humidade_solo": solo, "tensao_solo": tensao,
                        "ventoinha_duty": duty, "ventoinha_rpm": rpm,
                        "aquecedor": False, "luz": led.estado(),
                        "setpoint": 25.0, "pid": False, "histerese": False,
                        "servidor": False, "erro": "teste"})
        time.sleep(TS)
except KeyboardInterrupt:
    print("Interrompido")

# estado seguro no fim
ventoinha.definir_velocidade(0)
aquecimento.desligar()
led.desligar()
oled.mensagem("Teste terminado")
print("Fim. Pressões do botão:", botao.pressoes())
