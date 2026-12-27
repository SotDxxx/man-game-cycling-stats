# Man-Game Cycling Stats

Statistikside for PCM.daily Man-Game. Siden er statisk og kræver hverken login, server eller AI.

## Sådan virker den
1. `scripts/update.py` finder nye tråde i **kun** disse delfora: 28 (PT/PTHC), 37 (HC/C1) og 124 (C2HC/C2). En tråd, hvis brødkrumme peger et andet sted hen, afvises.
2. `scripts/parse.py` tolker tabellerne med faste regler. Tvivl skrives i `data/state.json` under `problems`.
3. `scripts/check.py` kontrollerer, at samlet tid = forrige samlede tid + etapetid - bonus.
4. `scripts/build.py` laver filerne, som siden læser.

`.github/workflows/update.yml` kører det hele hver nat og udgiver siden. Der er to sekunders pause mellem hvert kald til forummet.

## Indstillinger
- `config.json`: `only_races` begrænser, hvilke løb der hentes (`null` = alle). `season_starts` er første tråd-id i hver sæson, fundet i pausen efter Giro di Lombardia.
- `aliases.json`: ret stavemåder af ryttere, hold og løb (`"forkert": "rigtigt"`).

- `forums` i `config.json`: hvilke af de tre delfora der hentes fra.

## Sæsondata (automatisk)
`scripts/sources.py` kører to gange i døgnet. Den gennemgår annonce-forummet (70) for tråde med kalender, database, pointskala og managere, og forsiden for forummene med løbsprofiler. En fil hentes igen, hvis den er ændret, og afvises, hvis den ser ufuldstændig ud. Loggen ligger i `data/ref/sources.json`.

Hent en ældre sæson: `python scripts/sources.py --season 2025` (eller feltet `season` under Actions).

En ny sæson begynder af sig selv, når der kommer resultater mere end 30 dage efter Giro di Lombardia.

## Regler
- En rytter, der mangler fra en etape og frem, får DNF på de resterende etaper og i det samlede.
- Et løb er PT, når alle PT-hold deltager. Hold fra lavere divisioner er her wildcards.
- En pointtabel udelades, hvis de fleste af dens ryttere ikke kørte løbet (fejl i forumindlægget).

- Point: `scripts/points.py` ud fra `data/ref/points-<sæson>.json`. Wildcards får ikke talt point; de vises med gult.
- Klasse, antal etaper, land og kommende løb: `data/ref/calendar-<sæson>.json`, Gælder kun den ene sæson. PCT GTM bruger HC-skalaen, og CT GTM bruger C2-skalaen. Uden kalender udledes klassen af holdene.

## Hent ældre resultater i etaper
Actions > Opdater resultater > Run workflow, og skriv f.eks. `200` i feltet. Næste kørsel fortsætter, hvor den slap.

`python scripts/update.py --reparse` tolker alle hentede tråde igen efter en rettelse i parseren.

## Kør lokalt
    python scripts/update.py --backfill 30 && python scripts/check.py && python scripts/build.py
    python -m http.server -d site
