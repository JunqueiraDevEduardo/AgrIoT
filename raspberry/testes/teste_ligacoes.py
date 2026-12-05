# ==================================================
# teste_ligacoes.py - Testa se cada componente está bem ligado
#
# Correr (dentro de ~/agriot/raspberry):
#   sudo systemctl start pigpiod        (se ainda não estiver a correr)
#   python3 testes/teste_ligacoes.py
#
# Testa por esta ordem, um de cada vez:
#   1. Dispositivos I2C (BME280 0x76, ADS1115 0x48, OLED 0x3C)
#   2. BME280      -> temperatura, humidade, pressão
#   3. ADS1115     -> tensão do sensor de solo (A0)
#   4. OLED        -> escreve texto no ecrã
#   5. LED         -> pisca 3 vezes
#   6. Botão       -> conta pressões durante 10 s
#   7. Relé        -> liga 3 s (deve ouvir-se o "clic")
#   8. Ventoinha   -> PWM 0/30/60/100 % e lê as RPM
#
# No fim mostra um resumo OK / FALHOU.
# Se ligaste algum pino diferente, muda só os números aqui em baixo.
# ==================================================

import os
import sys
import time

import pigpio
from smbus2 import SMBus

# ---------------- pinos (numeração GPIO / BCM, como no esquema) ----------------
LED_PIN = 16        # pino físico 36
BOTAO_PIN = 11      # pino físico 23 (botão entre o GPIO e o GND)
RELE_PIN = 17       # pino físico 11
PWM_PIN = 12        # pino físico 32 (fio azul da ventoinha)
TACH_PIN = 13       # pino físico 33 (fio verde da ventoinha)

RELE_ATIVO_BAIXO = True   # igual ao aquecimento.py
PWM_FREQ = 25000          # 25 kHz (ventoinhas de 4 pinos)
PULSOS_POR_VOLTA = 2

END_BME280 = 0x76
END_ADS1115 = 0x48
END_OLED = 0x3C

# para conseguir importar os ficheiros da pasta sensores/
PASTA_RASPBERRY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PASTA_RASPBERRY, "sensores"))

resultados = {}


def titulo(texto):
    print()
    print("=" * 50)
    print(texto)
    print("=" * 50)


def perguntar(texto):
    # devolve True se o utilizador responder s
    resposta = input(texto + " [s/n]: ").strip().lower()
    return resposta == "s"


# ---------------- ligação ao pigpio e ao I2C ----------------
pi = pigpio.pi()
if not pi.connected:
    print("ERRO: o pigpiod não está a correr. Faz: sudo systemctl start pigpiod")
    sys.exit(1)

bus = SMBus(1)

# estado seguro antes de tudo: relé, LED e ventoinha desligados
pi.set_mode(RELE_PIN, pigpio.OUTPUT)
pi.write(RELE_PIN, 1 if RELE_ATIVO_BAIXO else 0)
pi.set_mode(LED_PIN, pigpio.OUTPUT)
pi.write(LED_PIN, 0)
pi.hardware_PWM(PWM_PIN, PWM_FREQ, 0)

# ---------------- 1. I2C ----------------
titulo("1. Dispositivos I2C")
for nome, endereco in (("BME280", END_BME280), ("ADS1115", END_ADS1115), ("OLED", END_OLED)):
    try:
        bus.read_byte(endereco)
        print(f"  {nome:8s} 0x{endereco:02X}  -> responde")
        resultados["I2C " + nome] = True
    except OSError:
        print(f"  {nome:8s} 0x{endereco:02X}  -> NÃO responde (verifica SDA/SCL/VCC/GND)")
        resultados["I2C " + nome] = False

# ---------------- 2. BME280 ----------------
titulo("2. BME280 (temperatura, humidade, pressão)")
if resultados["I2C BME280"]:
    try:
        chip_id = bus.read_byte_data(END_BME280, 0xD0)
        print(f"  ID do chip: 0x{chip_id:02X} (BME280 = 0x60, BMP280 = 0x58)")
        import bme280
        bme280.init_bme280()
        for i in range(3):
            time.sleep(1)
            raw = bme280.i2cbus.read_i2c_block_data(END_BME280, 0xF7, 8)
            adc_P = (raw[0] << 12) | (raw[1] << 4) | (raw[2] >> 4)
            adc_T = (raw[3] << 12) | (raw[4] << 4) | (raw[5] >> 4)
            adc_H = (raw[6] << 8) | raw[7]
            t = bme280.read_temperature(adc_T)
            p = bme280.read_pressure(adc_P)
            h = bme280.read_humidity(adc_H)
            print(f"  T = {t:5.2f} °C | HR = {h:5.2f} % | P = {p:7.2f} hPa")
        # valores plausíveis para dentro de casa
        resultados["BME280"] = chip_id == 0x60 and 0 < t < 50 and 900 < p < 1100
    except Exception as e:
        print("  ERRO:", e)
        resultados["BME280"] = False
else:
    print("  Saltado (não responde no I2C)")
    resultados["BME280"] = False

