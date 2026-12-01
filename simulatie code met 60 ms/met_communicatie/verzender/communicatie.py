# communicatie.py
# alles wat met de radio te maken heeft, zonder dat main.py, sensoren.py of
# motoren.py daarvoor aangepast hoeven te worden.
#
# - stuurt 5x per seconde naar de micro:bit aan de computer wat de wagen doet
#   (te zien op htools.nl/robot)
# - luistert of de website START of STOP stuurt, en doet dan alsof
#   knop A (start) of knop B (stop) is ingedrukt
#
# gebruik: dit bestand staat naast main.py, sensoren.py en motoren.py op de
# micro:bit in de wagen. main.py heeft EEN extra regel direct onder "import motoren":
#
#     import communicatie
#
# meer hoeft er niet. Waarom die ene regel wel nodig is: een micro:bit start
# alleen main.py vanzelf, een bestand dat niemand importeert draait nooit.
# nieuwe versie van main/sensoren/motoren? kopieer ze hierheen en zet die regel
# er weer in. communicatie.py zelf hoeft dan niet mee te veranderen.
#
# hoe het werkt (zonder de andere bestanden te veranderen):
# - knop A en B in main.py worden vervangen door "slimme knoppen". main.py vraagt
#   elke ronde button_a.was_pressed(), op dat moment leest deze file ook de radio
#   en verstuurt hij een bericht als het tijd is.
# - de functies in sensoren.py en motoren.py krijgen een "jasje": ze doen precies
#   hetzelfde als eerst, maar onthouden ook wat ze gemeten of gedaan hebben.
# - of de wagen rijdt en of hij draait, leest hij direct uit main.py
#   (uitvoeren, draaien_rechts, draaien_links).

import microbit
import radio
import sensoren
import motoren
import __main__ as hoofdprogramma      # het draaiende main.py zelf

# in te vullen waardes (moeten gelijk zijn aan die in de ontvanger!):
RADIO_GROEP = 42        # 0 t/m 255, eigen nummer zodat andere groepen ons niet storen
RADIO_KANAAL = 7        # 0 t/m 83
INTERVAL = 200          # ms tussen twee berichten, 200 ms = 5x per seconde

# acties die de website niet kent, vertalen naar de dichtstbijzijnde die hij wel kent
# (de website kent: vooruit, links_bijsturen, rechts_bijsturen, links_draaien,
#  rechts_draaien, stoppen). Weghalen uit deze lijst = de echte naam versturen.
WEBSITE_NAAM = {
    'remmen': 'stoppen',
    'vooruit_langzaam': 'vooruit',
    'uitlijnen_links': 'links_bijsturen',
    'uitlijnen_rechts': 'rechts_bijsturen',
}

# radio aanzetten
# length = maximale berichtlengte in bytes, power = zendvermogen 0 t/m 7
radio.config(group=RADIO_GROEP, channel=RADIO_KANAAL, length=64, power=6)
radio.on()

laatste_bericht = 0     # moment (ms) waarop het laatste bericht verstuurd is
teller = 0              # telt de berichten, zo ziet de website of er berichten kwijt raken
opdracht = None         # 'START' of 'STOP' van de website, nog niet door main.py opgehaald
rijdt_zelf = False      # reserve: zelf bijhouden of de wagen rijdt, voor als main.py geen "uitvoeren" heeft
actie = 'stoppen'       # wat de motoren het laatst deden
diepte = 0              # hulpje: remmen() roept zelf stoppen() aan, dan telt alleen remmen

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


# ---------- sensoren: zelfde meting, maar onthouden ----------

def meet_lijnsensoren():
    global lijn_links, lijn_rechts
    knoppen_vervangen()     # vangnet als "import communicatie" te hoog in main.py staat
    lijn_links, lijn_rechts = echte_lijnsensoren()
    return lijn_links, lijn_rechts

def afstand_vooruit():
    global vooruit
    vooruit = echte_vooruit()
    return vooruit

def afstand_rechts():
    global rechts
    rechts = echte_rechts()
    return rechts

def afstand_links():
    global links
    links = echte_links()
    return links

sensoren.meet_lijnsensoren = meet_lijnsensoren
sensoren.afstand_vooruit = afstand_vooruit
sensoren.afstand_rechts = afstand_rechts
sensoren.afstand_links = afstand_links


# ---------- motoren: zelfde aansturing, maar onthouden welke ----------

def maak_jasje(naam, functie):
    def jasje(*args):
        global actie, diepte
        if diepte == 0:
            actie = naam
        diepte += 1
        try:
            return functie(*args)
        finally:
            diepte -= 1
    return jasje

def lege_functie():
    pass

