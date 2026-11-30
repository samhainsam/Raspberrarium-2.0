"""
Raspberrarium — main.py VERSIÓN FINAL
TODO se inicializa dentro de main(), nada global
"""

import time
import network
import ntptime
import machine
import neopixel
import socket
from machine import SoftI2C, Pin
from config import WIFI_SSID, WIFI_PASSWORD

# ---------------------------------------------------------------------------
# CONFIG WiFi
# ---------------------------------------------------------------------------
WIFI_SSID     = "YOUR_WIFI"
WIFI_PASSWORD = "YOUR_PASSWORD"

# ---------------------------------------------------------------------------
# CONFIG Importaciones
# ---------------------------------------------------------------------------
from time_steps import (
    LATITUDE, LONGITUDE, UTC_OFFSET_HOURS,
    LED_COUNT, LED_PIN, BRIGHTNESS_LEVEL,
    MOON_WINDOW_SECONDS, REFRESH_SECONDS, MOON_COLOR,
    apply_brightness, scale_color, get_moon_led_state,
    get_sun_times, state_at_time,
)

# ---------------------------------------------------------------------------
# Helpers de LED
# ---------------------------------------------------------------------------
def set_all(np, rgb, brightness, led_count):
    b = max(0.0, min(1.0, brightness))
    color = (int(rgb[0] * b), int(rgb[1] * b), int(rgb[2] * b))
    for i in range(led_count):
        np[i] = color
    np.write()

def set_moon(np, left_factor, middle_factor, right_factor, brightness, moon_color):
    b = max(0.0, min(1.0, brightness))
    np[0] = scale_color(moon_color, left_factor   * b)
    np[1] = scale_color(moon_color, middle_factor * b)
    np[2] = scale_color(moon_color, right_factor  * b)
    np.write()

# ---------------------------------------------------------------------------
# WiFi y NTP
# ---------------------------------------------------------------------------
def connect_wifi(ssid, password):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.config(pm=0xa11140)
    if not wlan.isconnected():
        print("Conectando a WiFi... 🛜")
        wlan.connect(ssid, password)
        timeout = 20
        while not wlan.isconnected() and timeout > 0:
            time.sleep(1)
            timeout -= 1
            print(".", end="")
        print()
    if wlan.isconnected():
        print("🛜 WiFi conectado:", wlan.ifconfig()[0])
        print()
        return True
    print("️Error: No se pudo conectar al WiFi")
    return False

#

def sync_time():
    try:
        ntptime.settime()
        print("🕢 Hora sincronizada por NTP (UTC)")
        return True
    except Exception as e:
        print("ERROR NTP:", e)
        return False

# ---------------------------------------------------------------------------
# Hora local
# ---------------------------------------------------------------------------
def now_local(utc_offset):
    return time.localtime(time.time() + utc_offset * 3600)

def time_to_seconds(h, m, s=0):
    return h * 3600 + m * 60 + s

