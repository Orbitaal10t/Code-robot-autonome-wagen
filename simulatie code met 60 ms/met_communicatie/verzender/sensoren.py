from microbit import *
import machine
import utime

MEETINTERVAL_MS = 60
TIMEOUT_US = 30000
MAX_POGINGEN = 2
_laatste_meetstart = None

LIJN_LINKS_PIN = pin1
LIJN_RECHTS_PIN = pin2

TRIG_VOOR = pin13
ECHO_VOOR = pin14
TRIG_LINKS = pin15
ECHO_LINKS = pin9
TRIG_RECHTS = pin10
ECHO_RECHTS = pin11


def meet_lijnsensoren():
    links = LIJN_LINKS_PIN.read_digital()
    rechts = LIJN_RECHTS_PIN.read_digital()
    return links, rechts


def _meet_ultrasoon(trig, echo):
    global _laatste_meetstart

    for _ in range(MAX_POGINGEN):
        if _laatste_meetstart is not None:
            verstreken = utime.ticks_diff(utime.ticks_ms(), _laatste_meetstart)
            resterend = MEETINTERVAL_MS - verstreken
            if resterend > 0:
                sleep(resterend)

        trig.write_digital(0)
        utime.sleep_us(2)

        _laatste_meetstart = utime.ticks_ms()
        trig.write_digital(1)
        utime.sleep_us(10)
        trig.write_digital(0)

        duur = machine.time_pulse_us(echo, 1, TIMEOUT_US)
        if duur > 0:
            return (duur * 0.0343) / 2

    return 0


def afstand_vooruit():
    return _meet_ultrasoon(TRIG_VOOR, ECHO_VOOR)


def afstand_links():
    return _meet_ultrasoon(TRIG_LINKS, ECHO_LINKS)


def afstand_rechts():
    return _meet_ultrasoon(TRIG_RECHTS, ECHO_RECHTS)
