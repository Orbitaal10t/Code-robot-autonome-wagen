from microbit import button_a, button_b, display, running_time
import sensoren
import motoren

DOORRIJTIJD_MS = 200  # Zet op 0 om direct te draaien.
MIN_DRAAITIJD_MS = 550
MAX_DRAAITIJD_MS = 1800
MIN_UITLIJNTIJD_MS = 200
MAX_UITLIJNTIJD_MS = 1500
AFSTAND_VRIJ = 15
AFSTAND_ZIJ = 20
AFSTAND_STOP = 5

uitvoeren = False
kruispunt_gemeten = False
draaien_rechts = False
draaien_links = False
wachten_op_voormeting = False
doorrijden = False
uitlijnen = False
start_fase = 0
start_pauze = None

display.off()
motoren.stoppen()


while True:
    if button_a.was_pressed():
        uitvoeren = True

    if button_b.was_pressed():
        uitvoeren = False
        start_pauze = None
        kruispunt_gemeten = False
        draaien_rechts = False
        draaien_links = False
        wachten_op_voormeting = False
        doorrijden = False
        uitlijnen = False
        motoren.remmen()

    if not uitvoeren:
        continue

    links, rechts = sensoren.meet_lijnsensoren()

    # 1. Stop en meet beide zijkanten één keer op het kruispunt.
    normaal_rijden = not (draaien_rechts or draaien_links or uitlijnen)
    if normaal_rijden and not wachten_op_voormeting:
        if links == 0 or rechts == 0:
            kruispunt_gemeten = False

        if links == 1 and rechts == 1 and not kruispunt_gemeten:
            motoren.remmen()
            afstand_rechts = sensoren.afstand_rechts()
            afstand_links = sensoren.afstand_links()
            kruispunt_gemeten = True

            if afstand_rechts >= AFSTAND_ZIJ:
                draaien_rechts = True
            elif afstand_links >= AFSTAND_ZIJ:
                draaien_links = True

            wachten_op_voormeting = True

    # 2. Blijf staan tot een verse voormeting ruimte geeft.
    if wachten_op_voormeting:
        afstand_vooruit = sensoren.verse_afstand_vooruit()
        if afstand_vooruit is None or afstand_vooruit <= AFSTAND_STOP:
            continue

        wachten_op_voormeting = False
        if not (draaien_rechts or draaien_links):
            motoren.vooruit()
        else:
            start_fase = running_time()
            doorrijden = DOORRIJTIJD_MS > 0
            if doorrijden:
                motoren.vooruit()
            elif draaien_rechts:
                motoren.rechts_draaien()
            else:
                motoren.links_draaien()
        continue

    afstand_vooruit = sensoren.afstand_vooruit()

    # 3. Pauzeer voor de slagboom. De wachttijd telt niet mee.
    if afstand_vooruit <= AFSTAND_STOP:
        if start_pauze is None:
            start_pauze = running_time()
            motoren.remmen()
        continue

    if start_pauze is not None:
        start_fase += running_time() - start_pauze
        start_pauze = None

    verstreken = running_time() - start_fase

    # 4. Rijd eventueel door tot het midden van het kruispunt.
    if doorrijden:
        if verstreken >= DOORRIJTIJD_MS:
            doorrijden = False
            start_fase = running_time()
            if draaien_rechts:
                motoren.rechts_draaien()
            else:
                motoren.links_draaien()
        else:
            motoren.vooruit()

    # 5. Draai rechtsom tot de linksersensor de lijn ziet.
    elif draaien_rechts:
        if verstreken >= MAX_DRAAITIJD_MS:
            motoren.remmen()
            uitvoeren = False
            draaien_rechts = False
        elif (verstreken >= MIN_DRAAITIJD_MS and links == 1 and afstand_vooruit >= AFSTAND_VRIJ):
            motoren.remmen()
            draaien_rechts = False
            uitlijnen = True
            start_fase = running_time()
        else:
            motoren.rechts_draaien()

    # 6. Draai linksom tot de rechtsersensor de lijn ziet.
    elif draaien_links:
        if verstreken >= MAX_DRAAITIJD_MS:
            motoren.remmen()
            uitvoeren = False
            draaien_links = False
        elif (verstreken >= MIN_DRAAITIJD_MS and rechts == 1 and afstand_vooruit >= AFSTAND_VRIJ):
            motoren.remmen()
            draaien_links = False
            uitlijnen = True
            start_fase = running_time()
        else:
            motoren.links_draaien()

    # 7. Zet de robot recht na de draai.
    elif uitlijnen:
        if verstreken >= MAX_UITLIJNTIJD_MS:
            motoren.remmen()
            uitvoeren = False
            uitlijnen = False
        elif links == 0 and rechts == 0 and verstreken >= MIN_UITLIJNTIJD_MS:
            motoren.remmen()
            uitlijnen = False
        elif links == 1 and rechts == 0:
            motoren.uitlijnen_links()
        elif links == 0 and rechts == 1:
            motoren.uitlijnen_rechts()
        else:
            motoren.vooruit_langzaam()

    # 8. Normaal lijnvolgen.
    elif links == 1 and rechts == 0:
        motoren.links_bijsturen()
    elif links == 0 and rechts == 1:
        motoren.rechts_bijsturen()
    else:
        motoren.vooruit()

