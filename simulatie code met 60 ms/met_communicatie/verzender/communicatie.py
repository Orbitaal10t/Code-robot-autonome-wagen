# communicatie.py - radio naar htools.nl/robot, zonder main/sensoren/motoren aan te passen.
# - 5x per seconde de metingen (AW,...) naar de ontvanger
# - een logregel (AT,...) zodra de wagen in een andere stap van main.py komt,
#   met de tekst uit het commentaar van main.py (# 1. t/m # 6.)
# - START/STOP van de website telt als knop A/B
# nodig in main.py: "import communicatie" direct onder "import motoren".
# uitleg hoe het werkt: zie ../README.md

import microbit
import radio
import sensoren
import motoren
import __main__ as hoofdprogramma      # het draaiende main.py zelf

# in te vullen waardes (gelijk houden met de ontvanger!):
RADIO_GROEP = 42        # 0 t/m 255
RADIO_KANAAL = 7        # 0 t/m 83
RADIO_LENGTE = 128      # max. berichtlengte in bytes, logregels zijn langer dan 64
INTERVAL = 200          # ms tussen twee metingberichten (5x per seconde)

# acties die de website niet kent -> de dichtstbijzijnde die hij wel kent
WEBSITE_NAAM = {
    'remmen': 'stoppen',
    'vooruit_langzaam': 'vooruit',
    'uitlijnen_links': 'links_bijsturen',
    'uitlijnen_rechts': 'rechts_bijsturen',
}

radio.config(group=RADIO_GROEP, channel=RADIO_KANAAL, length=RADIO_LENGTE, power=6)
radio.on()

laatste_bericht = 0     # moment (ms) van het laatste metingbericht
teller = 0              # berichtnummer, zo ziet de website of er berichten kwijt raken
opdracht = None         # 'START'/'STOP' van de website, nog niet door main.py opgehaald
rijdt_zelf = False      # reserve als main.py geen "uitvoeren" heeft
actie = 'stoppen'       # laatste motoractie
diepte = 0              # remmen() roept zelf stoppen() aan, dan telt alleen remmen

# laatst gemeten waardes, None = niet gemeten sinds het vorige bericht
lijn_links = 0
lijn_rechts = 0
vooruit = None
rechts = None
links = None

# de echte functies bewaren voordat ze een jasje krijgen
echte_lijnsensoren = sensoren.meet_lijnsensoren
echte_vooruit = sensoren.afstand_vooruit
echte_rechts = sensoren.afstand_rechts
echte_links = sensoren.afstand_links


# ---------- logregels: teksten uit main.py ----------

def zonder_haakjes(tekst):
    # "1. Rechtsom draaien (minimaal 250 ms) tot ..." -> "1. Rechtsom draaien tot ..."
    while '(' in tekst and ')' in tekst:
        begin = tekst.index('(')
        eind = tekst.index(')', begin) if ')' in tekst[begin:] else len(tekst) - 1
        tekst = tekst[:begin].rstrip() + ' ' + tekst[eind + 1:].lstrip()
    return tekst.strip()

def lees_stappen():
    # commentaarregels "# 1. ..." t/m "# 9. ..." uit main.py halen
    teksten = {1: '1. Rechtsom draaien', 2: '2. Linksom draaien', 3: '3. Rechtzetten na rechterbocht',
               4: '4. Rechtzetten na linkerbocht', 5: '5. Kruispunt', 6: '6. Normaal lijnvolgen'}
    try:
        with open('main.py') as bestand:
            while True:     # micro:bit kan geen 'for regel in bestand', wel readline()
                regel = bestand.readline()
                if not regel:
                    break
                tekst = regel.strip()
                if tekst.startswith('#'):
                    tekst = tekst[1:].strip()
                    if len(tekst) > 3 and tekst[0] in '123456789' and tekst[1] == '.':
                        teksten[int(tekst[0])] = zonder_haakjes(tekst).rstrip('.')
    except OSError:
        pass        # niet te lezen: standaardteksten
    return teksten

STAPPEN = lees_stappen()

# wat er deze ronde van main.py gebeurt
ronde_nieuw = False     # nieuwe ronde begonnen, nog geen motoractie gezien
ronde_stap = None       # 1 t/m 6, 'noodstop' of None (rijdt niet)
ronde_acties = []
ronde_lijn = (0, 0)
ronde_vooruit = None
ronde_rechts = None
ronde_links = None
laatste_log = ''        # alleen een logregel sturen als hij anders is