# elke functie die in motoren.py zelf gemaakt is (vooruit, remmen, ...) krijgt een jasje,
# ook functies die er later bij komen. motoren() zelf en dingen uit microbit niet.
for naam in dir(motoren):
    functie = getattr(motoren, naam)
    if (naam.startswith('_') or naam == 'motoren' or hasattr(microbit, naam)
            or type(functie) is not type(lege_functie)):
        continue
    setattr(motoren, naam, maak_jasje(naam, functie))


# ---------- de slimme knoppen ----------

class SlimmeKnop:
    # gedraagt zich als button_a / button_b, maar telt een opdracht van de website
    # mee als een druk op de knop
    def __init__(self, echte_knop, mijn_opdracht):
        self.echte_knop = echte_knop
        self.mijn_opdracht = mijn_opdracht

    def was_pressed(self):
        global opdracht, rijdt_zelf
        bijwerken()                             # radio lezen en evt. bericht sturen
        gedrukt = self.echte_knop.was_pressed() # altijd uitlezen, anders blijft een oude druk hangen
        if opdracht == self.mijn_opdracht:
            opdracht = None
            gedrukt = True
        if gedrukt:
            rijdt_zelf = (self.mijn_opdracht == 'START')
        return gedrukt

    def is_pressed(self):
        return self.echte_knop.is_pressed()

    def get_presses(self):
        return self.echte_knop.get_presses()

knop_a = SlimmeKnop(microbit.button_a, 'START')
knop_b = SlimmeKnop(microbit.button_b, 'STOP')

def knoppen_vervangen():
    # main.py heeft button_a en button_b uit "from microbit import *", die vervangen we.
    # werkt alleen als "import communicatie" ONDER "from microbit import *" staat.
    if getattr(hoofdprogramma, 'button_a', None) is not knop_a:
        hoofdprogramma.button_a = knop_a
        hoofdprogramma.button_b = knop_b

knoppen_vervangen()


# ---------- radio ----------

def lees_radio():
    # alle binnengekomen berichten lezen, de laatste START of STOP telt
    global opdracht
    while True:
        try:
            bericht = radio.receive()           # None als er niets is
        except ValueError:
            continue                            # kapot bericht, overslaan
        if bericht is None:
            return
        if bericht.startswith('CMD,') and bericht[4:] in ('START', 'STOP'):
            opdracht = bericht[4:]

def rijdt():
    # liefst rechtstreeks uit main.py, anders zelf bijgehouden
    return bool(getattr(hoofdprogramma, 'uitvoeren', rijdt_zelf))

def draai_letter():
    if getattr(hoofdprogramma, 'draaien_rechts', False):
        return 'R'
    if getattr(hoofdprogramma, 'draaien_links', False):
        return 'L'
    draaien = getattr(hoofdprogramma, 'draaien', None)     # oudere main.py (testHarm)
    if draaien == 'rechts_draaien':
        return 'R'
    if draaien == 'links_draaien':
        return 'L'
    return '-'

def afstand_tekst(afstand):
    if afstand is None:
        return '-'                  # niet gemeten
    if afstand <= 0:
        return '999'                # sensoren.py geeft 0 bij geen echo = buiten bereik
    return str(int(afstand))        # hele cm is nauwkeurig genoeg

def meet_alles():
    # wagen staat stil: zelf alles meten, zo kun je met je hand testen of alles werkt.
    # sensoren.py wacht zelf 60 ms tussen twee ultrasoon metingen.
    global lijn_links, lijn_rechts, vooruit, rechts, links
    lijn_links, lijn_rechts = echte_lijnsensoren()
    vooruit = echte_vooruit()
    rechts = echte_rechts()
    links = echte_links()

def verstuur():
    # opbouw, gescheiden door komma's (zelfde als testHarm, de website verwacht dit):
    #   AW, teller, rijdt (1/0), draaien (R/L/-), actie, lijn links, lijn rechts,
    #   afstand vooruit, afstand rechts, afstand links
    # voorbeeld: AW,57,1,-,vooruit,0,0,23,-,-
    global laatste_bericht, teller, vooruit, rechts, links
    bericht = ','.join([
        'AW',
        str(teller),
        '1' if rijdt() else '0',
        draai_letter(),
        WEBSITE_NAAM.get(actie, actie),
        str(lijn_links),
        str(lijn_rechts),
        afstand_tekst(vooruit),
        afstand_tekst(rechts),
        afstand_tekst(links),
    ])
    radio.send(bericht)
    laatste_bericht = microbit.running_time()
    teller = (teller + 1) % 1000        # na 999 weer bij 0 beginnen
    # verstuurd, dus weer leeg tot de volgende meting
    vooruit = None
    rechts = None
    links = None

fout_gemeld = False

def bijwerken():
    # wordt elke ronde van main.py aangeroepen via de slimme knoppen.
    # een fout in de radio mag de wagen nooit laten stoppen, daarom try/except.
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
