# main.py  (V2: lijnsensoren via ADS1115, afstand met VL53L0X via multiplexer)

# er zijn 5 toestanden die de wagen aan kan nemen, in volgorde van prioriteit:
#    1. draaien         draait op de plek tot de nieuwe lijn gevonden is.
#    2. stoppen         iets dichterbij dan STOP_AFSTAND voor de wagen (obstakel, slagboom, veiligheid).
#    3. kruis           alle drie de lijnsensoren zwart: kiezen met de rechterhandregel.
#    4. lijn kwijt      geen lijn gezien: zoeken naar de kant waar de lijn het laatst was.
#    5. lijn volgen     bijsturen op de positie van de lijn.
# de eerste toestand die waar is wordt uitgevoerd, de rest wordt die ronde overgeslagen.

from microbit import *
import lijnsensoren
import tof
import motoren

# in te vullen waardes:
BASIS_PROCENT = 45      # snelheid rechtdoor
KP = 2.5                # % bijsturen per mm afwijking van de lijn
DRAAI_PROCENT = 35      # snelheid draaien op de plek
ZOEK_PROCENT = 30       # snelheid draaien als de lijn kwijt is
ZWART = 0.6             # boven deze waarde ziet een sensor zwart
WIT = 0.3               # onder deze waarde ziet een sensor wit
KWIJT_GRENS = 0.15      # L + M + R hieronder = lijn kwijt
STOP_AFSTAND = 50       # in mm, dichterbij dan dit vooruit = stoppen
VRIJ_AFSTAND = 200      # in mm, verder dan dit = daar is een gang
TOF_MEETTIJD = 50       # in ms per meting: langer = nauwkeuriger, maar trager bij stoppen
DOOR_RIJ_TIJD = 150     # in ms, na het kruis doorrijden tot de as boven het kruis staat
MOMENT_WEGHALEN = 300   # in ms stilstaan voor meten en draaien
MIN_DRAAITIJD = 200     # in ms, zo lang eerst draaien voordat een lijn telt
MAX_DRAAITIJD = 4000    # in ms, langer draaien = opgeven

# defines
uitvoeren = False       # rijdt de wagen? (knop A = start, knop B = stop)
gekalibreerd = False
draaien = None          # None, 'rechts' of 'links'
lijnen_te_gaan = 0      # zoveel lijnen moet de middelste sensor nog passeren bij draaien
van_lijn_af = False     # is de middelste sensor al van de vorige lijn af?
draai_start = 0
op_kruis = False        # staat de wagen nog op een kruis dat al geteld is?
laatste_positie = 0     # waar de lijn het laatst was in mm
toestand = ''


def meld(tekst):
    # alleen printen als de toestand verandert
    global toestand
    if tekst != toestand:
        toestand = tekst
        print(tekst)


def kalibreren():
    # heen en weer draaien zodat elke lijnsensor wit en zwart ziet
    laagste = [99999, 99999, 99999]
    hoogste = [-99999, -99999, -99999]
    for richting in ['links', 'rechts', 'links']:
        if richting == 'links':
            motoren.links_draaien(DRAAI_PROCENT)
        else:
            motoren.rechts_draaien(DRAAI_PROCENT)
        start = running_time()
        while running_time() - start < 600:
            ruw = lijnsensoren.lees_ruw()
            for i in range(3):
                if ruw[i] < laagste[i]:
                    laagste[i] = ruw[i]
                if ruw[i] > hoogste[i]:
                    hoogste[i] = ruw[i]
    motoren.remmen()
    lijnsensoren.kalibratie_opslaan(laagste, hoogste)
    print('wit:', lijnsensoren.wit, 'zwart:', lijnsensoren.zwart)


def start_draaien(richting, aantal_lijnen):
    global draaien, lijnen_te_gaan, van_lijn_af, draai_start
    draaien = richting
    lijnen_te_gaan = aantal_lijnen
    van_lijn_af = False
    draai_start = running_time()


