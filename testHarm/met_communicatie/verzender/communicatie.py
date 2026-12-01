# communicatie.py - radio naar htools.nl/robot, zonder main/sensoren/motoren aan te passen.
# stuurt 5x per seconde de metingen (AW,...), een logregel (AT,...) als de toestand
# verandert (naam uit het commentaar bovenin main.py) en START/STOP van de website
# telt als knop A/B. Nodig in main.py: "import communicatie" onder "import motoren".
# uitleg: zie testHarm/README.md

import microbit
import radio
import sensoren
import motoren
import __main__ as hoofd       # het draaiende main.py zelf

# in te vullen (gelijk houden met de ontvanger!):
RADIO_GROEP = 42
RADIO_KANAAL = 7
RADIO_LENGTE = 128      # logregels zijn langer dan 64 tekens
INTERVAL = 200          # ms tussen metingberichten
STOP_AFSTAND = 4        # zelfde als toestand 2 in main.py

radio.config(group=RADIO_GROEP, channel=RADIO_KANAAL, length=RADIO_LENGTE, power=6)
radio.on()

laatste_bericht = 0
teller = 0              # berichtnummer, zo ziet de website gemiste berichten
opdracht = None         # 'START'/'STOP' van de website, nog niet opgehaald
actie = 'stoppen'       # laatste motoractie
# laatst gemeten, None = niet gemeten sinds het vorige bericht
lijn_links = lijn_rechts = 0
vooruit = rechts = links = None

echte_lijn = sensoren.meet_lijnsensoren
echte_vooruit = sensoren.afstand_vooruit
echte_rechts = sensoren.afstand_rechts
echte_links = sensoren.afstand_links


# ---- logregels ----

def lees_toestanden():
    # "#    1. draaien     draaien naar ..." bovenin main.py -> "1. draaien"
    teksten = {1: '1. draaien', 2: '2. stoppen', 3: '3. kruising', 4: '4. lijnen volgen'}
    try:
        with open('main.py') as f:
            while True:     # micro:bit kan geen 'for regel in bestand', wel readline()
                regel = f.readline()
                if not regel:
                    break
                t = regel.strip()
                if t.startswith('#'):
                    t = t[1:].strip()
                    if len(t) > 3 and t[0] in '123456789' and t[1] == '.':
                        teksten[int(t[0])] = t.split('  ')[0].rstrip('.')
    except OSError:
        pass
    return teksten

TOESTANDEN = lees_toestanden()

# wat er deze ronde van main.py gebeurt
ronde_nieuw = False
ronde_stap = None       # 1 t/m 4, None = rijdt niet
ronde_acties = []
ronde_lijn = (0, 0)
ronde_v = ronde_v_laatst = ronde_r = ronde_l = None
laatste_log = ''


def stuur_log(tekst):
    global laatste_log
    laatste_log = tekst
    print(tekst)        # ook via USB als de wagen aan de pc zit
    radio.send('AT,' + tekst[:RADIO_LENGTE - 6])

def cm(a):
    if a is None:
        return '-'
    if a < 0:
        return 'geen echo'
    return str(int(a)) + ' cm'

def bepaal_stap():
    # zelfde volgorde als de if/elif in main.py
    if getattr(hoofd, 'draaien', None):
        return 1
    if ronde_v is not None and 0 <= ronde_v <= STOP_AFSTAND:
        return 2
    if ronde_lijn == (1, 1):
        return 3
    return 4

def ronde_tekst():
    s = ronde_stap
    a = ronde_acties
    t = TOESTANDEN.get(s, str(s))
    if s == 1 and 'stoppen' in a:
        t += ' -> lijn gevonden, klaar met draaien'
    elif s == 2:
        t += ' (vooruit ' + cm(ronde_v) + ')'
    elif s == 3:
        k = ''
        if 'achteruit' in a:
            k = 'achteruit tot ' + cm(ronde_v_laatst) + ', '
        if 'rechts_draaien' in a:
            k += 'rechts afslaan'
        elif 'links_draaien' in a:
            k += 'links afslaan'
        elif 'vooruit' in a:
            k += 'rechtdoor'
        else:
            k += 'gestopt'      # knop B of website tijdens achteruit rijden
        t += ' -> ' + k + ' (vooruit ' + cm(ronde_v) + ', rechts ' + cm(ronde_r) + \
            ', links ' + cm(ronde_l) + ')'
    return t

def nieuwe_ronde():
    # vorige ronde afsluiten (logregel als hij anders is), nieuwe beginnen
    global ronde_nieuw, ronde_stap, ronde_acties, ronde_v, ronde_v_laatst, ronde_r, ronde_l
    if ronde_stap is not None:
        t = ronde_tekst()
        if t != laatste_log:
            stuur_log(t)
    ronde_nieuw = True
    ronde_stap = None
    ronde_acties = []
    ronde_v = ronde_v_laatst = ronde_r = ronde_l = None


# ---- sensoren: zelfde meting, maar onthouden ----

