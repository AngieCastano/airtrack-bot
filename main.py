import bluetooth
import time
from machine import Pin, I2C, ADC
import ssd1306
from drv8833motor import DRV8833Motor
from ble_uart_peripheral import BLEUART
from shtc3 import SHTC3
from mq135 import MQ135
import neopixel
from espnow_publisher import ESPNowPublisher

# Estado Global
# S=Stop, F=Forward, B=Back, L=Left, R=Right
sensor_data = {
    "mode": "s",
    "m_speed": 30,
    "si": 0,
    "sd": 0,
    "t": 0,
    "h": 0,
    "ppm": 0
}

# --- CONFIGURACIÓN HARDWARE ---
i2c = I2C(0, scl=Pin(11), sda=Pin(10), freq=100000)
oled = ssd1306.SSD1306_I2C(128, 32, i2c)

# Sensores Ambientales
try:
    sht = SHTC3(i2c)
    mq = MQ135(1) # Pin 1 (ADC A0)
    print("Sensores inicializados")
except Exception as e:
    print("Error inicializando sensores:", e)

# Seguidores de Línea
line_izq = Pin(2, Pin.IN)
line_der = Pin(3, Pin.IN)

# Buzzer
buzzer = Pin(7, Pin.OUT)

# Led RGB
l_rgb = neopixel.NeoPixel(Pin(8, Pin.OUT), 1)
r_rgb_color = (0,255,0)
led_state = False
def set_led_color(color_tuple):
    l_rgb[0] = color_tuple
    l_rgb.write()

def led_on():
    set_led_color(r_rgb_color)

def led_off():
    set_led_color((0, 0, 0))
    
def toggle_led():
    global led_state
    
    if led_state:
        led_off()
        led_state = False
    else:
        led_on()
        led_state = True

# Motores
motor_der = DRV8833Motor(19, 18, min_speed=60)
motor_izq = DRV8833Motor(21, 20, min_speed=60)

# ESPNOW
publisher = ESPNowPublisher()
publisher.add_destination(b'T2\x04=\xda\xe8') 

def procesar_comando(cmd):
    global sensor_data
    c = cmd.upper().strip()
    
    if c == "F":
        sensor_data["mode"] = "F"
        motor_izq.move(sensor_data["m_speed"]); motor_der.move(sensor_data["m_speed"])
    elif c == "B":
        sensor_data["mode"] = "B"
        motor_izq.move(-sensor_data["m_speed"]); motor_der.move(-sensor_data["m_speed"])
    elif c == "L":
        sensor_data["mode"] = "L"
        motor_izq.move(-sensor_data["m_speed"]); motor_der.move(sensor_data["m_speed"])
    elif c == "R":
        sensor_data["mode"] = "R"
        motor_izq.move(sensor_data["m_speed"]); motor_der.move(-sensor_data["m_speed"])
    elif c == "M":
        sensor_data["mode"] = "LF"
    elif c == "H":
        buzzer.toggle()
    elif c == "X":
        toggle_led()
    elif c == "+":
        sensor_data["m_speed"] = sensor_data["m_speed"]+10 if sensor_data["m_speed"] + 10 < 100 else sensor_data["m_speed"]
    elif c == "-":
        sensor_data["m_speed"] = sensor_data["m_speed"]-10 if sensor_data["m_speed"] -10 > 0 else sensor_data["m_speed"]
    else:
        sensor_data["mode"] = "S"
        motor_izq.stop(); motor_der.stop()
    
    print(f"Recibido: {c}")

# --- CONFIGURACIÓN BLE ---
ble = bluetooth.BLE()
uart = BLEUART(ble, name="ANGIE_BOT")
uart.irq(handler=lambda: procesar_comando(uart.read().decode().strip()))

# --- BUCLE PRINCIPAL ---
# --- Configuración de intervalos (en milisegundos) ---
INTERVALO_SENSORES = 1000  # Leer sensores cada 1 segundo
INTERVALO_OLED = 200      # Actualizar pantalla 5 veces por segundo
INTERVALO_ENVIO = 500     # Enviar datos por ESP-NOW cada 500ms
INTERVALO_LINEA = 50      # Leer seguidores de línea cada 50ms (crítico para el robot)

# --- Inicialización de marcas de tiempo ---
ultimo_sensores = time.ticks_ms()
ultimo_oled = time.ticks_ms()
ultimo_envio = time.ticks_ms()
ultimo_linea = time.ticks_ms()

print("Robot en marcha (Async Mode)...")

try:
    while True:
        ahora = time.ticks_ms()

        if time.ticks_diff(ahora, ultimo_linea) >= INTERVALO_LINEA:
            sensor_data['si'] = "1" if line_izq.value() == 0 else "0"
            sensor_data['sd'] = "1" if line_der.value() == 0 else "0"
            ultimo_linea = ahora
            if sensor_data["mode"] == "LF":
                if line_izq.value() == 0 and line_der.value() == 0:
                    motor_der.move(25)
                    motor_izq.move(0)
                elif line_izq.value() != 0 and line_der.value() != 0:
                    motor_der.move(25)
                    motor_izq.move(0)
                elif line_izq.value() == 0:
                    motor_der.move(25)
                    motor_izq.move(5)
                elif line_der.value() == 0:
                    motor_der.move(5)
                    motor_izq.move(25)

        if time.ticks_diff(ahora, ultimo_sensores) >= INTERVALO_SENSORES:
            try:
                t, h = sht.measurements
                ppm = mq.get_corrected_ppm(t, h)
                sensor_data['t'] = t
                sensor_data['h'] = h
                sensor_data['ppm'] = int(ppm)
            except:
                print("Error en sensores SHT/MQ")
            ultimo_sensores = ahora

        if time.ticks_diff(ahora, ultimo_oled) >= INTERVALO_OLED:
            oled.fill(0)
            oled.text("M:{} | L:{} {}".format(sensor_data['mode'], sensor_data['si'], sensor_data['sd']), 0, 0)
            oled.text("T:{:0.1f}C H:{:0.1f}%".format(sensor_data['t'], sensor_data['h']), 0, 11)
            oled.text("GAS:{} PPM".format(sensor_data['ppm']), 0, 22)
            oled.show()
            ultimo_oled = ahora

        if time.ticks_diff(ahora, ultimo_envio) >= INTERVALO_ENVIO:
            publisher.send_dict(sensor_data)
#             ble_msg = "{},{},{},{},{},{}".format(sensor_data['mode'],sensor_data['si'],sensor_data['sd'],sensor_data['t'],sensor_data['h'],sensor_data['ppm'])
#             uart.write(ble_msg)
            ultimo_envio = ahora

        time.sleep_ms(1)
except KeyboardInterrupt:
    print("Apagando...")
finally:
    motor_izq.stop()
    motor_der.stop()
    oled.fill(0)
    oled.text("SISTEMA OFF", 20, 12)
    oled.show()