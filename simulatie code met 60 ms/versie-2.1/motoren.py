from microbit import *

RECHTS_VOORUIT = pin12
RECHTS_ACHTERUIT = pin8
LINKS_VOORUIT = pin16
LINKS_ACHTERUIT = pin0

PWM_FREQUENTIE_HZ = 500
PWM_PERIODE_US = 1000000 // PWM_FREQUENTIE_HZ

# --- Snelheid- en reminstellingen ---
PWM_LINKS = 450
PWM_RECHTS = PWM_LINKS + 100
STUURCORRECTIE = 120
PWM_LANGZAAM = 300            # Langzaam vooruit
PWM_DRAAI_VOORUIT = 400
PWM_DRAAI_ACHTERUIT  =325       # Draaisnelheid (2 wielen tegengesteld)
PWM_UITLIJNACHTERUIT = 0
PWM_UITLIJNVOORUIT = 400         # Uitlijnsnelheid (1 wiel vooruit)
REM_KRACHT = 1000  # Sterkte van de actieve rempuls (max 1023)
REM_TIJD = 50      # Duur van de rempuls in ms

motor_pinnen = [RECHTS_VOORUIT, RECHTS_ACHTERUIT, LINKS_VOORUIT, LINKS_ACHTERUIT]
for pin in motor_pinnen:
    pin.set_analog_period_microseconds(PWM_PERIODE_US)

# Bewaar de laatste motoropdracht voor het dashboard.
pwm_links = 0
pwm_rechts = 0


def motoren(rechtsV, linksV, rechtsA, linksA):
    global pwm_links, pwm_rechts

    # Positief is vooruit, negatief achteruit, nul is stil of remmen.
    pwm_links = linksV - linksA
    pwm_rechts = rechtsV - rechtsA
    RECHTS_VOORUIT.write_analog(rechtsV)
    LINKS_VOORUIT.write_analog(linksV)
    LINKS_ACHTERUIT.write_analog(linksA)
    RECHTS_ACHTERUIT.write_analog(rechtsA)

def vooruit():
    motoren(PWM_RECHTS, PWM_LINKS, 0, 0)

def rechts_bijsturen():
    pwm_rechts = max(0, PWM_RECHTS - STUURCORRECTIE)
    motoren(pwm_rechts, PWM_LINKS, 0, 0)

def links_bijsturen():
    pwm_links = max(0, PWM_LINKS - STUURCORRECTIE)
    motoren(PWM_RECHTS, pwm_links, 0, 0)

def stoppen():
    motoren(0, 0, 0, 0)

def remmen():
    motoren(REM_KRACHT, REM_KRACHT, REM_KRACHT, REM_KRACHT)
    sleep(REM_TIJD)
    stoppen()

def rechts_draaien():
    motoren(0, PWM_DRAAI_VOORUIT, PWM_DRAAI_ACHTERUIT, 0)

def links_draaien():
    motoren(PWM_DRAAI_VOORUIT, 0, 0, PWM_DRAAI_ACHTERUIT)

def vooruit_langzaam():
    motoren(PWM_LANGZAAM, PWM_LANGZAAM, 0, 0)

# --- Uitlijn-functies (1 wiel draait, ander wiel staat stil) ---
def uitlijnen_rechts():
    motoren(0, PWM_UITLIJNVOORUIT, PWM_UITLIJNACHTERUIT, 0)

def uitlijnen_links():
    motoren(PWM_UITLIJNVOORUIT, 0, 0, PWM_UITLIJNACHTERUIT)
