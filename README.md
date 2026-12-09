# Forsinkelser i kollektivtrafikken

Forutsier forsinkelser i kollektivtrafikken i Oslo ut fra sanntidsdata fra Entur. Prosjektet henter data fra Enturs API, renser og strukturerer dem med SQL i PostgreSQL og trener en ML-modell som estimerer forsinkelsen ved neste stopp for Ruters linjer.

## Hvorfor

Forsinkelser rammer mange hver dag, og dataene er åpne. Jeg ville bygge hele kjeden selv: innhenting fra kildesystemet, rensing, lagring, modell og automatisk testing.

## Arkitektur

```
Entur API (GTFS-RT, trip updates)
        │  Python: innhenting hvert minutt
        ▼
Rådata (PostgreSQL, tabell transit_delay)
        │  SQL: filtrering, deduplisering, siste måling per stopp
        ▼
Renset data (view target)
        │  Python: eksport til Parquet, trening og evaluering (LightGBM)
        ▼
Modell og prediksjoner
```

- **Innhenting:** `src/fetch_data.py` henter trip updates fra Entur hvert minutt, filtrerer på Ruter (`RUT:`) og lagrer én rad per tur og stopp i PostgreSQL.
- **Rensing:** `sql/` inneholder tabelldefinisjon, indekser og viewen `target`, som gir én rad per tur, driftsdøgn og stopp med siste kjente forsinkelse.
- **Eksport:** `src/export_data.py` leser `target`, setter riktige datatyper, sjekker dataene og lagrer dem som `data/target.parquet`.
- **Modell:** Under arbeid. Plan: LightGBM trent på forsinkelse ved forrige stopp, linje, stopp, plass i rekken og ukedag, sammenlignet med en baseline der forsinkelsen ved neste stopp er lik forsinkelsen ved forrige. Evalueres med MAE på dager modellen ikke har sett.

## Datarensing

Rådataene inneholder mye som ikke er faktiske forsinkelser. Dette fjernes i `target`:

- **Gjentatte målinger.** Hver innhenting gir en ny verdi for alle gjenværende stopp på turen. For stopp turen ikke har nådd, er verdien Enturs prognose. Bare siste måling per tur, dato og stopp beholdes (`DISTINCT ON` sortert på `fetched_at`).
- **Ekstremverdier.** Noen få rader hadde urealistiske verdier, blant annet −1 683 114 601 sekunder og over 12 timer. Bare forsinkelser mellom −600 og 3600 sekunder (10 minutter tidlig til 1 time forsinket) beholdes. 99 % av målingene ligger under ca. 5 minutter, så grensene fjerner bare feil.
- **Plassholdere for kommende dager.** Feeden inneholder turer for de neste dagene, alle med status `SCHEDULED` og 0 i forsinkelse. Bare ferdigkjørte driftsdøgn (`start_date` før dagens dato) brukes.
- **Manglende verdier.** I protobuf blir et felt som ikke er satt lest som 0. Innhentingen sjekker om feltet finnes, så manglende forsinkelse lagres som `NULL` og ikke som en falsk 0.
- **Innstilte turer og stopp som hoppes over** (`CANCELED`, `SKIPPED`) tas ikke med.

## CI/CD

Planlagt med GitHub Actions:

- tester med pytest ved hver push
- planlagt retrening, der ny modell bare tas i bruk hvis den slår forrige versjon

## Kjør lokalt

Krever Python 3 og PostgreSQL.

```bash
git clone <repo-url>
cd transit-delay
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
python -m pip install -r requirements.txt
```

Kopier `.env.example` til `.env` og fyll inn tilkoblingen til databasen. Opprett tabeller og view ved å kjøre filene i `sql/` i nummerert rekkefølge, for eksempel i pgAdmin.

```bash
python src/fetch_data.py     # henter data hvert minutt, stopp med Ctrl+C
python src/export_data.py    # lagrer renset data til data/target.parquet
```

## Status

Under arbeid.

- [x] Innhenting fra Entur API (Python)
- [x] Rensing i SQL
- [ ] ML-modell
- [ ] CI/CD

## Data og lisens

Inneholder data under Norsk lisens for offentlige data (NLOD) tilgjengeliggjort av Entur.
