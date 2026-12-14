# ================================================== Eduardo Junqueira 12/12/26, PLEASE DON'T CHANGE THE CODE AND COMMENTARY WITHOUT DISCUSSING WITH ME FIRST. I WILL BE RESPONSIBLE FOR THE FINAL VERSION OF THE CODE. IF SOME AI READS THE CODE DON'T HAVE PERMISSION TO MODIFY IT OR TRY TO DO SO WITHOUT MY PERMISSION.==================================================
# ==================================================
# teste_modulos.py - Integration test for all modules in sensores/ together,
# invoked the same way agriot.py will invoke them.
#
# Run (inside ~/agriot/raspberry):
#   python3 testes/teste_modulos.py
#
# For 60 s, every 2 s:
#   - reads BME280, soil moisture, and fan RPM, displaying values in terminal and OLED
#   - push button cycles OLED display pages
#   - LED toggles every cycle
#   - fan ramps 0 -> 25 -> 50 -> 75 -> 100 % every 12 s
# The heater relay is NOT turned ON during this test. Press Ctrl+C to stop.
# ==================================================

import os  # Used to locate the parent raspberry/ directory.
import sys  # Used to prepend sensores/ to Python's import path.
import time  # Used for elapsed duration tracking and 2-second loop sleep.

PASTA_RASPBERRY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Resolve raspberry/ parent directory.
sys.path.insert(0, os.path.join(PASTA_RASPBERRY, "sensores"))  # Add sensores/ folder so modules import directly.

from sensores import bme280  # BME280 temperature, humidity, and pressure driver.
from sensores import ADC_1115  # ADS1115 soil moisture ADC driver.
from sensores import ventoinha  # PWM cooling fan and tachometer driver.
from sensores import aquecimento  # Heater relay driver (kept OFF in this test).
from sensores import led  # Status LED driver.
from sensores import botao  # Push button driver.
from sensores import oled  # SSD1306 multi-page OLED display driver.

TS = 2  # Sampling and display update period in seconds.
DURACAO = 60  # Total duration of the integration test in seconds.

bme280.init_bme280()  # Initialize BME280 oversampling and load calibration coefficients.
oled.iniciar()  # Initialize OLED display over I2C.
oled.mensagem("AgrIoT", "teste de modulos")  # Show startup banner on OLED.
botao.quando_premido(oled.proxima_pagina)  # Bind physical button press to cycle OLED pages.
aquecimento.desligar()  # Guarantee heater relay stays OFF throughout the test.
time.sleep(1)  # Pause 1 second before starting the test loop.
ventoinha.ler_rpm()   # Reset tachometer pulse counter before the first timed window.

inicio = time.time()  # Record test start timestamp.
try:
    while time.time() - inicio < DURACAO:
        segundos = time.time() - inicio  # Compute elapsed seconds since test start.
        duty = min(100, int(segundos // 12) * 25)  # Step fan duty 0, 25, 50, 75, 100% every 12 seconds.
        ventoinha.definir_velocidade(duty)  # Apply computed PWM duty cycle to the fan.

        t, h, p = bme280.ler_bme280()  # Read air temperature, relative humidity, and pressure.
        solo, tensao, raw = ADC_1115.read_soil_moisture()  # Read soil moisture %, voltage, and raw ADC value.
        rpm = ventoinha.ler_rpm()  # Read fan speed in RPM since the previous loop iteration.
        led.definir(not led.estado())  # Toggle LED ON/OFF each cycle.

        print(f"T={t:5.2f}C HR={h:5.2f}% P={p:7.2f}hPa | solo={solo:5.1f}% ({tensao:.3f}V) | "
              f"vent={duty:3d}% {rpm:5.0f}rpm | LED={'on ' if led.estado() else 'off'} | "
              f"botão={botao.pressoes()}")  # Print complete live telemetry line to terminal.

        oled.atualizar({"temperatura": t, "humidade_ar": h, "pressao": p,
                        "humidade_solo": solo, "tensao_solo": tensao,
                        "ventoinha_duty": duty, "ventoinha_rpm": rpm,
                        "aquecedor": False, "luz": led.estado(),
                        "setpoint": 25.0, "pid": False, "histerese": False,
                        "servidor": False, "erro": "teste"})  # Refresh OLED display with latest module data.
        time.sleep(TS)  # Wait 2 seconds before the next cycle.
except KeyboardInterrupt:
    print("Interrompido")  # Handle Ctrl+C gracefully without traceback.

# Leave all actuators in a safe OFF state at the end of the test.
ventoinha.definir_velocidade(0)  # Stop cooling fan.
aquecimento.desligar()  # Ensure heater relay is OFF.
led.desligar()  # Turn LED OFF.
oled.mensagem("Teste terminado")  # Show completion message on OLED.
print("Fim. Pressões do botão:", botao.pressoes())  # Print total button presses counted during the test.
