from microbit import *

rv = pin12
ra = pin8
lv = pin16
la = pin0

freqeuntie = 500
periode = 1000000 // freqeuntie

# --- Snelheid- en reminstellingen ---
v = 800            # Normale snelheid vooruit
B = 700            # Snelheid binnenwiel bij bijsturen
l = 400            # Langzaam vooruit
D1 = 400  
D2  =300        # Draaisnelheid (2 wielen tegengesteld)
U1 = 300  
U2 = 400         # Uitlijnsnelheid (1 wiel vooruit)
REM_KRACHT = 1000  # Sterkte van de actieve rempuls (max 1023)
REM_TIJD = 10      # Duur van de rempuls in ms

motor_pinnen = [rv, ra, lv, la]
for pin in motor_pinnen:
    pin.set_analog_period_microseconds(periode)
    
def motoren(rechtsV, linksV, rechtsA, linksA):
    rv.write_analog(rechtsV)
    lv.write_analog(linksV)
    la.write_analog(linksA)
    ra.write_analog(rechtsA)
    
def vooruit():
    motoren(v, v, 0, 0)

def rechts_bijsturen():
    motoren(B, v, 0, 0)
    
def links_bijsturen():
    motoren(v, B, 0, 0)
    
def stoppen():
    motoren(0, 0, 0, 0)

def remmen():
    motoren(REM_KRACHT, REM_KRACHT, REM_KRACHT, REM_KRACHT)
    sleep(REM_TIJD)
    stoppen()

def rechts_draaien():
    motoren(0, D1, D2, 0)

def links_draaien():
    motoren(D1, 0, 0, D2)

def vooruit_langzaam():
    motoren(l, l, 0, 0)

# --- Uitlijn-functies (1 wiel draait, ander wiel staat stil) ---
def uitlijnen_rechts():
    motoren(0, U2, U1, 0)

def uitlijnen_links():
    motoren(U2, 0, 0, U1)
