# main.py

# er zijn 4 toestanden die de wagen aan kan nemen, in volgorde van prioriteit:
#    1. draaien            draaien naar links of rechts en draait tot de lijn weer gevonden is.
#    2. stoppen            stopt voor obstakel, voor slagboom én veiligheid.
#    3. kruising           beide lijnsensoren zien een lijn en er wordt rechtdoor, rechts of links gekozen.
#    4. lijnen volgen      dus recht door rijden.
# de eerste toestand die waar is wordt uitgevoerd, de rest wordt die ronde overgeslagen.

from microbit import *
import sensoren
import motoren
import communicatie   # radio naar htools.nl/robot, de enige regel die anders is dan normaal/main.py

#defines
uitvoeren = False       # rijdt de wagen? (knop A = start, knop B = stop)
draaien = None          # None = niet draaien, anders 'rechts_draaien' of 'links_draaien'
draai_start = 0         # moment waar het draaien begint om op verder te tellen

# in tevullen waardes:
MIN_DRAAITIJD = 300     # minimale tijd in ms dat de robot moet draaien
DRAAI_AFSTAND = 10      # afstand in cm
MOMENT_WEGHALEN = 500   # het aantal ms dat de wagen stopt om het moment uit de wagen te halen
ACHTERUIT_AFSTAND = 9   # in cm, zoveel ruimte moet er vooruit zijn voordat de wagen gaat draaien
MAX_ACHTERUIT_TIJD = 1500   # in ms, langer rijdt hij nooit achteruit (veiligheid)
MAX_GEEN_ECHO = 3       # zoveel keer achter elkaar geen echo (-1) = niets in de buurt, dus ruimte genoeg

display.off()       # display uit, zodat pinnen 3, 4 en 9 vrij zijn voor de sensoren
motoren.stoppen()
print('configured for flight')

def achteruit_tot_ruimte():
    # rijdt achteruit tot de voorste sensor meer dan ACHTERUIT_AFSTAND cm ziet.
    # is er al ruimte genoeg, dan rijdt hij niet achteruit.
    # stopt ook na MAX_ACHTERUIT_TIJD ms, of als knop B wordt ingedrukt.
    # geeft False terug als knop B is ingedrukt, anders True.
    start = running_time()
    geen_echo = 0       # telt hoe vaak achter elkaar er geen echo was
    while running_time() - start < MAX_ACHTERUIT_TIJD:
        if button_b.was_pressed():
            motoren.stoppen()
            return False
        afstand = sensoren.afstand_vooruit()
        if afstand < 0:
            # geen echo: kan een losse misser zijn, pas na een paar keer achter elkaar geloven
            geen_echo += 1
            if geen_echo >= MAX_GEEN_ECHO:
                break
        else:
            geen_echo = 0
            if afstand > ACHTERUIT_AFSTAND:
                break       # ruimte genoeg
        motoren.achteruit()
        sleep(20)       # even wachten zodat de echo van de vorige meting weg is
    motoren.stoppen()
    sleep(MOMENT_WEGHALEN)  # het moment er uit halen voordat hij gaat draaien
    return True




while True:
    if button_a.was_pressed() and not uitvoeren:
        uitvoeren = True
        print('start')

    if button_b.was_pressed() and uitvoeren:
        uitvoeren = False
        draaien = None
        motoren.stoppen()

    if not uitvoeren:
        continue        # ga verder met de volgende "while True" ronde

    # uit lezen van sensoren:
    lijn_links, lijn_rechts = sensoren.meet_lijnsensoren()
    afstand_vooruit = sensoren.afstand_vooruit()

    # toestand 1: draaien, naar links of rechts en draait tot de lijn weer gevonden is
    # staat bovenaan: een bocht wordt altijd afgemaakt
    if draaien == 'rechts_draaien':
        lang_genoeg = running_time() - draai_start >= MIN_DRAAITIJD  # True wanneer lang genoeg gedraaid
        # zo wordt de evt lijn waar hij op zit genegeerd
        # daarna draaien tot de lijn weer goed onder de wagen ligt
        # -1 (geen echo) = niets binnen 51 cm, dus ook vrij: anders draait hij op een open baan door
        if lang_genoeg and lijn_rechts == 1 and lijn_links == 0 and (afstand_vooruit >= 15 or afstand_vooruit < 0):
            motoren.remmen()        # meteen stilstaan, niet doordraaien
            draaien = None
            sleep(MOMENT_WEGHALEN)  # het volledige moment er uit halen
        else:
            motoren.rechts_draaien()

    elif draaien == 'links_draaien':
        lang_genoeg = running_time() - draai_start >= MIN_DRAAITIJD  # True wanneer lang genoeg gedraaid
        # zo wordt de evt lijn waar hij op zit genegeerd
        # daarna draaien tot de lijn weer goed onder de wagen ligt
        if lang_genoeg and lijn_links == 1 and lijn_rechts == 0 and (afstand_vooruit >= 15 or afstand_vooruit < 0):
            motoren.remmen()        # meteen stilstaan, niet doordraaien
            draaien = None
            sleep(MOMENT_WEGHALEN)
        else:
            motoren.links_draaien()

    # toestand 2: stoppen, stopt voor obstakel, voor slagboom én veiligheid
    # alleen bij een echte meting: -1 (geen echo) = niets binnen 51 cm, dan gewoon doorrijden
    elif 0 <= afstand_vooruit <= 4:
        motoren.stoppen()

    # toestand 3: kruising, beide lijnsensoren zien een lijn en er wordt iets gekozen
    elif lijn_links == 1 and lijn_rechts == 1:
        richting = None     # welke kant is vrij? None = geen van beide, dan rechtdoor
        if sensoren.afstand_rechts() >= DRAAI_AFSTAND:
            richting = 'rechts_draaien'
        elif sensoren.afstand_links() >= DRAAI_AFSTAND:   # afstand_links alleen meten als rechts dicht is
            richting = 'links_draaien'

        if richting:
            # eerst stilstaan, dan achteruit tot er ruimte is om op de plek te draaien
            motoren.stoppen()
            sleep(MOMENT_WEGHALEN)
            if not achteruit_tot_ruimte():
                uitvoeren = False   # knop B tijdens achteruit rijden: helemaal stoppen
                continue
            draaien = richting
            draai_start = running_time()    # onthoud wanneer het draaien begon
            if draaien == 'rechts_draaien':
                motoren.rechts_draaien()
            else:
                motoren.links_draaien()
        else:
            motoren.vooruit()

    # toestand 4: lijn volgen, recht door rijden en lijn volgen
    elif lijn_links == 0 and lijn_rechts == 0:
        motoren.vooruit()

    elif lijn_links == 1 and lijn_rechts == 0:
        motoren.links_bijsturen()

    elif lijn_links == 0 and lijn_rechts == 1:
        motoren.rechts_bijsturen()