def stuur_log(tekst):
    global laatste_log
    laatste_log = tekst
    print(tekst)                                    # zichtbaar als de wagen aan de pc zit
    radio.send('AT,' + tekst[:RADIO_LENGTE - 6])

def cm(afstand):
    if afstand is None:
        return '-'
    if afstand <= 0:
        return 'geen echo'
    return str(int(afstand)) + ' cm'

def bepaal_stap(eerste_actie):
    # zelfde volgorde als de if/elif in main.py
    for stap, naam in ((1, 'draaien_rechts'), (2, 'draaien_links'),
                       (3, 'uitlijnen_na_rechts'), (4, 'uitlijnen_na_links')):
        if getattr(hoofdprogramma, naam, False):
            return stap
    if ronde_lijn == (1, 1):
        return 5
    if eerste_actie == 'remmen':
        return 'noodstop'      # "elif AV <= AFSTAND_STOP" in main.py
    return 6

def ronde_tekst():
    stap = ronde_stap
    if stap == 'noodstop':
        return 'Noodstop: obstakel vooruit (' + cm(ronde_vooruit) + ')'
    tekst = STAPPEN.get(stap, str(stap))
    geremd = 'remmen' in ronde_acties
    if stap in (1, 2) and geremd:
        tekst += ' -> lijn gevonden, klaar met draaien'
    elif stap in (3, 4) and geremd:
        tekst += ' -> recht, klaar met uitlijnen'
    elif stap == 5:
        if 'rechts_draaien' in ronde_acties:
            keuze = 'rechts afslaan'
        elif 'links_draaien' in ronde_acties:
            keuze = 'links afslaan'
        elif geremd:
            keuze = 'stoppen, obstakel vooruit'
        else:
            keuze = 'rechtdoor'
        tekst += ' -> ' + keuze + ' (vooruit ' + cm(ronde_vooruit) + ', rechts ' + \
            cm(ronde_rechts) + ', links ' + cm(ronde_links) + ')'
    return tekst

def nieuwe_ronde():
    # vorige ronde afsluiten (logregel als de stap veranderd is), nieuwe beginnen
    global ronde_nieuw, ronde_stap, ronde_acties, ronde_vooruit, ronde_rechts, ronde_links
    if ronde_stap is not None:
        tekst = ronde_tekst()
        if tekst != laatste_log:
            stuur_log(tekst)
    ronde_nieuw = True
    ronde_stap = None
    ronde_acties = []
    ronde_vooruit = ronde_rechts = ronde_links = None


# ---------- sensoren: zelfde meting, maar onthouden ----------

def meet_lijnsensoren():
    global lijn_links, lijn_rechts, ronde_lijn
    knoppen_vervangen()     # vangnet als "import communicatie" te hoog in main.py staat
    lijn_links, lijn_rechts = echte_lijnsensoren()
    ronde_lijn = (lijn_links, lijn_rechts)
    return lijn_links, lijn_rechts

def afstand_vooruit():
    global vooruit, ronde_vooruit
    vooruit = ronde_vooruit = echte_vooruit()
    return vooruit

def afstand_rechts():
    global rechts, ronde_rechts
    rechts = ronde_rechts = echte_rechts()
    return rechts

def afstand_links():
    global links, ronde_links
    links = ronde_links = echte_links()
    return links

sensoren.meet_lijnsensoren = meet_lijnsensoren
sensoren.afstand_vooruit = afstand_vooruit
sensoren.afstand_rechts = afstand_rechts
sensoren.afstand_links = afstand_links


# ---------- motoren: zelfde aansturing, maar onthouden welke ----------

def maak_jasje(naam, functie):
    def jasje(*args):
        global actie, diepte, ronde_nieuw, ronde_stap
        if diepte == 0:
            actie = naam
            ronde_acties.append(naam)
            if ronde_nieuw and rijdt():         # eerste motoractie: nu is de stap te zien
                ronde_nieuw = False
                ronde_stap = bepaal_stap(naam)
        diepte += 1
        try:
            return functie(*args)
        finally:
            diepte -= 1
    return jasje

def lege_functie():
    pass

