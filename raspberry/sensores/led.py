# ==================================================
# Biblioteca do LED (comandado pela app)
#
# Ligações:
#   GPIO16 (pino 36) -> resistência 330 ohm -> ânodo do LED (perna comprida)
#   cátodo do LED (perna curta) -> GND
#
# Funções:
#   ligar()      -> acende o LED
#   desligar()   -> apaga o LED
#   definir(v)   -> True acende, False apaga
#   estado()     -> True se estiver aceso
#   parar()      -> apaga e fecha o pigpio
# ==================================================

import time
import pigpio

LED_PIN = 16           # GPIO16 (pino 36)

pi = pigpio.pi()
if not pi.connected:
    raise SystemExit("pigpiod não está a correr: sudo systemctl start pigpiod")

pi.set_mode(LED_PIN, pigpio.OUTPUT)


def ligar():
    pi.write(LED_PIN, 1)


def desligar():
    pi.write(LED_PIN, 0)


def definir(valor):
    if valor:
        ligar()
    else:
        desligar()


def estado():
    return pi.read(LED_PIN) == 1


def parar():
    desligar()
    pi.stop()


# Garante que arranca apagado
desligar()

if __name__ == "__main__":
    for i in range(3):
        print("LED aceso")
        ligar()
        time.sleep(1)
        print("LED apagado")
        desligar()
        time.sleep(1)