# ---------------- 3. ADS1115 + sensor de solo ----------------
titulo("3. ADS1115 + sensor de solo (A0)")
if resultados["I2C ADS1115"]:
    try:
        import ADC_1115
        print("  Sensor ao ar (seco):")
        for i in range(3):
            v, raw = ADC_1115.read_adc()
            print(f"    tensão = {v:.4f} V | raw = {raw}")
            time.sleep(0.5)
        input("  Agora mete o sensor em água (até à linha) e carrega ENTER...")
        for i in range(3):
            v2, raw = ADC_1115.read_adc()
            print(f"    tensão = {v2:.4f} V | raw = {raw}")
            time.sleep(0.5)
        print("  (seco deve dar mais tensão do que molhado; anota os valores para a calibração)")
        resultados["ADS1115 + solo"] = v > v2 and 0.3 < v < 3.4
    except Exception as e:
        print("  ERRO:", e)
        resultados["ADS1115 + solo"] = False
else:
    print("  Saltado (não responde no I2C)")
    resultados["ADS1115 + solo"] = False

# ---------------- 4. OLED ----------------
titulo("4. Ecrã OLED")
if resultados["I2C OLED"]:
    try:
        from luma.core.interface.serial import i2c
        from luma.core.render import canvas
        from luma.oled.device import ssd1306
        ecra = ssd1306(i2c(port=1, address=END_OLED), width=128, height=64)
        with canvas(ecra) as desenho:
            desenho.text((0, 0), "AgrIoT", fill="white")
            desenho.text((0, 20), "Teste OLED", fill="white")
            desenho.text((0, 40), "Ligacao OK", fill="white")
        resultados["OLED"] = perguntar("  Aparece 'AgrIoT / Teste OLED / Ligacao OK' no ecrã?")
        ecra.clear()
    except Exception as e:
        print("  ERRO:", e)
        resultados["OLED"] = False
else:
    print("  Saltado (não responde no I2C)")
    resultados["OLED"] = False

# ---------------- 5. LED ----------------
titulo(f"5. LED (GPIO{LED_PIN})")
for i in range(3):
    pi.write(LED_PIN, 1)
    time.sleep(0.5)
    pi.write(LED_PIN, 0)
    time.sleep(0.5)
resultados["LED"] = perguntar("  O LED piscou 3 vezes?")

# ---------------- 6. Botão ----------------
titulo(f"6. Botão (GPIO{BOTAO_PIN})")
pi.set_mode(BOTAO_PIN, pigpio.INPUT)
pi.set_pull_up_down(BOTAO_PIN, pigpio.PUD_UP)
pi.set_glitch_filter(BOTAO_PIN, 20000)   # ignora ressaltos < 20 ms
estado_repouso = pi.read(BOTAO_PIN)
print(f"  Estado em repouso: {estado_repouso} (deve ser 1; se for 0 o botão está sempre fechado)")
cb_botao = pi.callback(BOTAO_PIN, pigpio.FALLING_EDGE)
print("  Carrega no botão 5 vezes nos próximos 10 segundos...")
time.sleep(10)
pressoes = cb_botao.tally()
cb_botao.cancel()
print(f"  Pressões contadas: {pressoes}")
resultados["Botão"] = estado_repouso == 1 and pressoes == 5

# ---------------- 7. Relé ----------------
titulo(f"7. Relé + resistência (GPIO{RELE_PIN})")
input("  Vai ligar o relé durante 3 s. ENTER para continuar...")
pi.write(RELE_PIN, 0 if RELE_ATIVO_BAIXO else 1)
print("  Relé LIGADO")
time.sleep(3)
pi.write(RELE_PIN, 1 if RELE_ATIVO_BAIXO else 0)
print("  Relé DESLIGADO")
resultados["Relé"] = perguntar("  Ouviste o clic ao ligar e ao desligar (e acendeu o LED do módulo)?")

# ---------------- 8. Ventoinha ----------------
titulo(f"8. Ventoinha (PWM GPIO{PWM_PIN}, tacómetro GPIO{TACH_PIN})")
pi.set_mode(TACH_PIN, pigpio.INPUT)
pi.set_pull_up_down(TACH_PIN, pigpio.PUD_UP)
pi.set_glitch_filter(TACH_PIN, 100)
cb_tach = pi.callback(TACH_PIN, pigpio.FALLING_EDGE)
rpm_lidas = []
for duty in (0, 30, 60, 100):
    pi.hardware_PWM(PWM_PIN, PWM_FREQ, duty * 10000)
    time.sleep(4)                    # espera estabilizar
    cb_tach.reset_tally()
    time.sleep(2)
    rpm = cb_tach.tally() / PULSOS_POR_VOLTA * 60 / 2
    rpm_lidas.append(rpm)
    print(f"  PWM {duty:3d}% -> {rpm:5.0f} RPM")
pi.hardware_PWM(PWM_PIN, PWM_FREQ, 0)
cb_tach.cancel()
# as RPM devem subir com o PWM
resultados["Ventoinha PWM + RPM"] = rpm_lidas[3] > rpm_lidas[1] > 0

# ---------------- resumo ----------------
pi.write(RELE_PIN, 1 if RELE_ATIVO_BAIXO else 0)
pi.write(LED_PIN, 0)
pi.stop()
bus.close()

titulo("RESUMO")
for nome, ok in resultados.items():
    print(f"  {nome:22s} {'OK' if ok else 'FALHOU'}")
