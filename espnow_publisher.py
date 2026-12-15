import network
import espnow
import json

class ESPNowPublisher:
    def __init__(self, channel=1, broadcast=True):
        # 1. Configurar la interfaz WiFi en modo Station
        self.sta = network.WLAN(network.STA_IF)
        self.sta.active(True)
        self.sta.disconnect() # Asegurar que no intenta conectar a un AP
        
        # Opcional: Configurar canal para coincidir con el receptor
        self.sta.config(channel=channel)

        # 2. Inicializar ESP-NOW
        self.now = espnow.ESPNow()
        self.now.active(True)
        
        self._broadcast_mac = b'\xff\xff\xff\xff\xff\xff'
        self.dest_mac = None

        if broadcast:
            self.add_destination(self._broadcast_mac)

    def add_destination(self, mac_address):
        """Registra una MAC específica para envío Unicast (más confiable)"""
        self.dest_mac = mac_address
        try:
            self.now.add_peer(self.dest_mac)
        except OSError:
            pass

    def send_dict(self, data_dict):
        """Serializa un diccionario y lo envía por ESP-NOW"""
        try:
            msg = json.dumps(data_dict).encode('utf-8')
            
            if len(msg) > 250:
                raise ValueError("El diccionario excede los 250 bytes permitidos por ESP-NOW")
            
            if self.dest_mac is None:
                print("Error: No se ha definido una dirección de destino.")
                return False

            self.now.send(self.dest_mac, msg)
            return True
        except Exception as e:
            print(f"Error al enviar: {e}")
            return False

# --- Ejemplo de uso Emisor ---
if __name__ == "__main__":
    import time
    
    publisher = ESPNowPublisher()
    # publisher.add_destination(b'\x40\x4C\xCA\x54\x58\x10') 

    sensor_data = {
        "id": "C6_Node_01",
        "temp": 25.4,
        "hum": 60,
        "status": "active"
    }

    while True:
        print("Enviando datos...")
        publisher.send_dict(sensor_data)
        time.sleep(5)