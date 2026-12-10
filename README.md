# Elektros prietaisų įjungimo planuoklis

Kursinis darbas, Programų sistemų projektavimas. Sistema namų ūkiui su dinaminiu elektros planu apskaičiuoja, kada įjungti prietaisus, kad elektra jiems kainuotų mažiausiai.

- [I dalis: projektavimo dokumentas](docs/1-etapas.md)
- II dalis: veikiantis prototipas (git žyma `pries-4-zonas`)
- [III dalis: architektūros dokumentas](docs/3-etapas-architektura.md)

## Reikalingi įrankiai

| Įrankis | Versija | Kam |
|---|---|---|
| Docker su Docker Compose | Compose v2 arba naujesnis (patikrinta su Docker Compose 5.1.1) | Sistemos paleidimui |
| Python | 3.10 arba naujesnė | Testams |

Konteineriuose naudojami `python:3.12-slim` ir `postgres:17` vaizdai. Bibliotekų versijos surašytos `requirements.txt`: FastAPI 0.162.4, Uvicorn 0.54.0, psycopg 3.3.10, PyJWT 2.15.1, tzdata 2026.6, pytest 9.2.0, httpx2 2.14.0. Išorinių API raktų nereikia.

## Paruošimas

```bash
cp .env.example .env
```

Faile `.env` pakeiskite slaptažodį ir `JWT_SECRET` (bent 32 simboliai).

## Paleidimas

```bash
docker compose up --build
```

Naršyklėje atidarykite `http://127.0.0.1:8000`. Puslapyje prisijungiate, pažymite prietaisus, nurodote jų laiko langus ir spaudžiate „Sudaryti planą“. Visas API užklausas galima vykdyti ir adresu `http://127.0.0.1:8000/docs`: mygtukas **Authorize**, įklijuokite žetoną iš `POST /login`.

Sustabdyti: `Ctrl+C`. Grąžinti pradinius duomenis: `docker compose down`, tada vėl paleidimo komanda.

## Testai

```bash
python3 -m venv .venv
```

```bash
source .venv/bin/activate
```

```bash
pip install -r requirements.txt
```

```bash
pytest
```

Laukiama: 31 passed. Testams duomenų bazės ir Docker nereikia. Windows sistemoje vietoje antros komandos: `.venv\Scripts\activate`.

## Konfigūracija ir pavyzdiniai duomenys

| Kur | Kas |
|---|---|
| `.env` (iš `.env.example`) | `POSTGRES_PASSWORD` duomenų bazei ir `JWT_SECRET` žetonų parašui |
| `compose.yaml` | Perduoda aplinkos kintamuosius konteineriams: `db` gauna `POSTGRES_PASSWORD`, `app` gauna `DATABASE_URL` ir `JWT_SECRET` |
| `config/tariffs.json` | PVM ir ESO persiuntimo kainos pagal zonų planą (planas „Standartinis“, 2026 m., €/kWh su PVM) |
| `db/init.sql` | Lentelės ir pradiniai duomenys: 2 namų ūkiai, 6 prietaisai, 3 naudotojai |
| `data/exchange_prices.json` | Tikros 2026-11-11 Lietuvos zonos biržos kainos iš Elering API, 96 intervalai po 15 min., €/kWh be PVM |

| Namų ūkis | Zonų planas | Marža, €/kWh | Prietaisai (ID) |
|---|---|---|---|
| 1, Sodų g. 5 namas | 2 zonų | 0,01 | Indaplovė (1), Skalbyklė (2), Elektromobilis (3), Boileris (4) |
| 2, Liepų g. 12 butas | 1 zonos | 0,015 | Indaplovė (5), Boileris (6) |

| Naudotojas | Slaptažodis | Namų ūkis | Rolė |
|---|---|---|---|
| `jonas` | `jonas123` | 1 | savininkas (`owner`) |
| `ona` | `ona123` | 1 | narė (`member`) |
| `petras` | `petras123` | 2 | savininkas (`owner`) |

Tai demonstraciniai duomenys. Tikroje sistemoje slaptažodžiai README nerašomi.

## API

