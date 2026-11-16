# Elektros prietaisų įjungimo planuoklis

Kursinis darbas, Programų sistemų projektavimas. Sistema namų ūkiui su dinaminiu elektros planu apskaičiuoja, kada įjungti prietaisus, kad elektra jiems kainuotų mažiausiai.

- [I dalis: projektavimo dokumentas](docs/1-etapas.md)
- II dalis: veikiantis prototipas (šis README)

## Reikalingi įrankiai

| Įrankis | Versija |
|---|---|
| Python | 3.10 arba naujesnė |
| FastAPI | 0.162.4 |
| Uvicorn | 0.54.0 |
| pytest | 9.2.0 |
| tzdata | 2026.6 |

Bibliotekų versijos surašytos `requirements.txt`. API raktų nereikia.

## Paruošimas

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

Windows sistemoje vietoje antros komandos: `.venv\Scripts\activate`.

## Paleidimas

```bash
uvicorn app.api:app
```

Naršyklėje atidarykite `http://127.0.0.1:8000`. Puslapyje pasirenkate namų ūkį, pažymite prietaisus, nurodote jų laiko langus ir spaudžiate „Sudaryti planą“. Visas API užklausas taip pat galima vykdyti adresu `http://127.0.0.1:8000/docs`.

## Testai

```bash
pytest
```

## Konfigūracija ir pavyzdiniai duomenys

| Failas | Kas jame |
|---|---|
| `config/tariffs.json` | PVM ir ESO persiuntimo kainos pagal zonų planą (planas „Standartinis“, 2026 m., €/kWh su PVM) |
| `data/households.json` | Du paruošti namų ūkiai ir jų prietaisai |
| `data/exchange_prices.json` | Tikros 2026-11-11 Lietuvos zonos biržos kainos iš Elering API, 96 intervalai po 15 min., €/kWh be PVM, intervalo pradžia UTC laiku |

| Namų ūkis | Zonų planas | Marža, €/kWh | Prietaisai (ID) |
|---|---|---|---|
| 1, Sodų g. 5 namas | 2 zonų | 0,01 | Indaplovė (1), Skalbyklė (2), Elektromobilis (3), Boileris (4) |
| 2, Liepų g. 12 butas | 1 zonos | 0,015 | Indaplovė (5), Boileris (6) |

Namų ūkis nurodomas užklausos antrašte `X-Household-Id`. Prisijungimas ir rolės numatyti III etape.

## API

| Užklausa | Ką daro |
|---|---|
| `GET /appliances` | Grąžina namų ūkio prietaisus |
| `PUT /appliances/{id}` | Pakeičia namų ūkio prietaiso profilį |
| `POST /plan` | Sudaro įjungimo planą nurodytiems prietaisams ir jų laiko langams |

Laikas be laiko zonos laikomas Lietuvos laiku.

## Demonstravimo žingsniai

Žingsnius galima atlikti puslapyje `http://127.0.0.1:8000` arba toliau pateiktomis komandomis.

| Žingsnis | Puslapyje |
|---|---|
| 1 | Namų ūkis 1, pažymėti Indaplovę (00:00–02:00) ir Elektromobilį (01:00–05:00) |
| 2 | Namų ūkis 1, pažymėti Indaplovę (22:30–23:30) |
| 3 | Namų ūkis 1, pažymėti Boilerį (02:00–04:00) |
| 4 | Namų ūkis 2: matomi tik jo prietaisai. Bandymas gauti ar pakeisti svetimą prietaisą rodomas toliau pateiktomis komandomis arba per `/docs` |

### 1. Pagrindinis scenarijus ir klaida vienoje užklausoje

```bash
curl -s -X POST http://127.0.0.1:8000/plan -H "X-Household-Id: 1" -H "Content-Type: application/json" -d '[{"appliance_id": 1, "window_start": "2026-11-11T00:00", "window_end": "2026-11-11T02:00"}, {"appliance_id": 3, "window_start": "2026-11-11T01:00", "window_end": "2026-11-11T05:00"}]'
```

Laukiamas rezultatas:

- Indaplovė suplanuota: `Indaplovė 00:30-01:00, 0,35636315 €, sutaupyta 0,0217921 € palyginus su paleidimu 00:00.`
- Elektromobiliui grąžinama klaida, o indaplovė vis tiek suplanuota: `Trukmė viršija langą: reikia 24 intervalų, lange yra 16`

