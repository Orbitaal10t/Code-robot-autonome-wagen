from microbit import *
import machine
import utime

MEETINTERVAL_MS = 60
TIMEOUT_ZIJ_US = 30000
TIMEOUT_VOOR_US = 1800
MAX_AFSTAND_VOOR_CM = 25
AFSTAND_DICHTBIJ_CM = 15
AFSTAND_BUITEN_BEREIK = 999
LIJN_LINKS_PIN = pin2
LIJN_RECHTS_PIN = pin9

TRIG_VOOR = pin1
ECHO_VOOR = pin13
TRIG_LINKS = pin3
ECHO_LINKS = pin14
TRIG_RECHTS = pin4
ECHO_RECHTS = pin15

_laatste_meetstart = None
_laatste_afstand_vooruit = 0
_gemiste_echo_voor = False
laatste_afstand_links = None
laatste_afstand_rechts = None


def meet_lijnsensoren():
    links = LIJN_LINKS_PIN.read_digital()
    rechts = LIJN_RECHTS_PIN.read_digital()
    return links, rechts


def _resterende_wachttijd():
    if _laatste_meetstart is None:
        return 0
    verstreken = utime.ticks_diff(utime.ticks_ms(), _laatste_meetstart)
    return max(0, MEETINTERVAL_MS - verstreken)


def _meet_ultrasoon(trig, echo, timeout_us):
    global _laatste_meetstart

    trig.write_digital(0)
    utime.sleep_us(2)
    _laatste_meetstart = utime.ticks_ms()
    trig.write_digital(1)
    utime.sleep_us(10)
    trig.write_digital(0)

    duur = machine.time_pulse_us(echo, 1, timeout_us)
    return (duur * 0.0343) / 2 if duur > 0 else 0


def afstand_vooruit():
    global _laatste_afstand_vooruit, _gemiste_echo_voor

    # Gebruik de oude meting zolang het volgende meetmoment nog niet is bereikt.
    if _resterende_wachttijd() > 0:
        return _laatste_afstand_vooruit

    afstand = _meet_ultrasoon(TRIG_VOOR, ECHO_VOOR, TIMEOUT_VOOR_US)
    if afstand > 0:
        _gemiste_echo_voor = False
        if afstand <= MAX_AFSTAND_VOOR_CM:
            _laatste_afstand_vooruit = afstand
        else:
            _laatste_afstand_vooruit = AFSTAND_BUITEN_BEREIK
    else:
        # Geef een nabije afstand één extra meting de tijd.
        dichtbij = 0 < _laatste_afstand_vooruit <= AFSTAND_DICHTBIJ_CM
        if _gemiste_echo_voor or not dichtbij:
            _laatste_afstand_vooruit = AFSTAND_BUITEN_BEREIK
        _gemiste_echo_voor = True

    return _laatste_afstand_vooruit


def verse_afstand_vooruit():
    # Tijdens het meetinterval is er nog geen nieuwe voormeting.
    if _resterende_wachttijd() > 0:
        return None
    return afstand_vooruit()


def _meet_zijkant(trig, echo):
    resterend = _resterende_wachttijd()
    if resterend > 0:
        sleep(resterend)
    return _meet_ultrasoon(trig, echo, TIMEOUT_ZIJ_US)


def afstand_links():
    global laatste_afstand_links
    laatste_afstand_links = _meet_zijkant(TRIG_LINKS, ECHO_LINKS)
    return laatste_afstand_links


def afstand_rechts():
    global laatste_afstand_rechts
    laatste_afstand_rechts = _meet_zijkant(TRIG_RECHTS, ECHO_RECHTS)
    return laatste_afstand_rechts