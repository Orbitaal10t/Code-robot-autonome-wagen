# tof.py
# Drie VL53L0X afstandssensoren achter de PCA9548A I2C-multiplexer.
# Alle VL53L0X hebben adres 0x29, daarom zet de multiplexer steeds één kanaal aan.
# Het opstarten volgt de VL53L0X-bibliotheek van Pololu (omgezet naar MicroPython).

from microbit import *

MUX_ADRES = 0x70
TOF_ADRES = 0x29

# kanaal op de multiplexer
LINKS = 0
VOOR = 1
RECHTS = 2

BUITEN_BEREIK = 999     # niets gezien binnen ca. 120 cm
GEEN_METING = -1        # sensor antwoordt niet

stop_variabele = [0, 0, 0]
laatste = [GEEN_METING, GEEN_METING, GEEN_METING]

# standaard instellingen van ST, paren van (register, waarde)
INSTELLINGEN = bytes([
    0xFF, 0x01, 0x00, 0x00, 0xFF, 0x00, 0x09, 0x00, 0x10, 0x00, 0x11, 0x00,
    0x24, 0x01, 0x25, 0xFF, 0x75, 0x00, 0xFF, 0x01, 0x4E, 0x2C, 0x48, 0x00,
    0x30, 0x20, 0xFF, 0x00, 0x30, 0x09, 0x54, 0x00, 0x31, 0x04, 0x32, 0x03,
    0x40, 0x83, 0x46, 0x25, 0x60, 0x00, 0x27, 0x00, 0x50, 0x06, 0x51, 0x00,
    0x52, 0x96, 0x56, 0x08, 0x57, 0x30, 0x61, 0x00, 0x62, 0x00, 0x64, 0x00,
    0x65, 0x00, 0x66, 0xA0, 0xFF, 0x01, 0x22, 0x32, 0x47, 0x14, 0x49, 0xFF,
    0x4A, 0x00, 0xFF, 0x00, 0x7A, 0x0A, 0x7B, 0x00, 0x78, 0x21, 0xFF, 0x01,
    0x23, 0x34, 0x42, 0x00, 0x44, 0xFF, 0x45, 0x26, 0x46, 0x05, 0x40, 0x40,
    0x0E, 0x06, 0x20, 0x1A, 0x43, 0x40, 0xFF, 0x00, 0x34, 0x03, 0x35, 0x44,
    0xFF, 0x01, 0x31, 0x04, 0x4B, 0x09, 0x4C, 0x05, 0x4D, 0x04, 0xFF, 0x00,
    0x44, 0x00, 0x45, 0x20, 0x47, 0x08, 0x48, 0x28, 0x67, 0x00, 0x70, 0x04,
    0x71, 0x01, 0x72, 0xFE, 0x76, 0x00, 0x77, 0x00, 0xFF, 0x01, 0x0D, 0x01,
    0xFF, 0x00, 0x80, 0x01, 0x01, 0xF8, 0xFF, 0x01, 0x8E, 0x01, 0x00, 0x01,
    0xFF, 0x00, 0x80, 0x00,
])


def kies_kanaal(kanaal):
    i2c.write(MUX_ADRES, bytes([1 << kanaal]))


def schrijf(register, waarde):
    i2c.write(TOF_ADRES, bytes([register, waarde]))


def lees(register):
    i2c.write(TOF_ADRES, bytes([register]), repeat=True)
    return i2c.read(TOF_ADRES, 1)[0]


def wacht_tot(register, masker, moet_nul_zijn):
    # wacht max 500 ms tot (register & masker) wel/niet nul is
    start = running_time()
    while running_time() - start < 500:
        waarde = lees(register) & masker
        if moet_nul_zijn and waarde == 0:
            return True
        elif not moet_nul_zijn and waarde != 0:
            return True
    return False


def referentie_meting(vhv_byte):
    schrijf(0x00, 0x01 | vhv_byte)
    gelukt = wacht_tot(0x13, 0x07, False)
    schrijf(0x0B, 0x01)
    schrijf(0x00, 0x00)
    return gelukt


