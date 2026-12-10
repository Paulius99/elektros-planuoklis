# Architektūros dokumentas

**Projektas** Elektros prietaisų įjungimo planuoklis. Tai SaaS sistema namų ūkiams su dinaminiu elektros planu. Ji parenka pigiausią prietaisų įjungimo laiką ir parodo kainą bei sutaupymą. Kiekvienas namų ūkis yra atskiras klientas su savo prietaisais, naudotojais ir tarifu.

## Projektavimas galutinėje sistemoje

**Naudotojo veiksmas** Namų ūkio savininkas `jonas` pakeičia savo tarifą į 4 zonų (`PUT /household`). Tada sudaro indaplovės (2 kW, 30 min.) planą langui 2026-11-11 22:30–23:30 (`POST /plan`). Su 2 zonų tarifu rezultatas buvo `Indaplovė 23:00-23:30, 0,43921185 €`, su 4 zonų tarifu jis tampa `Indaplovė 22:30-23:00, 0,4146791 €`.

### Sistemos schema

```mermaid
flowchart LR
    N["Naudotojas"] -->|"JWT, prietaiso ID, langas"| A["API ir prieigos patikra"]
    A -->|"household_id iš JWT"| D[("PostgreSQL")]
    D -->|"tarifas, marža, prietaisas"| A
    A -->|"tariff_plan"| T["Tarifas"]
    A -->|"prietaisas, langas"| P["Planuotojas"]
    T -->|"intervalo kaina"| P
    K["Biržos kainos"] -->|"15 min. kainos"| P
    P -->|"laikas, kaina, sutaupymas"| A
    A -->|"JSON planas"| N
```

Prieigos taisyklė taikoma API ir SQL sąlygoje `WHERE household_id`. Laiko parinkimo taisyklė taikoma tarife (zonos kaina) ir planuotojuje (pigiausias blokas).

| Komponentas | Atsakomybė | Vieta kode |
|---|---|---|
| Naudotojas | Prisijungia ir siunčia užklausas | `web/index.html` arba `curl` |
| API ir prieigos patikra | Iš žetono gauna namų ūkį, savininko veiksmams tikrina rolę, kviečia planuotoją | `app/api.py`: `current_household`, `owner_household`, `create_plan`; `app/auth.py` |
| PostgreSQL | Saugo namų ūkius, prietaisus ir naudotojus, grąžina tik to namų ūkio duomenis | `app/database.py`: `PostgresHouseholdRepository`; `db/init.sql` |
| Tarifas | Pagal namų ūkio nustatymą sukuria tarifą ir apskaičiuoja intervalo kainą | `app/tariffs.py`: `create_tariff`, `FourZoneTariff.zone_price` |
| Planuotojas | Parenka pigiausią bloką, apskaičiuoja kainą ir sutaupymą | `app/planner.py`: `Planner.plan` |
| Biržos kainos | Grąžina 15 min. kainas | `app/prices.py`: `FilePriceProvider` |

**Duomenų kelias** (`jonas`, indaplovė, 22:30–23:30):

1. `current_household` iš žetono gauna namų ūkį 1, o iš PostgreSQL paima jo nustatymus: `four_zones`, marža 0,01.
2. Prietaisas 1 ieškomas tik namų ūkio 1 prietaisuose.
3. `FourZoneTariff`: nuo 22:00 visi intervalai yra nakties zonoje (0,06292). Galutinė kaina = (birža + 0,01) × 1,21 + 0,06292.
4. `Planner` pasirenka pigiausią 2 intervalų bloką 22:30–23:00: (0,4293443 + 0,4000139) × 2 kW × 0,25 val. = 0,4146791 €.

**Pasirinkimas ir jo pagrindimas** Tarifai realizuoti per `TariffStrategy` (Strategy šablonas) ir parenkami registru `TARIFF_CLASSES` (`app/tariffs.py`). Planuotojas priklauso tik nuo abstrakcijos (DIP). Todėl kliento nustatymas tėra tekstas `tariff_plan` duomenų bazėje, o naujas tarifas pridedamas nauja klase, nekeičiant planuotojo (OCP). Saugykla gaunama per `Depends(get_repository)`: sistema naudoja PostgreSQL, o testai naudoja saugyklą atmintyje.

**Nedidelis pakeitimas ir testas** Jei vakaro zona prasidėtų 18 val., keisčiau konstantą `EVENING_ZONE_START_HOUR` (`app/tariffs.py`). Testas: antradienį 17:45 turi būti dienos kaina 0,10406, o 18:00 vakaro kaina 0,14641.

Per gynimą paleidžiamas `pytest`: 31 testas, iš jų 19 yra II etapo testai, nepakeisti. Šį sprendimą tikrina `tests/test_four_zone_tariff.py` ir `tests/test_access.py::test_settings_change_only_plans_of_own_household`.

## Pagrindinis kokybės atributas

**Atributas ir įgyvendintas sprendimas** Modifikuojamumas (I etapo dokumento 4 skyrius). ESO keičia zonų planus ir kainas, todėl naują tarifą turi būti galima pridėti nekeičiant planuotojo. Sprendimas: `TariffStrategy`, registras `TARIFF_CLASSES` ir kainos faile `config/tariffs.json`.

