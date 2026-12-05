# ==================================================
# Biblioteca do botão (muda a página do OLED)
#
# Ligações:
#   Um terminal -> GPIO11 (pino 23)
#   Outro       -> GND
#   (usa a resistência de pull-up interna: repouso = 1, premido = 0)
#   O SPI tem de estar desativado (o GPIO11 é o SCLK do SPI).
#
# Funções:
#   quando_premido(funcao)  -> a funcao é chamada sozinha a cada pressão
#   pressoes()              -> total de pressões desde o arranque
#   parar()                 -> cancela e fecha o pigpio
#
# Anti-ressalto (debounce) em dois níveis:
#   - filtro do pigpio: ignora pulsos com menos de 20 ms
#   - por software: ignora pressões a menos de 200 ms da anterior
# ==================================================

import time
import pigpio

BOTAO_PIN = 11             # GPIO11 (pino 23)
FILTRO_US = 20000          # 20 ms
INTERVALO_MINIMO = 0.2     # 200 ms entre pressões

total_pressoes = 0
ultima_pressao = 0.0
funcao_a_chamar = None
cb = None

pi = pigpio.pi()
if not pi.connected:
    raise SystemExit("pigpiod não está a correr: sudo systemctl start pigpiod")

pi.set_mode(BOTAO_PIN, pigpio.INPUT)
pi.set_pull_up_down(BOTAO_PIN, pigpio.PUD_UP)
pi.set_glitch_filter(BOTAO_PIN, FILTRO_US)


def _premido(gpio, level, tick):
    # O pigpio chama esta função sozinho quando o botão desce para 0
    global total_pressoes, ultima_pressao
    agora = time.time()
    if agora - ultima_pressao < INTERVALO_MINIMO:
        return  # ressalto, ignora
    ultima_pressao = agora
    total_pressoes += 1
    if funcao_a_chamar is not None:
        try:
            funcao_a_chamar()
        except Exception as e:
            print("[botao] erro na função do botão:", e)


def quando_premido(funcao):
    global funcao_a_chamar
    funcao_a_chamar = funcao


def pressoes():
    return total_pressoes


def parar():
    cb.cancel()
    pi.stop()


cb = pi.callback(BOTAO_PIN, pigpio.FALLING_EDGE, _premido)

if __name__ == "__main__":
    def mostrar():
        print(f"Botão premido! Total: {pressoes()}")

    quando_premido(mostrar)
    print("Carrega no botão (Ctrl+C para sair)...")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        parar()