| Užklausa | Ką daro | Kas gali |
|---|---|---|
| `POST /login` | Patikrina vardą ir slaptažodį, grąžina žetoną | Visi |
| `GET /appliances` | Grąžina savo namų ūkio prietaisus | Savininkas, narys |
| `POST /plan` | Sudaro įjungimo planą nurodytiems prietaisams ir jų laiko langams | Savininkas, narys |
| `PUT /appliances/{id}` | Pakeičia savo namų ūkio prietaiso profilį | Tik savininkas |
| `PUT /household` | Pakeičia namų ūkio zonų planą (`one_zone`, `two_zones`, `four_zones`) ir maržą | Tik savininkas |

Visoms užklausoms, išskyrus `POST /login`, reikia antraštės `Authorization: Bearer <žetonas>`. Namų ūkis nustatomas tik iš žetono. Laikas be laiko zonos laikomas Lietuvos laiku.

## Demonstravimo žingsniai

Komandos vykdomos kitame terminalo lange, kol sistema veikia. Pirma prisijungiama ir žetonai išsaugomi kintamuosiuose:

```bash
login() { curl -s -X POST http://127.0.0.1:8000/login -H "Content-Type: application/json" -d "{\"username\": \"$1\", \"password\": \"$2\"}" | python3 -c "import sys, json; print(json.load(sys.stdin)['token'])"; }
```

```bash
JONAS=$(login jonas jonas123); ONA=$(login ona ona123); PETRAS=$(login petras petras123)
```

### 1. Pagrindinis scenarijus ir klaida vienoje užklausoje

```bash
curl -s -X POST http://127.0.0.1:8000/plan -H "Authorization: Bearer $JONAS" -H "Content-Type: application/json" -d '[{"appliance_id": 1, "window_start": "2026-11-11T00:00", "window_end": "2026-11-11T02:00"}, {"appliance_id": 3, "window_start": "2026-11-11T01:00", "window_end": "2026-11-11T05:00"}]'
```

Laukiamas rezultatas:

- Indaplovė suplanuota: `Indaplovė 00:30-01:00, 0,35636315 €, sutaupyta 0,0217921 € palyginus su paleidimu 00:00.`
- Elektromobiliui grąžinama klaida, o indaplovė vis tiek suplanuota: `Trukmė viršija langą: reikia 24 intervalų, lange yra 16`

### 2. Kliento nustatymas keičia tik jo rezultatą

Abiejų namų ūkių indaplovių planai prieš pakeitimą:

```bash
curl -s -X POST http://127.0.0.1:8000/plan -H "Authorization: Bearer $JONAS" -H "Content-Type: application/json" -d '[{"appliance_id": 1, "window_start": "2026-11-11T22:30", "window_end": "2026-11-11T23:30"}]'
```

```bash
curl -s -X POST http://127.0.0.1:8000/plan -H "Authorization: Bearer $PETRAS" -H "Content-Type: application/json" -d '[{"appliance_id": 5, "window_start": "2026-11-11T22:30", "window_end": "2026-11-11T23:30"}]'
```

Laukiama: `Indaplovė 23:00-23:30, 0,43921185 €, ...` ir `Indaplovė 22:45-23:30, 0,64118142 €, ...`

Savininkas `jonas` pakeičia savo namų ūkio tarifą į 4 zonų:

```bash
curl -s -X PUT http://127.0.0.1:8000/household -H "Authorization: Bearer $JONAS" -H "Content-Type: application/json" -d '{"tariff_plan": "four_zones", "margin": 0.01}'
```

Pakartojus abi plano užklausas, pirmo namų ūkio rezultatas pasikeičia į `Indaplovė 22:30-23:00, 0,4146791 €, sutaupyta 0 € ...`, o antro lieka `Indaplovė 22:45-23:30, 0,64118142 €, ...`.

### 3. Rolės

Narė `ona` bando pakeisti namų ūkio tarifą. Laukiama: HTTP 403, `{"detail":"Leidžiama tik namų ūkio savininkui"}`.

```bash
curl -s -X PUT http://127.0.0.1:8000/household -H "Authorization: Bearer $ONA" -H "Content-Type: application/json" -d '{"tariff_plan": "one_zone", "margin": 0.01}'
```

Planą ji sudaryti gali: 1 žingsnio užklausa su `$ONA` grąžina tą patį rezultatą kaip su `$JONAS`.