**Pakartojamas bandymas** Pridedamas ESO 4 zonų tarifas. Darbo dienomis zonos tokios: rytas 5–7, diena 7–17, vakaras 17–22, naktis 22–5. Savaitgalį yra tik diena 7–22 ir naktis 22–7. Būsena prieš pakeitimą pažymėta žyma `pries-4-zonas`, po pakeitimo žyma `po-4-zonu`. Komandos ir aplinka aprašytos README skyriuje „Kokybės atributo bandymas“.

| Sėkmės kriterijus | Faktinis rezultatas | Išvada |
|---|---|---|
| `planner.py` nepakeistas | `git diff` tuščias | Pasiekta |
| Viena nauja klasė, viena registracijos eilutė ir konfigūracija, esamos eilutės nekeičiamos | `FourZoneTariff`, eilutė `"four_zones"`. `--numstat` kode ir konfigūracijoje: 48 pridėtos, 0 ištrintų | Pasiekta |
| Visi ankstesni testai praeina | Prieš: 19 passed, po: 26 passed | Pasiekta |
| I etapo ribinis scenarijus | Pasirinkta 22:00, kaina 0,03388 € | Pasiekta |

Prielaida: 4 zonų laikai skaičiuojami skaitiklio laiku (UTC+2), kaip ir 2 zonų, nes ESO vasaros laiko 4 zonų planui neaprašo.

## SaaS veikimas ir paleidimas

**Prisijungimas ir klientų izoliacija** Namų ūkio ID imamas tik iš pasirašyto žetono (`app/api.py`: `current_household`). Kiekviena prietaiso užklausa turi sąlygą `WHERE household_id = %s` (`app/database.py`). Kai `jonas` nurodė kito namų ūkio prietaiso ID 5, `POST /plan` ir `PUT /appliances/5` grąžino 404, o įrašas nepasikeitė. Suklastotas žetonas grąžina 401. Testai yra `tests/test_access.py`.

**Rolės** `PUT /household`, rolę tikrina `owner_household` (`app/api.py`). Savininkas `jonas` gauna 200, narė `ona` gauna 403. Planą sudaryti gali abi rolės.

**Kliento konfigūracija** Nustatymai yra `households.tariff_plan` ir `margin`. Pirmam namų ūkiui pakeitus `two_zones` į `four_zones`, jo indaplovės planas pasikeitė iš 0,43921185 € į 0,4146791 €. Antro namų ūkio (`petras`) planas liko 0,64118142 €. Testas: `test_settings_change_only_plans_of_own_household`.

**API užklausa** `POST /plan`: naudotojas nustatomas iš žetono, kurio parašas tikrinamas raktu `JWT_SECRET`. Nustatymai ir prietaisai kiekvieną kartą skaitomi iš PostgreSQL, kainos iš failo konteinerio vaizde. Procesas nesaugo nei sesijų, nei duomenų, todėl užklausą gali aptarnauti bet kuris procesas. Patikrinta: po `docker compose restart app` senas žetonas veikė.

**Vietinis paleidimas** Paruošimas: `cp .env.example .env`. Paleidimas: `docker compose up --build` (README). `compose.yaml` perduoda `POSTGRES_PASSWORD` konteineriui `db`, o `DATABASE_URL` ir `JWT_SECRET` konteineriui `app`, kuris juos skaito per `os.environ`.

## Architektūros dokumentas ir AI

### Kas pasikeitė nuo I etapo ir kodėl

**Pradinis projektas** [I etapo dokumentas](1-etapas.md).

| I etapo planas | Galutinis sprendimas | Priežastis ir pasekmė |
|---|---|---|
| TypeScript, Express, Jest | Python, FastAPI, pytest | `zoneinfo` ir `Decimal` yra standartinėje bibliotekoje, todėl kodo mažiau. Projektavimo sprendimai nepasikeitė |
| Kainos iš Elering API | Kainos iš failo (tikros 2026-11-11 Elering kainos) | Tai nėra III etapo kriterijus. `PriceProvider` sąsaja leidžia tiekėją pridėti vėliau. Kol kas planuojama tik šiai parai |
| Savininkas prideda prietaisus ir narius | Naudotojai ir prietaisai paruošti `db/init.sql`. Savininkas keičia tarifą, maržą ir prietaisus | Rolėms ir izoliacijai parodyti savitarnos nereikia |
| 4 zonų tarifas vėliau, PostgreSQL, JWT su ID ir role | Įgyvendinta kaip planuota | Pasiteisino: 4 zonų tarifas pridėtas nekeičiant esamo kodo |

### AI panaudojimas

AI (Claude Code) naudojau kaip pagalbinį įrankį: pagal mano sprendimus ir nurodymus jis padėjo įgyvendinti dalį kodo, testų ir dokumentų. Projekto idėją, apimtį, taisykles ir architektūrą nustačiau aš, rinkausi iš pasiūlytų variantų ir atmečiau tuos, kurių nereikėjo III etapo reikalavimams (pvz., ORM, papildomas bibliotekas, Elering integraciją). Rezultatą tikrinau automatiniais testais, ranka perskaičiuotomis sumomis ir README žingsniais veikiančioje sistemoje.

**AI kaip sistemos funkcija** Netaikoma.
