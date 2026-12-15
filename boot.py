# # This file is executed on every boot (including wake-boot from deepsleep)
# #import esp
# #esp.osdebug(None)
# 
# import network
# import time
# 
# SSID = "Angie"
# PASSWORD = "123456779"
# 
# def conectar_wifi():
#     wlan = network.WLAN(network.STA_IF)
#     wlan.active(False)
#     time.sleep(1)
#     wlan.active(True)
#     
#     if not wlan.isconnected():
#         print("Conectando a WiFi...")
#         wlan.connect(SSID, PASSWORD)
#         
#         timeout = 10
#         while not wlan.isconnected() and timeout > 0:
#             time.sleep(1)
#             print("Intentando...")
#             timeout -= 1
#     
#     if wlan.isconnected():
#         print("Conectado!")
#         print("IP:", wlan.ifconfig()[0])
#     else:
#         print("No se pudo conectar")
# 
# conectar_wifi()
# 
# import webrepl
# webrepl.start()
# 