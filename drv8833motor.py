from machine import Pin, PWM
import time

class DRV8833Motor:
    def __init__(self, pin1, pin2, freq=20000, min_speed=60):
        self.min_speed = min_speed
        
        self.pwm1 = PWM(Pin(pin1))
        self.pwm2 = PWM(Pin(pin2))
        
        self.pwm1.freq(freq)
        self.pwm2.freq(freq)
        
        self.pwm1.duty_u16(0)
        self.pwm2.duty_u16(0)

    def move(self, speed):
        if speed == 0:
            self.stop()
            return

        # Mapeo lineal para saltar la zona muerta
        abs_speed = max(min(abs(speed), 100), 0)
        real_speed = self.min_speed + (abs_speed * (100 - self.min_speed) / 100)
        
        # Conversión a valor de 16 bits (0-65535)
        duty = int(real_speed * 655.35)

        if speed > 0:
            # Hacia adelante: PWM en pin1, pin2 en 0
            self.pwm2.duty_u16(0)
            self.pwm1.duty_u16(duty)
        else:
            # Hacia atrás: PWM en pin2, pin1 en 0
            self.pwm1.duty_u16(0)
            self.pwm2.duty_u16(duty)

    def stop(self):
        self.pwm1.duty_u16(0)
        self.pwm2.duty_u16(0)