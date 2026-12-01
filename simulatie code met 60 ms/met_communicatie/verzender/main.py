from microbit import *
import sensoren
import motoren
import communicatie   # radio naar htools.nl/robot, de enige regel die anders is dan ../../main.py

# --- Instellingen ---
MIN_DRAAI_TIJD = 1000 # Minimale draaitijd in ms
MIN_UITLIJN_TIJD = 500 # Minimale uitlijntijd in ms
AFSTAND_VRIJ = 15      # Vrije ruimte vooruit om te stoppen met draaien
AFSTAND_ZIJ = 20       # Vrije ruimte links/rechts om af te slaan
AFSTAND_STOP = 5      # Noodstop-afstand voor obstakels

# --- Statusvariabelen ---
uitvoeren = False
draaien_rechts = False
draaien_links = False
uitlijnen_na_rechts = False
uitlijnen_na_links = False
start_draai_tijd = 0
start_uitlijn_tijd = 0

display.off()
motoren.stoppen()
print('configured for flight')

while True:
    if button_a.was_pressed():
        uitvoeren = True
        print('start')

    if button_b.was_pressed():
        uitvoeren = False
        draaien_rechts = False
        draaien_links = False
        uitlijnen_na_rechts = False
        uitlijnen_na_links = False
        motoren.stoppen()

    if uitvoeren:
        links, rechts = sensoren.meet_lijnsensoren()
        AV = sensoren.afstand_vooruit()

        # 1. Rechtsom draaien (minimaal 250 ms) tot de lijn wordt geraakt
        if draaien_rechts:
            if links == 1 and (AV >= AFSTAND_VRIJ or AV <= 0) and (running_time() - start_draai_tijd >= MIN_DRAAI_TIJD):
                motoren.remmen()
                draaien_rechts = False
                uitlijnen_na_rechts = True
                start_uitlijn_tijd = running_time()
            else:
                motoren.rechts_draaien()

        # 2. Linksom draaien (minimaal 250 ms) tot de lijn wordt geraakt
        elif draaien_links:
            if rechts == 1 and (AV >= AFSTAND_VRIJ or AV <= 0) and (running_time() - start_draai_tijd >= MIN_DRAAI_TIJD):
                motoren.remmen()
                draaien_links = False
                uitlijnen_na_links = True
                start_uitlijn_tijd = running_time()
            else:
                motoren.links_draaien()

        # 3. Rechtzetten na een rechterbocht.
        # De linkersensor raakt bij deze bocht als eerste de lijn.
        elif uitlijnen_na_rechts:
            if (links == 0 and rechts == 0 and
                    running_time() - start_uitlijn_tijd >= MIN_UITLIJN_TIJD):
                motoren.remmen()
                uitlijnen_na_rechts = False
            elif links == 1 and rechts == 0:
                motoren.uitlijnen_links()
            elif links == 0 and rechts == 1:
                motoren.uitlijnen_rechts()
            else:
                motoren.vooruit_langzaam()

        # 4. Rechtzetten na een linkerbocht.
        # De rechtersensor raakt bij deze bocht als eerste de lijn.
        elif uitlijnen_na_links:
            if (links == 0 and rechts == 0 and
                    running_time() - start_uitlijn_tijd >= MIN_UITLIJN_TIJD):
                motoren.remmen()
                uitlijnen_na_links = False
            elif links == 1 and rechts == 0:
                motoren.uitlijnen_links()
            elif links == 0 and rechts == 1:
                motoren.uitlijnen_rechts()
            else:
                motoren.vooruit_langzaam()

        # 5. Kruispunt of bocht voor een muur (met ruis-beveiliging)
        elif (links == 1 and rechts == 1):
            AR = sensoren.afstand_rechts()
            AL = sensoren.afstand_links()
            if AR >= AFSTAND_ZIJ:
                motoren.remmen()
                draaien_rechts = True
                start_draai_tijd = running_time()
                motoren.rechts_draaien()
            elif AL >= AFSTAND_ZIJ:
                motoren.remmen()
                draaien_links = True
                start_draai_tijd = running_time()
                motoren.links_draaien()
            elif 0 < AV <= AFSTAND_STOP:
                motoren.remmen()
            else:
                motoren.vooruit()
        elif AV<= AFSTAND_STOP:
            motoren.remmen()

        # 6. Normaal lijnvolgen
        elif links == 0 and rechts == 0:
            motoren.vooruit()

        elif links == 1 and rechts == 0:
            motoren.links_bijsturen()

        elif links == 0 and rechts == 1:
            motoren.rechts_bijsturen()
