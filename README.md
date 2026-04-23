# IOC Collector CLI
### Author: Jakub Glončák

## Funkcionalita
Jednoduchý nástroj na zber indikátorov kompromitácie (IOC) z verejných feedov, ich ukladanie do PostgreSQL databázy a zobrazovanie základných štatistík.

Aplikácia:
- vytvára databázové tabuľky pre zdroje, URL a IP adresy,
- sťahuje IOCs z troch feedov:
  - **OpenPhish** – URL phishing kampaní,
  - **URLhaus** – URL s malvérom z CSV feedu,
  - **AlienVault** – reputation feed IP adries,
- rozlišuje medzi URL a IP adresami a ukladá ich do samostatných tabuliek,
- zobrazuje počty URL a IP adries podľa zdroja,
- umožňuje „vyčistiť“ dáta pre konkrétny zdroj alebo celé IOCs (vrátane `VACUUM ANALYZE`).

## Databázový model

Použitá je PostgreSQL databáza a SQLAlchemy ORM.

Hlavné tabuľky:

- `sources` – zdroje IOC (napr. `OpenPhish`, `URLhaus`, `Alienvault`),
- `urls` – URL indikátory (`URLRecord`), majú `value` a `source_id`,
- `ip_addresses` – IP indikátory (`IPAddress`), majú `value` a `source_id`.

Každý záznam v `urls` a `ip_addresses` odkazuje na `sources.id` cez `source_id`.

## Rozlíšenie URL vs IP

Modul `app.sources.alienvault` stiahne textový feed z AlienVaultu a z každého riadku zoberie prvý token a odreže časť za prvým `#`, takže do ďalšieho spracovania ide už len čistá IP. Následne:

- `classify_ioc(value)` rozhodne, či je hodnota IP adresa alebo URL,
- IP adresy sa ukladajú do tabuľky `ip_addresses`,
- ostatné hodnoty (ak by feed obsahoval URL/domény) by sa ukladali do tabuľky `urls`.

OpenPhish a URLhaus feedy obsahujú URL, tie sa ukladajú priamo do `urls`.

## CLI príkazy

Spúšťanie prebieha ako modul:

```bash
python -m app.main <command>
```

Dostupné príkazy:

### Inicializácia databázy

```bash
python -m app.main init-db
```

- vytvorí potrebné tabuľky v databáze (ak ešte neexistujú).

### Štatistiky

```bash
python -m app.main stats
```

- zobrazí počty URL a IP adries podľa zdrojov, napr.:

```text
Stats per source:
- Alienvault: 609 URL(s), 609 IP address(es)
- OpenPhish: 901 URL(s), 0 IP address(es)
- URLhaus: 26048 URL(s), 0 IP address(es)
```

Po oprave AlienVault parsingu môžu byť URL alebo IP počty podľa reálneho obsahu feedu.

### Fetch OpenPhish

```bash
python -m app.main fetch-openphish
```

- stiahne feed OpenPhish,
- pre každý riadok vytvorí nový záznam v `urls`, ak tam ešte nie je,
- nepíše duplicitné URL (kontroluje sa `value`).

### Fetch URLhaus

```bash
python -m app.main fetch-urlhaus
```

- stiahne URLhaus CSV feed,
- vytvorí nové záznamy v `urls` s priradeným zdrojom `URLhaus`,
- existujúce URL nezdvojuje.

### Fetch AlienVault

```bash
python -m app.main fetch-alienvault
```

- stiahne AlienVault reputation feed,
- z prvého stĺpca každého riadku zoberie hodnotu pred prvým `#` (typicky IP),
- pomocou `classify_ioc()` rozlíši IP vs URL,
- IP ukladá do tabuľky `ip_addresses` so zdrojom `Alienvault`,
- URL (ak by sa v feede nachádzali) by ukladalo do `urls`.

### Purge príkazy (čistenie databázy)

Tieto príkazy mažu dáta z tabuliek `urls` a `ip_addresses` a po mazaní spustia `VACUUM ANALYZE` nad databázou.

Vymazanie dát pre konkrétny zdroj:

```bash
python -m app.main purge-openphish
python -m app.main purge-urlhaus
python -m app.main purge-alienvault
```

- nájdu príslušný záznam v `sources`,
- vymažú všetky URL a IP záznamy, ktoré majú `source_id` daného zdroja,
- spustia `VACUUM ANALYZE` kvôli uprataniu dead tuples a aktualizácii štatistík.

Vymazanie všetkých IOC dát:

```bash
python -m app.main purge-all
```

- vymaže **všetky** záznamy z `urls` a `ip_addresses` bez ohľadu na zdroj,
- následne spustí `VACUUM ANALYZE`.

## Konfigurácia databázy

Pripojenie na PostgreSQL sa konfiguruje cez premenné:

- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `DB_USER`
- `DB_PASSWORD`

V logoch je pri štarte CLI vidieť, aké hodnoty sú použité (pre jednoduchšie debugovanie).

## Typický scenár použitia

1. Vytvoriť tabuľky:

```bash
python -m app.main init-db
```

2. Stiahnuť dáta zo všetkých feedov:

```bash
python -m app.main fetch-openphish
python -m app.main fetch-urlhaus
python -m app.main fetch-alienvault
```

3. Skontrolovať štatistiky:

```bash
python -m app.main stats
```

4. Vyčistiť dáta konkrétneho zdroja (napr. AlienVault) a znovu ich stiahnuť:

```bash
python -m app.main purge-alienvault
python -m app.main fetch-alienvault
python -m app.main stats
```