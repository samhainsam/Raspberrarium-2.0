"""
Raspberrarium — time_steps.py adaptado para MicroPython / Raspberry Pi Pico W
Version 3 LEDs (izquierda / centro / derecha)

Sin dependencias externas — todo es matematica pura.
CONFIGURA TU UBICACION ABAJO.
"""

import math

# ---------------------------------------------------------------------------
# CONFIGURACION DE UBICACION — edita esto
# ---------------------------------------------------------------------------

LATITUDE         = 48.85   # latitud de tu ciudad
LONGITUDE        = 2.35   # longitud de tu ciudad
UTC_OFFSET_HOURS = 2       # Francia/Espana verano=+2, invierno=+1

# ---------------------------------------------------------------------------
# CONFIGURACION DE HARDWARE
# ---------------------------------------------------------------------------

LED_PIN   = 28   # GPIO donde conectas el cable DATA del WS2812
LED_COUNT = 3    # 3 LEDs: izquierda, centro, derecha

# ---------------------------------------------------------------------------
# CONFIGURACION DE BRILLO (1=minimo, 2=medio, 3=maximo)
# ---------------------------------------------------------------------------

BRIGHTNESS_LEVEL = 3

# ---------------------------------------------------------------------------
# TIMING
# ---------------------------------------------------------------------------

MOON_WINDOW_SECONDS = 3 * 3600
REFRESH_SECONDS     = 10
FIRST_LIGHT_SECS    = 45 * 60
TWILIGHT_SECS       = 60 * 60

# ---------------------------------------------------------------------------
# COLORES del ciclo diario (RGB, 0-255)
# ---------------------------------------------------------------------------

DEEP_NIGHT  = (0,   0,   2)
FIRST_LIGHT = (5,   5,  25)
PRE_DAWN    = (40,  10,   4)
SUNRISE     = (255, 90,  30)
MORNING     = (255, 130, 55)
DAY         = (255, 170, 90)
SUNSET      = (255, 70,  20)
TWILIGHT    = (12,   8,  30)

B_DEEP_NIGHT  = 0.04
B_FIRST_LIGHT = 0.06
B_PRE_DAWN    = 0.12
B_SUNRISE     = 0.35
B_MORNING     = 0.60
B_DAY         = 1.00
B_SUNSET      = 0.30
B_TWILIGHT    = 0.07

# ---------------------------------------------------------------------------
# LUNA — 3 LEDs: izquierda / centro / derecha
# (fase_inicio, fase_fin, izq, centro, der, brillo_base, nombre)
# ---------------------------------------------------------------------------

MOON_COLOR = (30, 30, 45)

_MOON_PHASES = (
    (0.0,  1.0,  0.00, 0.00, 0.00, 0.00, "Luna nueva 🌚"),
    (1.0,  7.0,  0.03, 0.20, 0.65, 0.08, "Cuarto creciente🌒"),
    (7.0,  10.5, 0.15, 0.55, 0.85, 0.10, "Primer cuarto🌛"),
    (10.5, 14.0, 0.50, 0.80, 1.00, 0.13, "Gibosa creciente"),
    (14.0, 15.5, 1.00, 1.00, 1.00, 0.16, "Luna llena🌝"),
    (15.5, 21.0, 1.00, 0.80, 0.50, 0.13, "Gibosa menguante"),
    (21.0, 24.0, 0.85, 0.55, 0.15, 0.10, "Ultimo cuarto🌜"),
    (24.0, 28.0, 0.65, 0.20, 0.03, 0.08, "Cuarto menguante🌘"),
)

_BRIGHTNESS_LEVELS = {1: 0.70, 2: 0.85, 3: 1.00}

# ---------------------------------------------------------------------------
# Funciones utilitarias
# ---------------------------------------------------------------------------

def clamp01(v):
    if v <= 0.0: return 0.0
    if v >= 1.0: return 1.0
    return v

def lerp(a, b, t):
    return a + (b - a) * t

def blend_color(c1, c2, t):
    return (
        int(lerp(c1[0], c2[0], t)),
        int(lerp(c1[1], c2[1], t)),
        int(lerp(c1[2], c2[2], t)),
    )

def scale_color(color, factor):
    factor = clamp01(factor)
    return (
        int(color[0] * factor),
        int(color[1] * factor),
        int(color[2] * factor),
    )

def apply_brightness(base_brightness, level):
    multiplier = _BRIGHTNESS_LEVELS.get(level, 1.0)
    return clamp01(base_brightness * multiplier)

# ---------------------------------------------------------------------------
# CALCULO SOLAR — sin libreria externa
# Devuelve segundos desde medianoche en hora local
# ---------------------------------------------------------------------------

def _day_of_year(year, month, day):
    days_in_month = [0,31,28,31,30,31,30,31,31,30,31,30,31]
    if (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0):
        days_in_month[2] = 29
    doy = day
    for m in range(1, month):
        doy += days_in_month[m]
    return doy

