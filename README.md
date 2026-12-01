# Anatomy of a Scudetto

A season simulator for Serie A, and the first piece of a project that asks how a Scudetto is won.
It compares a hierarchical Bayesian model (Baio and Blangiardo, 2010) with Dixon-Coles, two Elo ratings and a naive baseline of historical frequencies.
Each model predicts every round using only the matches played before it. Settings were chosen on 2024/25, the models were measured once on 2025/26, and the 2026/27 forecast was registered before it ran.
So far every model clearly beats the baseline. The 95 % interval of the main model overlaps with that of every other model except the baseline, so on that measure they are tied.
A paired comparison on the same test matches is sharper, and in it Dixon-Coles scores slightly better than the hierarchical model, with an interval that only just excludes zero.

![Ranked probability score of each model with its 95 % interval, test season and validation season](docs/figuras/comparacion_modelos.png)

The figure is drawn by `herramientas/figura_readme.py` from `resultados/prueba/metricas.csv` and `resultados/validacion/metricas.csv`.

**App: [scudetto.streamlit.app](https://scudetto.streamlit.app/)**

This is a personal project by Carlos Manuel Orrego Franco. It began in the Data Science and Machine Learning Workshop at the Universidad Nacional de Colombia, Manizales campus. The project documents in `docs/` are written in Spanish.

## Three pieces

The project has three pieces, and each answers a different question.

| Piece | What it is | Status |
|---|---|---|
| The simulator | Probability of the title, of the Champions League places and of relegation, with its uncertainty | Models built, validated on 2024/25 and measured once on 2025/26. The 2026/27 forecast is registered: the code was fixed in commit `6562028` before it ran, with matches up to 20 September 2026. An update with matches up to 29 November 2026 is kept next to it, in `resultados/corte_2026-11-29/` |
| The guide | Five chapters on Serie A event data | Chapter 1, on how many points it takes, has its notebook in `cuadernos/01_cuantos_puntos_hacen_falta.ipynb` |
| The tracking | Defensive pressure in broadcast tracking data, shaped as an Analytics Cup entry | Three questions answered, with a notebook each in `cuadernos/` and a report in `docs/INFORME_TRACKING.md`. It uses Australian A-League data and says nothing about Serie A |

The full design is in `docs/DISENO.md`, and the simulator specification is in `docs/ESPECIFICACION_SIMULADOR.md`.

## The app

The Streamlit app lives in `app/Inicio.py`, with its pages in `app/paginas/`. It fits no model. It only reads the files in `resultados/`, so every number on screen comes from a committed file. If a result file is missing, its page shows a notice instead of breaking.

## How to reproduce

```bash
conda env create -f entorno.yml                      # fixed versions, checked on macOS arm64
bash herramientas/bajar_datos.sh                     # openfootball data at fixed versions, about 18 MB
conda run -n scudetto python -m pytest -q pruebas    # tests, including the app
conda activate scudetto && streamlit run app/Inicio.py
```

`python -m simulador.datos datos/openfootball_italy` checks the data reader on its own. `python herramientas/figura_readme.py` redraws the figure above. The deployed app uses `requirements.txt` at the root of the repository.

## Data

Match results come from [openfootball/italy](https://github.com/openfootball/italy), released under CC0 1.0. Credit goes to the openfootball project and its contributors. Checked on 28 November 2026 with the reader in this repository:

- Thirteen complete seasons, from 2013/14 to 2025/26, with 380 matches each.
- The 2026/27 season has 50 matches played. The last update of the source is from 21 September 2026.
- The update of the 2026/27 forecast adds 77 later matches, read from the calendar of the Italian Wikipedia article «Serie A 2026-2027» (CC BY-SA 4.0). That small file is stored in `fuentes/`, and `fuentes/README.md` gives the revision and the checks.
- Two matches had their result decided by the sports courts, and they are flagged: Sassuolo against Pescara in 2016/17 and Verona against Roma in 2020/21.

A second reader, `simulador/europa.py`, reads eight sibling openfootball repositories, all CC0 1.0: the other four big leagues plus Austria, Belgium, the Netherlands and Portugal, with their second divisions and cups where the source has them, and the three European cups. `simulador/clubes.py` gives every club one identifier across competitions, built from `openfootball/clubs` and a hand-written table of 34 exceptions. It reads 77,061 matches in 34 competitions, and `resultados/europa/cobertura.csv` says which seasons the source has and which it lacks. No model has been fitted to these data yet. `docs/DATOS_EUROPA.md` has the details.

The data are not stored in this repository. Point deductions are not in the source either, so a table computed from these matches alone can differ from the official one. The deductions, with their sources, are in `simulador/reglas/`, and `docs/REGLAS.md` explains them.

## Tracking data

The tracking piece uses [SkillCorner Open Data](https://github.com/SkillCorner/opendata), released under the MIT license by SkillCorner together with PySport for the Analytics Cup. Credit goes to SkillCorner and PySport. It holds 20 matches of the Australian A-League 2024/25, with tracking taken from the TV broadcast, and SkillCorner's dynamic events. The data are not stored in this repository, and `herramientas/bajar_tracking.sh` downloads them and checks the tracking files against fixed SHA-256 hashes. Pitch control follows Spearman (2018) and the structure of LaurieOnTracking by Friends of Tracking (MIT).

## Licenses

- **Match data.** openfootball/italy and its sibling repositories for other leagues, the European cups and club names, CC0 1.0.
- **Tracking data.** SkillCorner Open Data, MIT, with credit to SkillCorner and PySport.
- **Reference tables.** `pruebas/referencia/tablas_finales_wikipedia.csv` holds final Serie A tables taken from English Wikipedia, with a link to each revision. It is licensed CC BY-SA 4.0, which requires attribution and that derived work be shared under the same license.
- **2026/27 scores after 20 September.** `fuentes/serie_a_2026-27_wikipedia.csv` holds match scores taken from the Italian Wikipedia article «Serie A 2026-2027», with the revision in `fuentes/README.md`. It is licensed CC BY-SA 4.0, on the same terms.
- **This repository.** The license has not been chosen yet.

## Bibliography

`docs/bibliografia.md` lists the texts and data sources that were reviewed, with their permissions. `bibliografia/MANIFIESTO.md` records the twenty open-access texts that were downloaded. The files themselves are not committed, because open access does not imply permission to redistribute.

## Project rules

Only real data. Every number comes from code and is saved to a file. No download from a site before reading its terms of use. Models are selected on the validation season and measured once on the test season.
