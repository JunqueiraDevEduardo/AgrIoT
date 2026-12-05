# ==================================================
# calibrar_solo.py - Calibração do sensor capacitivo de solo (relatório, tabela 3.1)
#
# Correr (dentro de ~/agriot/raspberry):
#   python3 testes/calibrar_solo.py
#
# 1. Sensor limpo e seco, ao ar          -> 50 amostras -> TENSAO_SECO
# 2. Sensor em água, ATÉ À LINHA (não acima) -> espera estabilizar -> 50 amostras -> TENSAO_MOLHADO
# No fim diz os valores a pôr no sensores/ADC_1115.py
# ==================================================

import os
import sys
import time

PASTA_RASPBERRY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PASTA_RASPBERRY, "sensores"))
import ADC_1115

AMOSTRAS = 50


def recolher(nome):
    valores = []
    for i in range(AMOSTRAS):
        v, raw = ADC_1115.read_adc()
        valores.append(v)
        print(f"  {nome} {i + 1:2d}/{AMOSTRAS}: {v:.4f} V")
        time.sleep(0.2)
    media = sum(valores) / len(valores)
    print(f"  -> média {media:.4f} V | mínimo {min(valores):.4f} | máximo {max(valores):.4f}")
    if max(valores) - min(valores) > 0.05:
        print("  ATENÇÃO: variou mais de 0.05 V. O sensor ainda não estava estável; repete.")
    return media


input("1) Sensor LIMPO e SECO, ao ar (sem tocar). ENTER para começar...")
seco = recolher("seco")

input("2) Mete o sensor em água ATÉ À LINHA BRANCA (a parte eletrónica fora de água). ENTER...")
print("  A esperar 20 s para estabilizar...")
time.sleep(20)
molhado = recolher("molhado")

print()
print("Põe estes valores no sensores/ADC_1115.py:")
print(f"TENSAO_SECO = {seco:.2f}")
print(f"TENSAO_MOLHADO = {molhado:.2f}")