def kruis_keuze():
    # rechterhandregel: rechts, anders rechtdoor, anders links, anders omkeren
    global op_kruis
    motoren.rijden(BASIS_PROCENT, BASIS_PROCENT)
    sleep(DOOR_RIJ_TIJD)
    motoren.remmen()
    sleep(MOMENT_WEGHALEN)     # ook tijd voor een verse meting van alle ToF's

    links = tof.afstand(tof.LINKS)
    voor = tof.afstand(tof.VOOR)
    rechts = tof.afstand(tof.RECHTS)
    print('kruis: links', links, 'voor', voor, 'rechts', rechts)

    if rechts > VRIJ_AFSTAND:
        meld('3. kruis -> rechts')
        start_draaien('rechts', 1)
    elif voor > VRIJ_AFSTAND:
        meld('3. kruis -> rechtdoor')
        op_kruis = True
    elif links > VRIJ_AFSTAND:
        meld('3. kruis -> links')
        start_draaien('links', 1)
    else:
        meld('3. kruis -> omkeren')
        start_draaien('rechts', 2)


# opstarten
motoren.stoppen()
fout = tof.opstarten_alle(TOF_MEETTIJD)
if len(fout) > 0:
    print('ToF start niet op kanaal:', fout)
    display.show('T')
else:
    display.show(Image.ARROW_W)
print('configured for flight')

while True:
    if button_a.was_pressed():
        if not gekalibreerd:
            display.show('K')
            kalibreren()
            gekalibreerd = True
        uitvoeren = True
        draaien = None
        op_kruis = False
        display.show(Image.HAPPY)
        meld('gestart')
    elif button_b.was_pressed():
        uitvoeren = False
        motoren.stoppen()
        display.show(Image.NO)
        meld('gestopt met knop B')

    if not uitvoeren:
        sleep(20)
        continue

    links, midden, rechts = lijnsensoren.lees_zwart()
    voor = tof.afstand(tof.VOOR)

    # 1. draaien
    if draaien is not None:
        meld('1. draaien ' + draaien)
        if draaien == 'rechts':
            motoren.rechts_draaien(DRAAI_PROCENT)
        else:
            motoren.links_draaien(DRAAI_PROCENT)

        draaitijd = running_time() - draai_start
        if not van_lijn_af:
            if midden < WIT and draaitijd > MIN_DRAAITIJD:
                van_lijn_af = True
        elif midden > ZWART:
            lijnen_te_gaan = lijnen_te_gaan - 1
            van_lijn_af = False
            if lijnen_te_gaan == 0:
                motoren.remmen()
                draaien = None
                op_kruis = True
                meld('1. draaien -> lijn gevonden')

        if draaitijd > MAX_DRAAITIJD:
            motoren.remmen()
            draaien = None
            meld('1. draaien -> te lang, opgegeven')

    # 2. stoppen (alleen bij een echte meting)
    elif voor >= 0 and voor < STOP_AFSTAND:
        meld('2. stoppen (vooruit ' + str(voor) + ' mm)')
        motoren.stoppen()

    # 3. kruis
    elif links > ZWART and midden > ZWART and rechts > ZWART and not op_kruis:
        kruis_keuze()

    # 4. lijn kwijt
    elif links + midden + rechts < KWIJT_GRENS:
        meld('4. lijn kwijt, zoeken')
        if laatste_positie < 0:
            motoren.links_draaien(ZOEK_PROCENT)
        else:
            motoren.rechts_draaien(ZOEK_PROCENT)

    # 5. lijn volgen
    else:
        meld('5. lijn volgen')
        if links < WIT and rechts < WIT:
            op_kruis = False        # buitenste sensoren weer wit: kruis voorbij
        laatste_positie = lijnsensoren.positie(links, midden, rechts)
        bijsturen = KP * laatste_positie
        motoren.rijden(BASIS_PROCENT + bijsturen, BASIS_PROCENT - bijsturen)