def get_sun_times(date_tuple, lat, lon):
    """
    Calcula amanecer, mediodia y atardecer para una fecha y ubicacion.
    date_tuple = (year, month, day)
    Devuelve dict con 'dawn','sunrise','noon','sunset','dusk'
    en segundos desde medianoche (hora local).
    """
    year, month, day = date_tuple
    N = _day_of_year(year, month, day)

    lng_mean    = 280.460 + 0.9856474 * N
    anomaly     = 357.528 + 0.9856003 * N
    anomaly_r   = math.radians(anomaly % 360)
    ecliptic    = lng_mean + 1.9148 * math.sin(anomaly_r) + 0.0200 * math.sin(2 * anomaly_r)
    ecliptic_r  = math.radians(ecliptic % 360)
    obliquity   = 23.439 - 0.0000004 * N
    obliquity_r = math.radians(obliquity)
    dec = math.asin(math.sin(obliquity_r) * math.sin(ecliptic_r))

    f = math.radians((279.575 + 0.9856474 * N) % 360)
    eq_time = (-104.7 * math.sin(f) + 596.2 * math.cos(f) +
                4.0 * math.sin(2 * f) - 12.7 * math.cos(2 * f) -
               429.3 * math.cos(anomaly_r) - 2.0 * math.sin(2 * anomaly_r) +
               19.3 * math.cos(2 * anomaly_r)) / 3600.0

    lat_r  = math.radians(lat)
    cos_ha = (math.cos(math.radians(90.833)) - math.sin(lat_r) * math.sin(dec)) \
             / (math.cos(lat_r) * math.cos(dec))
    cos_ha = max(-1.0, min(1.0, cos_ha))
    ha     = math.degrees(math.acos(cos_ha))

    noon_utc    = 12.0 - (lon / 15.0) - eq_time
    sunrise_utc = noon_utc - ha / 15.0
    sunset_utc  = noon_utc + ha / 15.0

    def to_local_secs(utc_h):
        return int(((utc_h + UTC_OFFSET_HOURS) % 24) * 3600)

    return {
        'dawn'   : to_local_secs(sunrise_utc) - 30 * 60,
        'sunrise': to_local_secs(sunrise_utc),
        'noon'   : to_local_secs(noon_utc),
        'sunset' : to_local_secs(sunset_utc),
        'dusk'   : to_local_secs(sunset_utc) + 30 * 60,
    }

# ---------------------------------------------------------------------------
# CALCULO DE FASE LUNAR — sin libreria externa
# ---------------------------------------------------------------------------

def _moon_phase(year, month, day):
    """Devuelve la fase lunar 0.0-29.5 (0=luna nueva, ~14.75=luna llena)."""
    if month < 3:
        year -= 1
        month += 12
    a  = year // 100
    b  = a // 4
    c  = 2 - a + b
    e  = int(365.25 * (year + 4716))
    f  = int(30.6001 * (month + 1))
    jd = c + day + e + f - 1524.5
    return (jd - 2451549.5) % 29.53058867

def get_moon_led_state(date_tuple):
    """
    Devuelve (izq, centro, der, brillo, valor_fase, nombre)
    para la fecha dada como (year, month, day).
    """
    year, month, day = date_tuple
    p = _moon_phase(year, month, day)
    for low, high, left, middle, right, brightness, name in _MOON_PHASES:
        if low <= p < high:
            return left, middle, right, brightness, p, name
    return 0.0, 0.0, 0.0, 0.0, p, "Luna nueva"

# ---------------------------------------------------------------------------
# LOGICA DEL CICLO DIARIO — trabaja con segundos desde medianoche
# ---------------------------------------------------------------------------

def _blend_segment(now_s, start_s, end_s, color_a, bright_a, color_b, bright_b):
    t = clamp01((now_s - start_s) / (end_s - start_s))
    return blend_color(color_a, color_b, t), lerp(bright_a, bright_b, t)

def state_at_time(now_secs, sun_times):
    """Devuelve (rgb, brightness) para el momento actual en segundos."""
    dawn    = sun_times['dawn']
    sunrise = sun_times['sunrise']
    noon    = sun_times['noon']
    sunset  = sun_times['sunset']
    dusk    = sun_times['dusk']

    first_light_start = dawn - FIRST_LIGHT_SECS
    dawn_mid      = dawn + (sunrise - dawn) // 2
    morning_mid   = sunrise + (noon - sunrise) // 2
    afternoon_mid = noon + (sunset - noon) // 2
    twilight_end  = dusk + TWILIGHT_SECS

    if now_secs < first_light_start:
        return DEEP_NIGHT, B_DEEP_NIGHT
    if now_secs < dawn:
        return _blend_segment(now_secs, first_light_start, dawn,
                              DEEP_NIGHT, B_DEEP_NIGHT, FIRST_LIGHT, B_FIRST_LIGHT)
    if now_secs < dawn_mid:
        return _blend_segment(now_secs, dawn, dawn_mid,
                              FIRST_LIGHT, B_FIRST_LIGHT, PRE_DAWN, B_PRE_DAWN)
    if now_secs < sunrise:
        return _blend_segment(now_secs, dawn_mid, sunrise,
                              PRE_DAWN, B_PRE_DAWN, SUNRISE, B_SUNRISE)
    if now_secs < morning_mid:
        return _blend_segment(now_secs, sunrise, morning_mid,
                              SUNRISE, B_SUNRISE, MORNING, B_MORNING)
    if now_secs < noon:
        return _blend_segment(now_secs, morning_mid, noon,
                              MORNING, B_MORNING, DAY, B_DAY)
    if now_secs < afternoon_mid:
        return DAY, B_DAY
    if now_secs < sunset:
        return _blend_segment(now_secs, afternoon_mid, sunset,
                              DAY, B_DAY, SUNSET, B_SUNSET)
    if now_secs < dusk:
        return _blend_segment(now_secs, sunset, dusk,
                              SUNSET, B_SUNSET, TWILIGHT, B_TWILIGHT)
    if now_secs < twilight_end:
        return _blend_segment(now_secs, dusk, twilight_end,
                              TWILIGHT, B_TWILIGHT, DEEP_NIGHT, B_DEEP_NIGHT)
    return DEEP_NIGHT, B_DEEP_NIGHT


