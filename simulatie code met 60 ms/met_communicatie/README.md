# simulatie code met 60 ms - met communicatie

Dezelfde wagen als in `../` (main.py, sensoren.py, motoren.py), maar met radio naar https://htools.nl/robot.
De code in `../` blijft zoals hij is.

## verzender (micro:bit in de wagen)
Sleep `verzender/wagen_met_radio.hex` naar de micro:bit, of zet alle vier de bestanden erop:
- `main.py` - gelijk aan `../main.py`, met alleen de regel `import communicatie` erbij (onder `import motoren`)
- `sensoren.py`, `motoren.py` - ongewijzigde kopieen van `../`
- `communicatie.py` - stuurt 5x per seconde de metingen via de radio en luistert naar START/STOP

Knop A = start, knop B = stop, net als zonder radio.

## ontvanger (micro:bit aan de computer)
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
