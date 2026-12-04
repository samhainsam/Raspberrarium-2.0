# Raspberrarium 2.0

A MicroPython terrarium lighting and environmental monitoring system for a Raspberry Pi Pico W. It controls a WS2812B LED strip according to the solar cycle and moon phase, while displaying real temperature and humidity readings from an HDC1080 sensor.

Based on [mommotti/raspberrarium](https://github.com/mommotti/raspberrarium).

This project evolves the original idea for MicroPython on a Raspberry Pi Pico W, adding an HDC1080 temperature and humidity sensor, a local web interface and real sensor readings.

<img width="250" height="300" alt="IMG_8699" src="https://github.com/user-attachments/assets/09a30a17-455f-4adc-8384-1105e04d8502" />

## Objective

Create a terrarium lighting system that follows the natural day-night cycle,
displays the current moon phase and provides temperature and humidity
readings through a local web interface.

## Features

- WS2812B LED control with three LEDs.
- Daily lighting cycle based on sunrise, noon and sunset.
- Moon phase display using different LED brightness levels.
- Temperature and humidity readings with an HDC1080 sensor.
- Local web interface showing current sensor and moon data.
- Wi-Fi connection and NTP time synchronisation.
- Automatic calculation of sun times for a configured location.

## Hardware

- Raspberry Pi Pico W
- WS2812B LED strip, 3 LEDs
- HDC1080 temperature and humidity sensor
- Power supply
- Cables

## Software

- MicroPython
- network and ntptime modules
- neopixel module
- machine.I2C
- HDC1080 MicroPython driver
- Socket-based local web server

## How it works

1. The Pico W connects to Wi-Fi.
2. It synchronises the time using NTP.
3. It calculates sunrise, noon and sunset for the configured location.
4. It calculates the current moon phase.
   
<img width="400" height="700" alt="IMG_9271" src="https://github.com/user-attachments/assets/0acc3050-1ba5-479c-8ea9-8e35a3c0f716" />

5. It sets the LED colour and brightness according to the time of day.
6. It reads temperature and humidity from the HDC1080 sensor every five
   seconds.
7. It serves a local web page with the current readings.
   
<img width="250" height="300" alt="IMG_8649" src="https://github.com/user-attachments/assets/596dbfa5-561a-4c9f-9e7d-f3490f46ee10" />

<img width="250" height="300" alt="IMG_8655" src="https://github.com/user-attachments/assets/eca8ca61-46f2-4dc8-a02f-ae55a0a7a162" />


## Repository structure

```text
raspberrarium/
├── main.py
├── hdc1080.py
├── time_steps.py
├── config.py
├── README.md

```

## Installation

1. Install MicroPython on the Raspberry Pi Pico W.
2. Copy the project files to the Pico W.
3. Create `config.py` with your Wi-Fi credentials.
4. Edit `time_steps.py` with your latitude, longitude and UTC offset.
5. Run `main.py`.

## Security

The web server is intended for use on a private network. It is not intended
to be exposed directly to the Internet.

The public repository does not include Wi-Fi credentials, private network
addresses or configuration details.

## Future improvements

- Store sensor readings in a log.
- Add graphs for temperature and humidity.
- Add alerts when values leave a safe range.
- Add a web interface to change lighting settings.

## Learning

- MicroPython programming.
- Raspberry Pi Pico W and GPIO.
- I2C sensor communication.
- WS2812B LED control.
- Wi-Fi and NTP time synchronisation.
- Socket-based web server.
- Solar and lunar calculations.
- Technical documentation.

## Authorship

Project developed by samhainsam, with support from [my husband](https://github.com/idrode) for soldering.

## Project story

You can read more about the process and see additional photos here:

[Rasperarrium 2.0 or Raspberrarium: the comeback — Ko-fi](https://ko-fi.com/post/woooo-woooo-Im-excited-M8P528U65T](https://ko-fi.com/post/RASPBERRARIUM-2-0-Raspberrarium-the-comeback-or-I6L724IY7C))

## Credits

- Original project: [mommotti/raspberrarium](https://github.com/mommotti/raspberrarium)
- HDC1080 MicroPython driver: [mcauser/micropython-hdc1080](https://github.com/mcauser/micropython-hdc1080)
