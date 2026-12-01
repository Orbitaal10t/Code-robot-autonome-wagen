# simulatie code met 60 ms - met communicatie

Dezelfde wagen als in `../` (main.py, sensoren.py, motoren.py), maar met radio naar https://htools.nl/robot.
De code in `../` blijft zoals hij is.

## verzender (micro:bit in de wagen)
Sleep `verzender/wagen_met_radio.hex` naar de micro:bit, of zet alle vier de bestanden erop:
- `main.py` - gelijk aan `../main.py`, met alleen de regel `import communicatie` erbij (onder `import motoren`)
- `sensoren.py`, `motoren.py` - ongewijzigde kopieen van `../`
- `communicatie.py` - stuurt 5x per seconde de metingen via de radio en luistert naar START/STOP

Knop A = start, knop B = stop, net als zonder radio.

`wagen_met_radio.hex` is alleen voor de micro:bit **V2**. De vier bestanden zijn samen ruim 18 kB en
het bestandssysteem van MicroPython heeft ongeveer 20 kB, dus er is weinig ruimte over.

### Hoe communicatie.py werkt zonder de andere bestanden te veranderen
- Knop A en B in `main.py` worden vervangen door "slimme knoppen". `main.py` vraagt elke ronde
  `button_a.was_pressed()`; op dat moment leest `communicatie.py` de radio en verstuurt hij een bericht
  als het tijd is. Een START/STOP van de website telt als een druk op knop A/B.
- De functies in `sensoren.py` en `motoren.py` krijgen een "jasje": ze doen precies hetzelfde als eerst,
  maar onthouden ook wat ze gemeten of gedaan hebben. Nieuwe motorfuncties krijgen er vanzelf een.
- Of de wagen rijdt, draait of uitlijnt, leest hij direct uit `main.py`
  (`uitvoeren`, `draaien_rechts`, `draaien_links`, `uitlijnen_na_rechts`, `uitlijnen_na_links`).
- Een fout in de radio laat de wagen nooit stoppen (try/except).
- Alleen `main.py` start vanzelf op een micro:bit, daarom is die ene regel `import communicatie` nodig.

## ontvanger (micro:bit aan de computer)
**Eén ontvanger voor beide wagens:** `testHarm/met_communicatie/ontvanger/` en `simulatie code met 60 ms/met_communicatie/ontvanger/`
zijn precies gelijk. Flash de ontvanger één keer; wisselen tussen de testHarm-code en de simulatiecode = alleen de hex op de wagen wisselen.
Pas je de ontvanger aan, doe dat dan in beide mappen (of houd groep, kanaal en berichtlengte 128 gelijk in beide `communicatie.py`).

Sleep `ontvanger/ontvanger.hex` naar de tweede micro:bit en laat hem met USB aan de computer zitten.
Open https://htools.nl/robot in Chrome of Edge en klik op "Verbinden".
Start en Stop op de website (spatiebalk = stop) starten en stoppen de wagen op afstand.

Display van de ontvanger: knipperende stip = berichten van de wagen, kruis = niets ontvangen.

## Bijwerken als `../` verandert
Kopieer de nieuwe `main.py`, `sensoren.py` en `motoren.py` naar `verzender/` en zet in `main.py`
weer `import communicatie` onder `import motoren`. Daarna een nieuwe .hex maken
(bijv. in python.microbit.org: bestanden openen en "Save").

## Radiobericht
Groep 42, kanaal 7 (in `verzender/communicatie.py` en `ontvanger/main.py` gelijk houden).

`AW,teller,rijdt,draaien,actie,lijn_links,lijn_rechts,vooruit,rechts,links`

- afstanden in hele cm, `999` = geen echo / buiten bereik, `-` = niet gemeten
- `remmen`, `vooruit_langzaam` en `uitlijnen_links/rechts` worden verstuurd als
  `stoppen`, `vooruit`, `links_bijsturen` en `rechts_bijsturen`, omdat de website alleen die kent
  (lijst `WEBSITE_NAAM` in communicatie.py)
- de ontvanger zet de signaalsterkte (dBm) er achteraan

## Logregels (stappen)
Zodra de wagen in een andere stap van `main.py` komt, stuurt hij een regel `AT,<tekst>`.
De tekst komt uit het commentaar in `main.py` (`# 1. ...` t/m `# 6. ...`, zonder het stuk tussen haakjes),
aangevuld met wat er gebeurde. Te zien op de website onder "Ruwe berichten", en via USB als de wagen aan de pc zit.

```
Gestart via website
6. Normaal lijnvolgen
5. Kruispunt of bocht voor een muur -> rechts afslaan (vooruit 25 cm, rechts 25 cm, links 25 cm)
1. Rechtsom draaien tot de lijn wordt geraakt
1. Rechtsom draaien tot de lijn wordt geraakt -> lijn gevonden, klaar met draaien
3. Rechtzetten na een rechterbocht
Noodstop: obstakel vooruit (geen echo)
Gestopt met knop B
```
Radio-berichtlengte is 128 (in `communicatie.py` en `ontvanger/main.py`), de ontvanger uit testHarm (64) laat deze regels vallen.

## Pinnen (deze code)
| Onderdeel | Pin(nen) |
|---|---|
| Lijnsensor links / rechts | pin1 / pin2 |
| Ultrasoon vooruit | trig pin13, echo pin14 |
| Ultrasoon links | trig pin15, echo pin9 |
| Ultrasoon rechts | trig pin10, echo pin11 |
| Motor rechts vooruit / achteruit | pin12 / pin8 |
| Motor links vooruit / achteruit | pin16 / pin0 |

Let op: de website toont nog de pinnummers van testHarm.
