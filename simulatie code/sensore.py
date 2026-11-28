from microbit import *
import machine
import utime

# --- Instellingen ---
AANTAL_METINGEN = 3   # Hoeveel metingen per check voor de mediaan
ECHO_PAUZE_MS = 10    # Pauze (in ms) zodat oude geluidsgolven uitsterven
TIMEOUT_US = 30000    # Maximale wachttijd op echo (30.000 us = ~5 meter)

# --- Pinnen (CONTROLEER OF DEZE KLOPPEN MET JOUW ROBOT!) ---
LIJN_LINKS_PIN = pin1
LIJN_RECHTS_PIN = pin2

TRIG_VOOR = pin13
ECHO_VOOR = pin14
TRIG_LINKS = pin15
ECHO_LINKS = pin9
TRIG_RECHTS = pin10
ECHO_RECHTS = pin11

# --- Lijnsensoren ---
def meet_lijnsensoren():
    links = LIJN_LINKS_PIN.read_digital()
    rechts = LIJN_RECHTS_PIN.read_digital()
    return links, rechts

# --- Ruwe ultrasone meting (1 enkele meting) ---
def _meet_ultrasoon(trig, echo):
    trig.write_digital(0)
    utime.sleep_us(2)
    trig.write_digital(1)
    utime.sleep_us(10)
    trig.write_digital(0)
    
    duur = machine.time_pulse_us(echo, 1, TIMEOUT_US)
    if duur < 0:
        return 0
    return (duur * 0.0343) / 2

# --- De 3 ruwe sensor-functies (met jouw pinnen) ---
def _ruwe_afstand_vooruit():
    return _meet_ultrasoon(TRIG_VOOR, ECHO_VOOR)

def _ruwe_afstand_links():
    return _meet_ultrasoon(TRIG_LINKS, ECHO_LINKS)

def _ruwe_afstand_rechts():
    return _meet_ultrasoon(TRIG_RECHTS, ECHO_RECHTS)

# --- Filter: doet 3 metingen van de gekozen functie en pakt de middelste ---
def _betrouwbare_afstand(meet_functie):
    metingen = []
    for _ in range(AANTAL_METINGEN):
        afstand = meet_functie()
        if afstand > 0:
            metingen.append(afstand)
        sleep(ECHO_PAUZE_MS)
        
    if len(metingen) == 0:
        return 0
        
    metingen.sort()
    return metingen[len(metingen) // 2]

# --- De functies die main.py aanroept ---
def afstand_vooruit():
    return _betrouwbare_afstand(_ruwe_afstand_vooruit)

def afstand_links():
    return _betrouwbare_afstand(_ruwe_afstand_links)

def afstand_rechts():
    return _betrouwbare_afstand(_ruwe_afstand_rechts)