def meet_lijnsensoren():
    global lijn_links, lijn_rechts, ronde_lijn
    lijn_links, lijn_rechts = echte_lijn()
    ronde_lijn = (lijn_links, lijn_rechts)
    return lijn_links, lijn_rechts

def afstand_vooruit():
    global vooruit, ronde_v, ronde_v_laatst
    vooruit = ronde_v_laatst = echte_vooruit()
    if ronde_v is None:
        ronde_v = vooruit       # eerste meting: daarop beslist main.py
    return vooruit

def afstand_rechts():
    global rechts, ronde_r
    rechts = ronde_r = echte_rechts()
    return rechts

def afstand_links():
    global links, ronde_l
    links = ronde_l = echte_links()
    return links

sensoren.meet_lijnsensoren = meet_lijnsensoren
sensoren.afstand_vooruit = afstand_vooruit
sensoren.afstand_rechts = afstand_rechts
sensoren.afstand_links = afstand_links


# ---- motoren: zelfde aansturing, maar onthouden welke ----

def maak_jasje(naam, functie):
    def jasje(*args):
        global actie, ronde_nieuw, ronde_stap
        actie = naam
        ronde_acties.append(naam)
        if ronde_nieuw and rijdt():     # eerste motoractie: nu is de toestand te zien
            ronde_nieuw = False
            ronde_stap = bepaal_stap()
        return functie(*args)
    return jasje

def leeg():
    pass

# elke functie uit motoren.py zelf (ook nieuwe), niet motoren() en microbit-dingen
for naam in dir(motoren):
    f = getattr(motoren, naam)
    if not (naam.startswith('_') or naam == 'motoren' or hasattr(microbit, naam)
            or type(f) is not type(leeg)):
        setattr(motoren, naam, maak_jasje(naam, f))


# ---- slimme knoppen: knop A/B of START/STOP van de website ----

class SlimmeKnop:
    def __init__(self, knop, mijn_opdracht, naam):
        self.knop = knop
        self.mijn_opdracht = mijn_opdracht
        self.naam = naam

    def was_pressed(self):
        global opdracht
        start = self.mijn_opdracht == 'START'
        if start:
            nieuwe_ronde()              # main.py vraagt knop A als eerste in elke ronde
        bijwerken()
        gedrukt = self.knop.was_pressed()   # altijd uitlezen, anders blijft een oude druk hangen
        door = 'met ' + self.naam
        if opdracht == self.mijn_opdracht:
            opdracht = None
            gedrukt = True
            door = 'via website'
        if gedrukt and start != rijdt():    # alleen loggen als er echt iets verandert
            stuur_log(('Gestart ' if start else 'Gestopt ') + door)
        return gedrukt

knop_a = SlimmeKnop(microbit.button_a, 'START', 'knop A')
knop_b = SlimmeKnop(microbit.button_b, 'STOP', 'knop B')
hoofd.button_a = knop_a     # vervangt button_a/b uit "from microbit import *" in main.py
hoofd.button_b = knop_b


# ---- radio ----

def lees_radio():
    global opdracht
    while True:
        try:
            b = radio.receive()
        except ValueError:
            continue                    # kapot bericht
        if b is None:
            return
        if b in ('CMD,START', 'CMD,STOP'):
            opdracht = b[4:]

def rijdt():
    return bool(getattr(hoofd, 'uitvoeren', False))

def getal(a):
    if a is None:
        return '-'          # niet gemeten
    if a < 0:
        return '999'        # -1 = geen echo
    return str(int(a))

def meet_alles():
    # wagen staat stil: zelf alles meten, zo kun je met je hand testen
    global lijn_links, lijn_rechts, vooruit, rechts, links
    lijn_links, lijn_rechts = echte_lijn()
    vooruit = echte_vooruit()
    microbit.sleep(20)      # echo van de vorige sensor laten uitsterven
    rechts = echte_rechts()
    microbit.sleep(20)
    links = echte_links()

def verstuur():
    # AW,teller,rijdt,draaien,actie,lijn links,lijn rechts,vooruit,rechts,links
    global laatste_bericht, teller, vooruit, rechts, links
    d = getattr(hoofd, 'draaien', None)
    radio.send(','.join(['AW', str(teller), '1' if rijdt() else '0',
                         'R' if d == 'rechts_draaien' else 'L' if d == 'links_draaien' else '-',
                         actie, str(lijn_links), str(lijn_rechts),
                         getal(vooruit), getal(rechts), getal(links)]))
    laatste_bericht = microbit.running_time()
    teller = (teller + 1) % 1000
    vooruit = rechts = links = None

fout_gemeld = False

def bijwerken():
    # elke ronde via de slimme knoppen; een radiofout mag de wagen nooit laten stoppen
    global fout_gemeld
    try:
        lees_radio()
        if microbit.running_time() - laatste_bericht >= INTERVAL:
            if not rijdt():
                meet_alles()
            verstuur()
    except Exception as e:
        if not fout_gemeld:
            print('communicatie fout:', e)
            fout_gemeld = True


stuur_log('Wagen aan, wacht op start (knop A of website)')