### 4. Klientų duomenų atskyrimas, pakeitus ID

`jonas` bando planuoti ir pakeisti antro namų ūkio indaplovę (ID 5). Abiem atvejais laukiama HTTP 404, `{"detail":"Prietaisas nerastas"}`, o antro namų ūkio prietaisas lieka nepakeistas.

```bash
curl -s -X POST http://127.0.0.1:8000/plan -H "Authorization: Bearer $JONAS" -H "Content-Type: application/json" -d '[{"appliance_id": 5, "window_start": "2026-11-11T22:30", "window_end": "2026-11-11T23:30"}]'
```

```bash
curl -s -X PUT http://127.0.0.1:8000/appliances/5 -H "Authorization: Bearer $JONAS" -H "Content-Type: application/json" -d '{"name": "Svetima", "power_kw": 9, "duration_minutes": 15, "interruptible": false}'
```

```bash
curl -s http://127.0.0.1:8000/appliances -H "Authorization: Bearer $PETRAS"
```

Suklastotas žetonas grąžina HTTP 401:

```bash
curl -s http://127.0.0.1:8000/appliances -H "Authorization: Bearer suklastotas"
```

### 5. Užklausa nepriklauso nuo serverio proceso atminties

```bash
docker compose restart app
```

Po perkrovimo 2 žingsnio užklausa su tuo pačiu `$JONAS` žetonu veikia ir grąžina 4 zonų rezultatą, nes žetonas pasirašytas raktu iš aplinkos, o nustatymai saugomi PostgreSQL.

## Kokybės atributo bandymas (modifikuojamumas)

4 zonų tarifas pridėtas vienu commit tarp žymų `pries-4-zonas` ir `po-4-zonu`. Bandymo pakartojimas (reikia paruoštos Python aplinkos iš skyriaus „Testai“):

```bash
git checkout pries-4-zonas && pytest
```

```bash
git checkout po-4-zonu && pytest
```

```bash
git diff pries-4-zonas po-4-zonu --numstat
```

```bash
git diff pries-4-zonas po-4-zonu -- app/planner.py
```

```bash
git checkout main
```

Laukiama: 19 passed, tada 26 passed. `--numstat` rodo tik pridėtas eilutes (0 ištrintų), o `planner.py` skirtumas tuščias. Sėkmės kriterijus ir rezultatai aprašyti [architektūros dokumente](docs/3-etapas-architektura.md#pagrindinis-kokybės-atributas).

## Kodo struktūra

| Failas | Atsakomybė |
|---|---|
| `app/planner.py` | Planuotojas: parenka pigiausią laiką kiekvienam prietaisui |
| `app/tariffs.py` | `TariffStrategy` ir 1, 2, 4 zonų tarifai: galutinė intervalo kaina |
| `app/intervals.py` | 15 min. intervalų taisyklės |
| `app/messages.py` | Naudotojui rodomi paaiškinimai ir klaidų tekstai |
| `app/models.py` | Planuotojo įvesties ir išvesties duomenys |
| `app/prices.py` | `PriceProvider` ir kainų skaitymas iš failo |
| `app/households.py` | Namų ūkio, prietaiso ir naudotojo duomenys, saugykla atmintyje (testams) |
| `app/database.py` | Saugykla PostgreSQL: visos užklausos su namų ūkio ID |
| `app/auth.py` | Žetono sukūrimas ir patikra |
| `app/api.py` | HTTP sąsaja, prisijungimas, prieigos ir rolių patikra |
| `web/index.html` | Naudotojo sąsaja: vienas puslapis, kuris kviečia API |
| `db/init.sql` | Lentelės ir pradiniai duomenys |
| `Dockerfile`, `compose.yaml` | Paleidimas konteineriuose |

Planuotojas nenaudoja nei HTTP, nei failų, nei duomenų bazės: kainas ir tarifą jis gauna per konstruktorių.

## Skirtumai nuo I etapo plano

Aprašyti [architektūros dokumento skyriuje „Kas pasikeitė nuo I etapo ir kodėl“](docs/3-etapas-architektura.md#kas-pasikeitė-nuo-i-etapo-ir-kodėl).
