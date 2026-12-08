# testHarm

## V2 (nieuwe hardware, alles via I2C)
`V2/wagen_V2.hex` (alleen micro:bit **V2**), of zet `main.py`, `motoren.py`, `lijnsensoren.py` en `tof.py` op de micro:bit.
Knop A = kalibreren (eerste keer) en start, knop B = stop. Display: pijl = klaar, K = kalibreren, T = een ToF start niet.

Zet de wagen bij de start met de middelste lijnsensor op de lijn: bij kalibreren draait hij even heen en weer.

| Onderdeel | Aansluiting |
|---|---|
| ADS1115 (0x48) | SCL pin19, SDA pin20, ADDR naar GND |
| TCRT5000 links / midden / rechts (A0) | ADS1115 A0 / A1 / A2, 14 mm hart op hart |
| PCA9548A multiplexer (0x70) | SCL pin19, SDA pin20, A0/A1/A2 naar GND |
| VL53L0X links / voor / rechts (0x29) | multiplexer kanaal 0 / 1 / 2 |
| Motor rechts vooruit / achteruit | pin12 / pin8 |
| Motor links vooruit / achteruit | pin16 / pin0 |

Bij elk kruis (alle drie de lijnsensoren zwart) kiest hij met de rechterhandregel: rechts vrij, anders rechtdoor,
anders links, anders omkeren. Vrij = verder dan `VRIJ_AFSTAND` mm. Draaien stopt als de middelste sensor de nieuwe lijn ziet.

Instellen (bovenin `main.py`): eerst `KP` laag en `BASIS_PROCENT` rustig, dan `KP` omhoog tot hij gaat slingeren en een kwart terug.
ToF-afstanden zijn in mm. `tof.afstand()` geeft `9999` = niets binnen ca. 1,2 m, `-1` = sensor antwoordt niet, `-2` = sensor keurt zijn eigen meting af.
`TOF_MEETTIJD` in `main.py` (50 ms) en in `sensortest/main.py` (200 ms = nauwkeurigste stand): langer meten is nauwkeuriger maar trager.
De offset per sensor (`OFFSET` in `tof.py`) bepaal je met een witte kaart op bekende afstand op htools.nl/testrobot.
Is zwart bij jullie sensoren een lagere waarde dan wit, zet dan `ZWART_IS_HOOG = False` in `lijnsensoren.py`.

Test of de I2C-bus werkt (verwacht `0x48` en `0x70`, en per kanaal `0x29`):
```python
from microbit import *
print("bus:", [hex(a) for a in i2c.scan()])
for kanaal in range(3):
    i2c.write(0x70, bytes([1 << kanaal]))
    print("kanaal", kanaal, [hex(a) for a in i2c.scan()])
```