### 2. Ribinis atvejis: ESO zona pakeičia sprendimą

```bash
curl -s -X POST http://127.0.0.1:8000/plan -H "X-Household-Id: 1" -H "Content-Type: application/json" -d '[{"appliance_id": 1, "window_start": "2026-11-11T22:30", "window_end": "2026-11-11T23:30"}]'
```

Pagal vien biržos kainas pigiausia pradėti 22:30, bet 23:00 prasideda naktinė zona, todėl laukiamas rezultatas: `Indaplovė 23:00-23:30, 0,43921185 €, sutaupyta 0,04201725 € palyginus su paleidimu 22:30.`

### 3. Pertraukiamas prietaisas

```bash
curl -s -X POST http://127.0.0.1:8000/plan -H "X-Household-Id: 1" -H "Content-Type: application/json" -d '[{"appliance_id": 4, "window_start": "2026-11-11T02:00", "window_end": "2026-11-11T04:00"}]'
```

Laukiamas rezultatas: `Boileris 02:45-03:00, 03:30-04:00, 0,81705855 €, sutaupyta 0,0379698 € palyginus su paleidimu 02:00.`

### 4. Klientų duomenų atskyrimas

Kiekvienas namų ūkis mato tik savo prietaisus:

```bash
curl -s http://127.0.0.1:8000/appliances -H "X-Household-Id: 1"
```

```bash
curl -s http://127.0.0.1:8000/appliances -H "X-Household-Id: 2"
```

Antras namų ūkis bando planuoti pirmo namų ūkio indaplovę (ID 1). Laukiamas atsakymas: HTTP 404, `{"detail":"Prietaisas nerastas"}`.

```bash
curl -s -X POST http://127.0.0.1:8000/plan -H "X-Household-Id: 2" -H "Content-Type: application/json" -d '[{"appliance_id": 1, "window_start": "2026-11-11T00:00", "window_end": "2026-11-11T02:00"}]'
```

Antras namų ūkis bando pakeisti pirmo namų ūkio indaplovę. Laukiamas atsakymas: HTTP 404, o pirmo namų ūkio prietaisas lieka nepakeistas.

```bash
curl -s -X PUT http://127.0.0.1:8000/appliances/1 -H "X-Household-Id: 2" -H "Content-Type: application/json" -d '{"name": "Svetima", "power_kw": 9, "duration_minutes": 15, "interruptible": false}'
```

## Kodo struktūra

| Failas | Atsakomybė |
|---|---|
| `app/planner.py` | Planuotojas: parenka pigiausią laiką kiekvienam prietaisui |
| `app/tariffs.py` | `TariffStrategy` ir 1 bei 2 zonų tarifai: galutinė intervalo kaina |
| `app/intervals.py` | 15 min. intervalų taisyklės |
| `app/messages.py` | Naudotojui rodomi paaiškinimai ir klaidų tekstai |
| `app/models.py` | Planuotojo įvesties ir išvesties duomenys |
| `app/prices.py` | `PriceProvider` ir kainų skaitymas iš failo |
| `app/households.py` | Namų ūkiai, prietaisai ir jų atskyrimas |
| `app/api.py` | HTTP sąsaja |
| `web/index.html` | Naudotojo sąsaja: vienas puslapis, kuris kviečia API |

Planuotojas nenaudoja nei HTTP, nei failų: kainas ir tarifą jis gauna per konstruktorių.

## Skirtumai nuo I etapo plano

- I etape planavau TypeScript, bet parašiau Python, nes norėjau kuo paprastesnio kodo. Laiko zonos (`zoneinfo`) ir tikslūs skaičiai pinigams (`Decimal`) yra standartinėje bibliotekoje, papildomų paketų nereikėjo.
- Kol kas duomenys laikomi atmintyje, todėl perkrovus serverį pakeitimai dingsta. PostgreSQL bus III etape.
- Biržos kainos imamos iš failo. III etape jas imsiu tiesiai iš Elering, tam pakaks naujos `PriceProvider` klasės.
- I etapo ribinis scenarijus buvo su 4 zonų planu, bet prototipe yra tik 1 ir 2 zonų tarifai. Todėl tą patį atvejį (zona pakeičia sprendimą) tikrinu ties 2 zonų plano 23:00 riba. 4 zonų tarifą pridėsiu III etape, nekeisdamas planuotojo.