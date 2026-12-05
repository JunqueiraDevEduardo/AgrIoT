# ==================================================
# Biblioteca do ecrã OLED 0.96" (SSD1306, I2C 0x3C) com páginas
#
# Ligações:
#   VCC -> 3.3V (pino 1) | GND -> GND | SDA -> GPIO2 (pino 3) | SCL -> GPIO3 (pino 5)
# Instalar: pip install luma.oled
#
# Funções:
#   iniciar()          -> liga ao ecrã; devolve True/False (não rebenta se faltar)
#   atualizar(dados)   -> guarda os valores novos e redesenha a página atual
#   proxima_pagina()   -> passa à página seguinte (chamada pelo botão)
#   mensagem(l1, l2..) -> mostra um texto (ex.: erros no arranque)
#   limpar()           -> apaga o ecrã
#
# "dados" é um dicionário; as chaves que faltarem aparecem como "--":
#   temperatura, humidade_ar, pressao, humidade_solo, tensao_solo,
#   ventoinha_duty, ventoinha_rpm, aquecedor, luz, pid, histerese,
#   setpoint, servidor (True/False), erro (texto ou "")
# ==================================================

import threading
import time

from luma.core.interface.serial import i2c
from luma.core.render import canvas
from luma.oled.device import ssd1306

OLED_ADDRESS = 0x3C
NUMERO_PAGINAS = 4

ecra = None
pronto = False
pagina = 0
dados_atuais = {}
lock = threading.Lock()   # o botão e o ciclo principal podem desenhar ao mesmo tempo


def iniciar():
    global ecra, pronto
    try:
        ecra = ssd1306(i2c(port=1, address=OLED_ADDRESS), width=128, height=64)
        pronto = True
    except Exception as e:
        print("[oled] ecrã não disponível:", e)
        pronto = False
    return pronto


def _valor(chave, formato="{:.1f}"):
    v = dados_atuais.get(chave)
    if v is None:
        return "--"
    return formato.format(v)


def _on_off(chave):
    v = dados_atuais.get(chave)
    if v is None:
        return "--"
    return "ON" if v else "OFF"


def _linhas_da_pagina():
    if pagina == 0:
        return ["AMBIENTE (BME280)",
                "Temp:  " + _valor("temperatura") + " C",
                "Hum:   " + _valor("humidade_ar") + " %",
                "Press: " + _valor("pressao", "{:.0f}") + " hPa"]
    if pagina == 1:
        return ["SOLO (ADS1115)",
                "Humidade: " + _valor("humidade_solo") + " %",
                "Tensao:   " + _valor("tensao_solo", "{:.3f}") + " V"]
    if pagina == 2:
        return ["ATUADORES",
                "Vent: " + _valor("ventoinha_duty", "{:.0f}") + "% " + _valor("ventoinha_rpm", "{:.0f}") + "rpm",
                "Aquecedor: " + _on_off("aquecedor"),
                "LED: " + _on_off("luz"),
                "Setpoint: " + _valor("setpoint") + " C"]
    # pagina 3
    erro = dados_atuais.get("erro") or "sem erros"
    return ["SISTEMA",
            "PID: " + _on_off("pid") + "  Hist: " + _on_off("histerese"),
            "Servidor: " + ("OK" if dados_atuais.get("servidor") else "FALHA"),
            erro[:21],
            time.strftime("%H:%M:%S")]


def _desenhar(linhas, rodape=True):
    if not pronto:
        return
    try:
        with canvas(ecra) as desenho:
            for i, texto in enumerate(linhas):
                desenho.text((0, i * 12), str(texto), fill="white")
            if rodape:
                desenho.text((104, 54), f"{pagina + 1}/{NUMERO_PAGINAS}", fill="white")
    except Exception as e:
        print("[oled] erro a desenhar:", e)


def atualizar(dados):
    with lock:
        dados_atuais.update(dados)
        _desenhar(_linhas_da_pagina())


def proxima_pagina():
    global pagina
    with lock:
        pagina = (pagina + 1) % NUMERO_PAGINAS
        _desenhar(_linhas_da_pagina())


def mensagem(*linhas):
    with lock:
        _desenhar(linhas, rodape=False)


def limpar():
    if pronto:
        with lock:
            ecra.clear()


if __name__ == "__main__":
    if iniciar():
        mensagem("AgrIoT", "a arrancar...")
        time.sleep(2)
        atualizar({"temperatura": 21.3, "humidade_ar": 58.0, "pressao": 1007,
                   "humidade_solo": 45.2, "tensao_solo": 1.64,
                   "ventoinha_duty": 30, "ventoinha_rpm": 1245, "aquecedor": False,
                   "luz": True, "setpoint": 25.0, "pid": True, "histerese": True,
                   "servidor": True, "erro": ""})
        for i in range(NUMERO_PAGINAS):
            time.sleep(3)
            proxima_pagina()
        time.sleep(2)
        limpar()
