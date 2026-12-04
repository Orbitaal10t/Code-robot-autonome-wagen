# motoren.py
# Aansturing van de twee TT-motoren via de Kitronik motor driver.

from microbit import *

# pin defines
rechts_vooruit = pin12
rechts_achteruit = pin8
links_vooruit = pin16
links_achteruit = pin0

# in te vullen waardes:
FREQUENTIE = 500        # PWM-frequentie in Hz
REM_TIJD = 30           # in ms, zo lang alle pinnen hoog bij remmen

# van frequentie naar periode in microseconden
periode = 1000000 // FREQUENTIE

for pin in [rechts_vooruit, rechts_achteruit, links_vooruit, links_achteruit]:
    pin.set_analog_period_microseconds(periode)


def procent_naar_pwm(procent):
    # -100 t/m 100 % naar een PWM-waarde van 0 t/m 1023
    if procent > 100:
        procent = 100
    elif procent < -100:
        procent = -100
    return int(abs(procent) * 1023 / 100)


def rijden(links, rechts):
    # links en rechts in %: positief = vooruit, negatief = achteruit
    links_pwm = procent_naar_pwm(links)
    rechts_pwm = procent_naar_pwm(rechts)

    if links >= 0:
        links_vooruit.write_analog(links_pwm)
        links_achteruit.write_analog(0)
    else:
        links_vooruit.write_analog(0)
        links_achteruit.write_analog(links_pwm)

    if rechts >= 0:
        rechts_vooruit.write_analog(rechts_pwm)
        rechts_achteruit.write_analog(0)
    else:
        rechts_vooruit.write_analog(0)
        rechts_achteruit.write_analog(rechts_pwm)


def stoppen():
    # motoren uit, de wagen rolt nog even uit
    rijden(0, 0)


def remmen():
    # alle pinnen hoog: motoren kortgesloten en meteen stil, daarna uit
    rechts_vooruit.write_analog(1023)
    rechts_achteruit.write_analog(1023)
    links_vooruit.write_analog(1023)
    links_achteruit.write_analog(1023)
    sleep(REM_TIJD)
    stoppen()


def rechts_draaien(procent):
    # op de plek naar rechts: links vooruit, rechts achteruit
    rijden(procent, -procent)


def links_draaien(procent):
    # op de plek naar links: rechts vooruit, links achteruit
    rijden(-procent, procent)