def hhmm(seconds):
    return "%02d:%02d" % (seconds // 3600, (seconds % 3600) // 60)
# ---------------------------------------------------------------------------
# Servidor Web
# ---------------------------------------------------------------------------

def create_web_page(temp, hum, moon_name, moon_val, lt=None):
    if lt is None:
        hora = "--:--"
        fecha = "--/--/----"
    else:
        hora = "%02d:%02d" % (lt[3], lt[4])
        fecha = "%02d/%02d/%04d" % (lt[2], lt[1], lt[0])

    html = """<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Raspberrarium</title>
   <style>
    body {{ font-family: Verdana; text-align: center; padding: 20px; background-color: #DDA0DD; color: #FAEBD7; min-height: 100vh; }}
    body, h1, .label, .data, .icon, .footer, p, div {{ color: #FAEBD7; }}
    .card {{ background-color: #DA70D6; border-radius: 15px; padding: 20px; margin: 15px auto; max-width: 300px; }}
    h1 {{ font-size: 2em; margin-bottom: 10px; color: LemonChiffon; }}
    .data {{ font-size: 2.5em; margin: 10px 0; font-weight: bold; }}
    .icon {{ font-size: 2em; margin-bottom: 5px; }}
    .label {{ font-size: 0.9em; opacity: 0.9; }}
    .refresh {{ background: #4CAF50; border: none; color: #FAEBD7; padding: 12px 24px; text-align: center; text-decoration: none; display: inline-block; font-size: 16px; margin: 15px 0; cursor: pointer; border-radius: 8px; font-weight: bold; }}
    .footer {{ font-size: 0.8em; opacity: 0.7; margin-top: 20px; }}
</style>
</head>
<body>
    <h1>🌱 Raspberrarium 🌱</h1>
    <div class="card">
        <div class="icon">🌡️</div>
        <div class="label">Temperatura</div>
        <div class="data">{temp:.1f}°C</div>
    </div>
    <div class="card">
        <div class="icon">💧</div>
        <div class="label">Humedad</div>
        <div class="data">{hum:.1f}%</div>
    </div>
    <div class="card">
        <div class="icon">🌙</div>
        <div class="label">Fase Lunar</div>
        <div class="data" style="font-size: 1.5em;">{moon_name}</div>
        <div class="label">Fase: {moon_val:.1f}</div>
    </div>
    <button class="refresh" onclick="location.reload()">🔄 Actualizar</button>
    <div class="footer">
        <p>Actualizado: {hora} | {fecha}</p>
    </div>
</body>
</html>
""".format(
        temp=temp,
        hum=hum,
        moon_name=moon_name,
        moon_val=moon_val,
        hora=hora,
        fecha=fecha
    )
    return html

def print_status(today, lt, sun_times, moon_name, moon_val, temp, hum):
    print("\n~~~ 🗓️ %02d/%02d/%04d %02d:%02d 🗓 ~~~️" % (today[2], today[1], today[0], lt[3], lt[4]))
    print("Hora actual: %02d:%02d:%02d" % (lt[3], lt[4], lt[5]))
    print("Amanecer: %s | Atardecer: %s" % (hhmm(sun_times['sunrise']), hhmm(sun_times['sunset'])))
    print("🌝 Luna: %s (fase %.2f)" % (moon_name, moon_val))
    print("🌡️ Temp: %.1f°C | 💧 Hum: %.1f%%" % (temp, hum))

# ---------------------------------------------------------------------------
# Bucle principal
# ---------------------------------------------------------------------------
def main():
    # 0. Pequeña pausa al inicio para que el sistema se estabilice
    time.sleep(1)
    print("~~~~~\n")

    # 1. Inicializar LEDs PRIMERO (con pausa)
    print("Inicializando LEDs... 💡")
    try:
        np = neopixel.NeoPixel(machine.Pin(LED_PIN), LED_COUNT)
        # Prueba rápida: encender un LED
        np[0] = (10, 0, 0)  # Rojo tenue
        np.write()
        print("LEDs OK ✅")
        time.sleep(0.2)
        np.fill((0, 0, 0))  # Apagar
        np.write()
    except Exception as e:
        print(f"⚠️ Error en LEDs: {e}")
        np = None

    # 2. WiFi después
    print("\nIniciando WiFi...")
    wifi_ok = connect_wifi(WIFI_SSID, WIFI_PASSWORD)
    if wifi_ok:
        sync_time()
    else:
        print("Sin NTP. La hora puede ser incorrecta.")

    # 3. Sensor DESPUÉS del WiFi (con pausa)
    print("\nInicializando sensor HDC1080...")
    hdc = None
    
    time.sleep(0.5)  # Pausa crítica para que el WiFi libere el bus
    
    try:
        # I2C POR HARDWARE (más robusto)
        from machine import I2C
        i2c = I2C(0, scl=Pin(1), sda=Pin(0), freq=400000)
        
        # Verificar que hay dispositivos en el bus
        devices = i2c.scan()
        print(f"📡 Dispositivos I2C: {[hex(d) for d in devices]}")
        from hdc1080 import HDC1080
        hdc = HDC1080(i2c)
        hdc.config(humid_res=14, temp_res=14, mode=0, heater=0)
        if hdc.check():
            print("Sensor HDC1080 encontrado y listo ✅")
            print()
        else:
            print("⚠️ Sensor no responde correctamente.")
            hdc = None
    except Exception as e:
        print(f"⚠️ Error inesperado: {e}")
        hdc = None

    web_sock = None
    if wifi_ok:
        try:
            web_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            web_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            web_sock.bind(('0.0.0.0', 80))
            web_sock.listen(5)
            web_sock.settimeout(1)
            print("Servidor web escuchando en puerto 80")
        except Exception as e:
            print("Error iniciando servidor web:", e)
            web_sock = None
            
    print("\n~~~ 🌱 Raspberrarium iniciado 🌱 ~~~\n")
    
    last_day   = None
    sun_times  = None
    cached_moon = None
    
    current_temp = 0.0
    current_hum = 0.0
    last_sensor_read = 0
    SENSOR_INTERVAL = 5000

    status_interval = 15 * 60 * 1000
    last_status = 0

    while True:
        lt = now_local(UTC_OFFSET_HOURS)
        today = (lt[0], lt[1], lt[2])
        now_secs = time_to_seconds(lt[3], lt[4], lt[5])

        # Lectura del sensor
        if hdc is not None and time.ticks_diff(time.ticks_ms(), last_sensor_read) >= SENSOR_INTERVAL:
            try:
                current_temp = hdc.temperature()
                current_hum = hdc.humidity()
                print(f"🌡️ {current_temp:.1f}°C | 💧 {current_hum:.1f}%")
            except OSError as e:
                print(f"Error sensor: {e}")
            except Exception as e:
                print(f"Error leyendo sensor: {e}")
            
            last_sensor_read = time.ticks_ms()

        # Lógica diaria
        if last_day != today:
            sun_times = get_sun_times(today, LATITUDE, LONGITUDE)
            cached_moon = get_moon_led_state(today)
            last_day = today
            left, middle, right, moon_br, moon_val, moon_name = cached_moon
            print("Nuevo día: %02d/%02d/%04d" % (today[2], today[1], today[0]))
            print(f"Luna: {moon_name}, Fase: {moon_val:.2f}")

        if sun_times:
            moon_start = sun_times['dawn'] - MOON_WINDOW_SECONDS
            moon_end   = sun_times['dawn']

            if moon_start <= now_secs < moon_end:
                if np:
                    final = apply_brightness(moon_br, BRIGHTNESS_LEVEL)
                    set_moon(np, left, middle, right, final, MOON_COLOR)
            else:
                if np:
                    rgb, base_br = state_at_time(now_secs, sun_times)
                    final = apply_brightness(base_br, BRIGHTNESS_LEVEL)
                    set_all(np, rgb, final, LED_COUNT)
            
            # Status cada 15 min
            if time.ticks_diff(time.ticks_ms(), last_status) >= status_interval:
                last_status = time.ticks_ms()
                print_status(today, lt, sun_times, moon_name, moon_val, current_temp, current_hum)
        if web_sock is not None:
            try:
                cl, addr = web_sock.accept()
                print("Cliente web conectado desde", addr)

                request = cl.recv(1024)
                print("Petición web recibida")

                html = create_web_page(current_temp, current_hum, moon_name, moon_val, lt)

                cl.send('HTTP/1.0 200 OK\r\nContent-type: text/html; charset=utf-8\r\nConnection: close\r\n\r\n')
                cl.send(html)
                cl.close()

                print("Página enviada")
            except OSError as e:
                if e.args and e.args[0] == 110:
                    pass
                else:
                    print("Error web:", e)

        time.sleep(REFRESH_SECONDS)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    main()