def opstarten(kanaal):
    # zet één VL53L0X klaar en start continu meten, geeft False bij een fout
    kies_kanaal(kanaal)

    # I/O op 2,8 V en standaard I2C
    schrijf(0x89, lees(0x89) | 0x01)
    schrijf(0x88, 0x00)
    schrijf(0x80, 0x01)
    schrijf(0xFF, 0x01)
    schrijf(0x00, 0x00)
    stop_variabele[kanaal] = lees(0x91)
    schrijf(0x00, 0x01)
    schrijf(0xFF, 0x00)
    schrijf(0x80, 0x00)

    # signaal-limieten: twee checks uit, minimaal signaal 0,25 MCPS
    schrijf(0x60, lees(0x60) | 0x12)
    schrijf(0x44, 0x00)
    schrijf(0x45, 0x20)
    schrijf(0x01, 0xFF)

    # SPAD-info uit de sensor halen
    schrijf(0x80, 0x01)
    schrijf(0xFF, 0x01)
    schrijf(0x00, 0x00)
    schrijf(0xFF, 0x06)
    schrijf(0x83, lees(0x83) | 0x04)
    schrijf(0xFF, 0x07)
    schrijf(0x81, 0x01)
    schrijf(0x80, 0x01)
    schrijf(0x94, 0x6B)
    schrijf(0x83, 0x00)
    if not wacht_tot(0x83, 0xFF, False):
        return False
    schrijf(0x83, 0x01)
    spad_info = lees(0x92)
    spad_aantal = spad_info & 0x7F
    spad_aperture = (spad_info >> 7) & 0x01
    schrijf(0x81, 0x00)
    schrijf(0xFF, 0x06)
    schrijf(0x83, lees(0x83) & ~0x04)
    schrijf(0xFF, 0x01)
    schrijf(0x00, 0x01)
    schrijf(0xFF, 0x00)
    schrijf(0x80, 0x00)

    # referentie-SPADs aanzetten
    i2c.write(TOF_ADRES, bytes([0xB0]), repeat=True)
    spad_kaart = bytearray(i2c.read(TOF_ADRES, 6))
    schrijf(0xFF, 0x01)
    schrijf(0x4F, 0x00)
    schrijf(0x4E, 0x2C)
    schrijf(0xFF, 0x00)
    schrijf(0xB6, 0xB4)
    if spad_aperture:
        eerste = 12
    else:
        eerste = 0
    aan = 0
    for i in range(48):
        bit = 1 << (i % 8)
        if i < eerste or aan == spad_aantal:
            spad_kaart[i // 8] = spad_kaart[i // 8] & ~bit
        elif spad_kaart[i // 8] & bit:
            aan = aan + 1
    i2c.write(TOF_ADRES, bytes([0xB0]) + spad_kaart)

    # standaard instellingen
    for i in range(0, len(INSTELLINGEN), 2):
        schrijf(INSTELLINGEN[i], INSTELLINGEN[i + 1])

    # interrupt bij nieuwe meting
    schrijf(0x0A, 0x04)
    schrijf(0x84, lees(0x84) & ~0x10)
    schrijf(0x0B, 0x01)

    # referentie-kalibratie
    schrijf(0x01, 0x01)
    if not referentie_meting(0x40):
        return False
    schrijf(0x01, 0x02)
    if not referentie_meting(0x00):
        return False
    schrijf(0x01, 0xE8)

    # continu meten
    schrijf(0x80, 0x01)
    schrijf(0xFF, 0x01)
    schrijf(0x00, 0x00)
    schrijf(0x91, stop_variabele[kanaal])
    schrijf(0x00, 0x01)
    schrijf(0xFF, 0x00)
    schrijf(0x80, 0x00)
    schrijf(0x00, 0x02)
    return True


def opstarten_alle():
    # geeft een lijst met kanalen die niet opstarten
    fout = []
    for kanaal in [LINKS, VOOR, RECHTS]:
        try:
            gelukt = opstarten(kanaal)
        except OSError:
            gelukt = False
        if not gelukt:
            fout.append(kanaal)
    return fout


def afstand(kanaal):
    # afstand in cm; is er nog geen nieuwe meting, dan de vorige
    try:
        kies_kanaal(kanaal)
        if lees(0x13) & 0x07 == 0:
            return laatste[kanaal]
        i2c.write(TOF_ADRES, bytes([0x1E]), repeat=True)
        data = i2c.read(TOF_ADRES, 2)
        schrijf(0x0B, 0x01)
    except OSError:
        laatste[kanaal] = GEEN_METING
        return GEEN_METING

    mm = (data[0] << 8) | data[1]
    if mm >= 8000:
        laatste[kanaal] = BUITEN_BEREIK
    else:
        laatste[kanaal] = mm // 10
    return laatste[kanaal]
