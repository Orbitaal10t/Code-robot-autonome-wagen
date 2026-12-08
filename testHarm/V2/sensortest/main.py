# main.py  (sensortest V2)
# Stuurt de sensorwaardes via USB naar htools.nl/testrobot. De motoren blijven uit.
# Gebruikt lijnsensoren.py en tof.py uit de map V2 (zitten ook in sensortest_V2.hex).
#
# regels naar de site:
#    D,tijd,L,M,R,tof_links,tof_voor,tof_rechts    ruwe ADS1115-waardes en afstanden in mm
#    S,adressen                                     I2C-scan van de bus, bijv. S,0x48,0x70
#    K,kanaal,adressen                              I2C-scan achter de multiplexer
#    I,kanaal,ok of fout                            opstarten van een VL53L0X
# opdrachten van de site: SCAN en TOF (opnieuw opstarten)

from microbit import *
import lijnsensoren
import tof

# in te vullen waardes:
INTERVAL = 50           # in ms tussen twee regels naar de site
TOF_MEETTIJD = 200      # in ms per ToF-meting, 200 = zo nauwkeurig mogelijk

uart.init(baudrate=115200)


def scan():
    adressen = i2c.scan()
    regel = 'S'
    for adres in adressen:
        regel = regel + ',' + hex(adres)
    print(regel)

    if tof.MUX_ADRES in adressen:
        for kanaal in [tof.LINKS, tof.VOOR, tof.RECHTS]:
            tof.kies_kanaal(kanaal)
            regel = 'K,' + str(kanaal)
            for adres in i2c.scan():
                if adres != tof.MUX_ADRES:
                    regel = regel + ',' + hex(adres)
            print(regel)


def tof_opstarten():
    if tof.MUX_ADRES not in i2c.scan():
        print('I,-1,fout')
        return
    fout = tof.opstarten_alle(TOF_MEETTIJD)
    for kanaal in [tof.LINKS, tof.VOOR, tof.RECHTS]:
        if kanaal in fout:
            print('I,' + str(kanaal) + ',fout')
        else:
            print('I,' + str(kanaal) + ',ok')
    if len(fout) > 0:
        display.show('T')
    else:
        display.show(Image.YES)


def lees_lijn():
    try:
        return lijnsensoren.lees_ruw()
    except OSError:
        return [-1, -1, -1]


def lees_opdracht():
    if not uart.any():
        return
    regel = uart.readline()
    if regel is None:
        return
    opdracht = str(regel, 'utf-8').strip()
    if opdracht == 'SCAN':
        scan()
    elif opdracht == 'TOF':
        tof_opstarten()


display.show(Image.ARROW_N)
scan()
tof_opstarten()

while True:
    start = running_time()
    lees_opdracht()

    ruw = lees_lijn()
    links = tof.afstand(tof.LINKS)
    voor = tof.afstand(tof.VOOR)
    rechts = tof.afstand(tof.RECHTS)

    print('D,' + str(start) + ',' + str(ruw[0]) + ',' + str(ruw[1]) + ',' + str(ruw[2]) + ','
          + str(links) + ',' + str(voor) + ',' + str(rechts))

    wachten = INTERVAL - (running_time() - start)
    if wachten > 0:
        sleep(wachten)
