# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this project is

Sahi Daam ("fair price") tells a buyer whether the asking price of a house for sale in Islamabad is fair, too high or low. It scrapes zameen.com listings, cleans them, trains a model that estimates a normal asking price from location, size, bedrooms and bathrooms, and compares a listing with that estimate. It is a learning project, and `README.md` is its detailed diary.

The estimate is of **asking** prices, not final sale prices. Never present it as a valuation.

## Commands

Run everything from the repo root unless noted. The local virtual environment is `venv/` (`venv\Scripts\activate` in PowerShell).

```bash
pip install -r requirements.txt
pip install requests beautifulsoup4          # scraper only, not in requirements.txt

streamlit run app.py                         # web app
python -m unittest skill/test_check_price.py # all tests (they cover the skill only)
python -m unittest skill/test_check_price.py -k test_locations   # one test
python skill/build_model.py                  # retrain and overwrite the skill's model.json

python skill/islamabad-fair-price/scripts/check_price.py --location "F-7/2" --area "1 kanal" --beds 5 --baths 6 --price "36 crore"
```

There is no build step or linter.

## How it fits together

```
Data/raw/main.py  ->  Data/raw/ISB_areas.csv  ->  SDFPD.py  ->  Data/processed/ISB_clean.csv
   (scraper)            (~17,000 rows)           (cleaning)         (~8,400 rows)
                                                     |                    |
                                          models/model.joblib    skill/build_model.py
                                                     |                    |
                                                  app.py       skill/.../scripts/model.json
                                               (Streamlit)                |
                                                                    check_price.py
```

There are **two separate models** trained on the same cleaned data, so they give different estimates for the same house:

| | Web app | Agent skill |
|---|---|---|
| Trained by | end of `SDFPD.py` | `skill/build_model.py` |
| Model | Random Forest pipeline, joblib | Gradient boosting, exported as JSON trees |
| Used by | `app.py` | `check_price.py`, standard library only, offline, Python 3.9+ |
| Average error | about 16%, one 80/20 split | 17.3%, 5-fold with repeated listings removed |

The two error figures come from different tests and are not directly comparable.

`skill/islamabad-fair-price/` is the self-contained folder that gets distributed. `build_model.py` and the tests sit outside it on purpose.

### Rules shared by both models

These are written separately in `SDFPD.py` and `skill/build_model.py`. Change both, then retrain both:

- Price is in **Lakh** (1 Crore = 100, 1 Arab = 10,000). Area is in **Marla** (1 Kanal = 20).
- Models predict `log1p(price)`, so predictions go through `expm1`.
- Locations are grouped to their parent (`D-12/1` becomes `D-12`). Groups with fewer than 30 listings become `Others`.
- Location type is `Sector`, `Society` or `Others`. `B-17` looks like a sector but is deliberately a `Society`.
- More than 15% above or below the estimate means Overpriced or Underpriced. This threshold is also in `app.py` and `check_price.py`. The skill adds `Suspicious` for prices more than 50% below.

`ppm` (price per Marla) is for analysis only. Using it as a feature would leak the target.

`build_model.py` imports `predict` from `check_price.py` and fails if the exported JSON differs from scikit-learn, so changes to prediction code affect both files.

## Things that catch you out

- **Scraper folder:** `main.py` reads and writes `ISB_areas.csv` and `done_areas.txt` in the *current* folder. Run it from `Data/raw/` to resume. Run from the root, it starts again from zero. All 501 areas are already marked as done.
- **Scraper runs on import** and requests 500+ areas. Any status other than 200, 400, 404 or 410 stops the whole run without marking the area as done. A captcha page served with status 200 is not detected: it looks like an empty area and is marked as done.
- **`SDFPD.py` is a cell-by-cell notebook script** (`# %%`). Run in full, it opens many plots and overwrites the cleaned CSV and `models/model.joblib`.
- **Hard-coded rows:** the `bad = [...]` list in `SDFPD.py` holds row numbers of the current raw CSV. Review it after any new scrape.
- **UTF-16 file:** `requirements.txt` is UTF-16. pip reads it, but many text tools don't.

## Data limits

From README section 16: collect no phone numbers, names or seller details, never bypass a block or captcha, and don't redistribute the raw scraped data as a product. The skill ships only the model and per-area summaries.
