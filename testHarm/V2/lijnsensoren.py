# lijnsensoren.py
# Drie TCRT5000 lijnsensoren (A0-uitgang), uitgelezen met de ADS1115 via I2C.

from microbit import *

ADS_ADRES = 0x48

# kanaal op de ADS1115
LINKS = 0
MIDDEN = 1
RECHTS = 2

# in te vullen waardes:
AFSTAND = 14            # mm tussen de sensoren (hart op hart)
ZWART_IS_HOOG = True    # zwart geeft een hogere waarde dan wit, anders op False zetten

# wordt ingevuld door kalibreren() in main.py
wit = [0, 0, 0]
zwart = [0, 0, 0]


def lees_kanaal(kanaal):
    # één meting: kanaal t.o.v. GND, bereik 4,096 V, 860 metingen per seconde
    config = 0x8000 | ((4 + kanaal) << 12) | (1 << 9) | (1 << 8) | (7 << 5) | 3
    i2c.write(ADS_ADRES, bytes([0x01, config >> 8, config & 0xFF]))
    sleep(2)
    i2c.write(ADS_ADRES, bytes([0x00]))
    data = i2c.read(ADS_ADRES, 2)
    waarde = (data[0] << 8) | data[1]
    if waarde > 32767:
        waarde = waarde - 65536
    return waarde


def lees_ruw():
    return [lees_kanaal(LINKS), lees_kanaal(MIDDEN), lees_kanaal(RECHTS)]


def kalibratie_opslaan(laagste, hoogste):
    for i in range(3):
        if ZWART_IS_HOOG:
            wit[i] = laagste[i]
            zwart[i] = hoogste[i]
        else:
            wit[i] = hoogste[i]
            zwart[i] = laagste[i]


def lees_zwart():
    # per sensor 0.0 = helemaal wit, 1.0 = helemaal zwart
    ruw = lees_ruw()
    waardes = []
    for i in range(3):
        verschil = zwart[i] - wit[i]
        if verschil == 0:
            verschil = 1
        waarde = (ruw[i] - wit[i]) / verschil
        if waarde < 0:
            waarde = 0.0
        elif waarde > 1:
            waarde = 1.0
        waardes.append(waarde)
    return waardes


def positie(links, midden, rechts):
    # waar de lijn ligt in mm vanaf het midden, negatief = links
    totaal = links + midden + rechts
    return (links * -AFSTAND + rechts * AFSTAND) / totaal
