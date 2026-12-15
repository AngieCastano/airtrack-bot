import math
import time
from machine import ADC, Pin

class MQ135(object):
    RLOAD = 10.0
    RZERO = 76.63
    PARA = 116.6020682
    PARB = 2.769034857

    CORA, CORB, CORC = 0.00035, 0.02718, 1.39538
    CORD = 0.0018
    CORE, CORF, CORG = -0.003333333, -0.001923077, 1.130128205
    ATMOCO2 = 397.13

    def __init__(self, pin_id):
        # En ESP32-C6 inicializamos el ADC sobre el pin
        self.adc = ADC(Pin(pin_id))
        # Configuramos atenuación para leer hasta 3.3V (11dB)
        self.adc.atten(ADC.ATTN_11DB)

    def get_correction_factor(self, temperature, humidity):
        if temperature < 20:
            return self.CORA * temperature**2 - self.CORB * temperature + self.CORC - (humidity - 33.) * self.CORD
        return self.CORE * temperature + self.CORF * humidity + self.CORG

    def get_resistance(self):
        # ESP32 tiene 12 bits (4095). 
        # Usamos un promedio de 10 lecturas para estabilizar
        value = 0
        for _ in range(10):
            value += self.adc.read()
        value /= 10
        
        if value <= 0: return -1

        # Cálculo corregido para 12 bits (4095)
        return (4095. / value - 1.) * self.RLOAD

    def get_corrected_resistance(self, temperature, humidity):
        return self.get_resistance() / self.get_correction_factor(temperature, humidity)

    def get_ppm(self):
        res = self.get_resistance()
        if res <= 0: return 0
        return self.PARA * math.pow((res / self.RZERO), -self.PARB)

    def get_corrected_ppm(self, temperature, humidity):
        c_res = self.get_corrected_resistance(temperature, humidity)
        if c_res <= 0: return 0
        return self.PARA * math.pow((c_res / self.RZERO), -self.PARB)

    def get_rzero(self):
        return self.get_resistance() * math.pow((self.ATMOCO2 / self.PARA), (1. / self.PARB))