# elke functie uit motoren.py zelf krijgt een jasje (ook nieuwe), motoren() en microbit-dingen niet
for naam in dir(motoren):
    functie = getattr(motoren, naam)
    if (naam.startswith('_') or naam == 'motoren' or hasattr(microbit, naam)
            or type(functie) is not type(lege_functie)):
        continue
    setattr(motoren, naam, maak_jasje(naam, functie))


# ---------- slimme knoppen: knop A/B of START/STOP van de website ----------

class SlimmeKnop:
    def __init__(self, echte_knop, mijn_opdracht, knopnaam):
        self.echte_knop = echte_knop
        self.mijn_opdracht = mijn_opdracht
        self.knopnaam = knopnaam

    def was_pressed(self):
        global opdracht, rijdt_zelf
        if self.mijn_opdracht == 'START':
            nieuwe_ronde()                      # main.py vraagt knop A als eerste in elke ronde
        bijwerken()
        gedrukt = self.echte_knop.was_pressed() # altijd uitlezen, anders blijft een oude druk hangen
        door = 'met ' + self.knopnaam
        if opdracht == self.mijn_opdracht:
            opdracht = None
            gedrukt = True
            door = 'via website'
        if gedrukt:
            start = self.mijn_opdracht == 'START'
            if start != rijdt():                # alleen loggen als er echt iets verandert
                stuur_log(('Gestart ' if start else 'Gestopt ') + door)
            rijdt_zelf = start
        return gedrukt

    def is_pressed(self):
        return self.echte_knop.is_pressed()

    def get_presses(self):
        return self.echte_knop.get_presses()

knop_a = SlimmeKnop(microbit.button_a, 'START', 'knop A')
knop_b = SlimmeKnop(microbit.button_b, 'STOP', 'knop B')

def knoppen_vervangen():
    # werkt alleen als "import communicatie" ONDER "from microbit import *" staat
    if getattr(hoofdprogramma, 'button_a', None) is not knop_a:
        hoofdprogramma.button_a = knop_a
        hoofdprogramma.button_b = knop_b

knoppen_vervangen()


# ---------- radio ----------

def lees_radio():
    global opdracht
    while True:
        try:
            bericht = radio.receive()
        except ValueError:
            continue                            # kapot bericht
        if bericht is None:
            return
        if bericht.startswith('CMD,') and bericht[4:] in ('START', 'STOP'):
            opdracht = bericht[4:]

def rijdt():
    return bool(getattr(hoofdprogramma, 'uitvoeren', rijdt_zelf))

def draai_letter():
    if getattr(hoofdprogramma, 'draaien_rechts', False):
        return 'R'
    if getattr(hoofdprogramma, 'draaien_links', False):
        return 'L'
    return '-'

def afstand_tekst(afstand):
    if afstand is None:
        return '-'                  # niet gemeten
    if afstand <= 0:
        return '999'                # 0 = geen echo = buiten bereik
    return str(int(afstand))

def meet_alles():
    # wagen staat stil: zelf alles meten, zo kun je met je hand testen
    global lijn_links, lijn_rechts, vooruit, rechts, links
    lijn_links, lijn_rechts = echte_lijnsensoren()
    vooruit = echte_vooruit()
    rechts = echte_rechts()
    links = echte_links()

def verstuur():
    # AW,teller,rijdt,draaien,actie,lijn links,lijn rechts,vooruit,rechts,links
    # voorbeeld: AW,57,1,-,vooruit,0,0,23,-,-
    global laatste_bericht, teller, vooruit, rechts, links
    radio.send(','.join([
        'AW', str(teller), '1' if rijdt() else '0', draai_letter(),
        WEBSITE_NAAM.get(actie, actie), str(lijn_links), str(lijn_rechts),
        afstand_tekst(vooruit), afstand_tekst(rechts), afstand_tekst(links),
    ]))
    laatste_bericht = microbit.running_time()
    teller = (teller + 1) % 1000
    vooruit = rechts = links = None

fout_gemeld = False

def bijwerken():
    # elke ronde via de slimme knoppen; een radiofout mag de wagen nooit laten stoppen
    global fout_gemeld
    try:
        knoppen_vervangen()
        lees_radio()
        if microbit.running_time() - laatste_bericht < INTERVAL:
            return
        if not rijdt():
            meet_alles()
        verstuur()
    except Exception as fout:
        if not fout_gemeld:
            print('communicatie fout:', fout)
            fout_gemeld = True


stuur_log('Wagen aan, wacht op start (knop A of website)')