### Sensortest
`V2/sensortest/sensortest_V2.hex`: stuurt alle sensorwaardes via USB naar [htools.nl/testrobot](https://htools.nl/testrobot), motoren blijven uit.
Daar zie je de I2C-scan, elke lijnsensor en ToF apart, en de lijnpositie met wat de P-regeling zou sturen.

## Oude hardware
Er zijn twee versies:
- `normaal/` - de wagen zonder radio. **Hierin passen we de code aan.**
- `met_communicatie/` - de wagen met radio naar de computer (htools.nl/robot). `verzender/` is een kopie van `normaal/`
  met alleen de regel `import communicatie` in `main.py` erbij. Bijwerken = kopiëren (zie hieronder).

Elke map heeft een `.hex`: sleep die naar de micro:bit (of open hem in python.microbit.org), dan staan alle bestanden er in een keer op.

## normaal (micro:bit in de wagen)
`test_harm.hex`, of zet `main.py`, `sensoren.py` en `motoren.py` op de micro:bit.
Knop A = start, knop B = stop.

### Kruising en achteruit rijden
Ziet de wagen een kruising (beide lijnsensoren) en is rechts (of anders links) vrij (`DRAAI_AFSTAND`), dan:
1. stoppen en `MOMENT_WEGHALEN` ms wachten
2. achteruit (`achteruit_tot_ruimte()` in `main.py`) tot de voorste sensor meer dan `ACHTERUIT_AFSTAND` cm ziet.
   Is er al genoeg ruimte, dan rijdt hij niet achteruit. Hij stopt ook na `MAX_ACHTERUIT_TIJD` ms,
   na `MAX_GEEN_ECHO` keer achter elkaar geen echo (= niets in de buurt), of met knop B
3. weer stoppen, wachten, en dan op de plek draaien tot de lijn terug is (toestand 1)

Snelheid achteruit: `ACHTERUIT_PROCENT` in `motoren.py`.

# met_communicatie

## verzender (micro:bit in de wagen)
`verzender/wagen_met_radio.hex` (alleen micro:bit **V2**), of zet alle vier de bestanden op de micro:bit in de wagen:
- `main.py`, `sensoren.py`, `motoren.py` - kopie van `normaal/`, in `main.py` alleen `import communicatie` erbij
- `communicatie.py` - de radio: metingen, logregels en START/STOP

Samen bijna 18 kB, het bestandssysteem van de micro:bit heeft ongeveer 20 kB. Er is dus weinig ruimte over.

### Bijwerken als `normaal/` verandert
Kopieer `main.py`, `sensoren.py` en `motoren.py` uit `normaal/` naar `verzender/`, zet in `main.py` weer
`import communicatie` onder `import motoren`, en maak een nieuwe .hex (python.microbit.org: bestanden openen, "Save").
`communicatie.py` hoeft niet mee te veranderen, zolang `main.py` de namen `uitvoeren`, `draaien`,
`button_a`/`button_b` en de toestanden bovenin houdt.

### Hoe communicatie.py werkt zonder de andere bestanden te veranderen
- `button_a`/`button_b` in `main.py` worden "slimme knoppen". `main.py` vraagt elke ronde `button_a.was_pressed()`;
  dan leest `communicatie.py` de radio en verstuurt hij een bericht als het tijd is. START/STOP van de website telt
  als knop A/B. Ook tijdens achteruit rijden (die lus vraagt `button_b`) gaan er berichten uit en werkt STOP.
- De functies in `sensoren.py` en `motoren.py` krijgen een "jasje": ze doen hetzelfde, maar onthouden wat ze meten of doen.
- `uitvoeren` en `draaien` leest hij direct uit `main.py`.
- Een radiofout laat de wagen nooit stoppen (try/except).

## ontvanger (micro:bit aan de computer)
**Eén ontvanger voor beide wagens:** `testHarm/met_communicatie/ontvanger/` en `simulatie code met 60 ms/met_communicatie/ontvanger/`
zijn precies gelijk. Flash de ontvanger één keer; wisselen tussen de testHarm-code en de simulatiecode = alleen de hex op de wagen wisselen.
Pas je de ontvanger aan, doe dat dan in beide mappen (of houd groep, kanaal en berichtlengte 128 gelijk in beide `communicatie.py`).

Zet `ontvanger/ontvanger.hex` (of alleen `ontvanger/main.py`) op de tweede micro:bit en laat hem met USB aan de computer zitten.
Open daarna https://htools.nl/robot in Chrome of Edge en klik op "Verbinden".

Met Start en Stop op de website (spatiebalk = stop) start en stop je de wagen op afstand; de ontvanger stuurt dan `CMD,START` of `CMD,STOP` via de radio. Knop A en B blijven werken.

Display van de ontvanger: knipperende stip = berichten van de wagen, kruis = niets ontvangen.

## Pinnen
| Onderdeel | Pin(nen) |
|---|---|
| Lijnsensor links / rechts | pin2 / pin9 |
| Ultrasoon vooruit | trig pin1, echo pin13 |
| Ultrasoon rechts | trig pin3, echo pin14 |
| Ultrasoon links | trig pin4, echo pin15 |
| Motor rechts vooruit / achteruit | pin12 / pin8 |
| Motor links vooruit / achteruit | pin16 / pin0 |

## Radiobericht
Groep 42, kanaal 7 (in `communicatie.py` en `ontvanger/main.py` gelijk houden).

`AW,teller,rijdt,draaien,actie,lijn_links,lijn_rechts,vooruit,rechts,links`

Voorbeeld: `AW,57,1,-,vooruit,0,0,23,-,-`
- afstanden in hele cm, `999` = buiten bereik (verder dan ca. 51 cm), `-` = niet gemeten
- de ontvanger zet de signaalsterkte (dBm) er achteraan

## Logregels
Als de wagen in een andere toestand komt, stuurt hij `AT,<tekst>`; de namen komen uit het commentaar bovenin `main.py`.
Te zien op de website bij "Ruwe berichten", en via USB als de wagen aan de pc zit. Voorbeeld:
```
Gestart via website
4. lijnen volgen
3. kruising -> achteruit tot 9 cm, rechts afslaan (vooruit 6 cm, rechts 30 cm, links -)
1. draaien
1. draaien -> lijn gevonden, klaar met draaien
2. stoppen (vooruit geen echo)
Gestopt met knop B
```
Radio-berichtlengte is 128 (in `communicatie.py` en `ontvanger/main.py`).

