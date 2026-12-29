"""Train the skill's model and export it as plain JSON (no pickle).

Run from the repo root:  python skill/build_model.py
Needs pandas and scikit-learn. The exported skill needs neither.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import KFold, cross_val_predict

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "skill" / "islamabad-fair-price" / "scripts" / "model.json"
PRICE, AREA = "Price (Lakh)", "Area (Marla)"
MIN_LISTINGS = 30  # smaller groups go to "Others", as in SDFPD.py
MIN_FOR_OWN_BAND = 100  # below this, a location borrows its type's error band

df = pd.read_csv(ROOT / "Data" / "processed" / "ISB_clean.csv")

# Same location grouping as SDFPD.py
parts = df["location"].str.split(",")
first, second = parts.str[0].str.strip(), parts.str[1].str.strip()
group = first.where(second == "Islamabad", second).str.replace(r"/\d+$", "", regex=True)
counts = group.value_counts()
df["loc"] = group.where(group.map(counts) >= MIN_LISTINGS, "Others")
df["type"] = np.select(
    [df["loc"] == "Others", df["loc"].str.contains(r"^[A-Z]-\d+$") & (df["loc"] != "B-17")],
    ["Others", "Sector"], default="Society")

# Names people may type -> location group. Ambiguous names are dropped.
names = pd.concat([pd.DataFrame({"name": first, "loc": df["loc"]}),
                   pd.DataFrame({"name": group, "loc": df["loc"]})])
names["name"] = names["name"].str.lower()
names = names[names["name"] != "islamabad"].drop_duplicates()
names = names[~names["name"].duplicated(keep=False)]
aliases = dict(sorted(zip(names["name"], names["loc"])))

# Repeated listings would leak between the training and test folds
df = df.drop_duplicates([AREA, "loc", "beds", "baths", PRICE]).reset_index(drop=True)

locs = sorted(df["loc"].unique())
types = ["Others", "Sector", "Society"]
X = np.column_stack([df[AREA], df["beds"], df["baths"]]
                    + [df["loc"] == name for name in locs]
                    + [df["type"] == name for name in types]).astype(float)
y = np.log1p(df[PRICE]).to_numpy()


def new_model():
    return GradientBoostingRegressor(
        n_estimators=300, max_depth=5, learning_rate=0.08, subsample=0.7,
        min_samples_leaf=10, loss="huber", random_state=0)


# Honest error: every listing is predicted by a model that never saw it
oof = cross_val_predict(new_model(), X, y, cv=KFold(5, shuffle=True, random_state=0), n_jobs=-1)
predicted = np.expm1(oof)
df["ratio"] = df[PRICE] / predicted  # asking / predicted
df["error"] = (predicted - df[PRICE]).abs() / df[PRICE] * 100


def band(rows):
    """Range holding the middle 80% of real asking prices."""
    return [round(float(q), 3) for q in rows["ratio"].quantile([0.1, 0.9])]


type_band = {name: band(rows) for name, rows in df.groupby("type")}
locations = {}
for name, rows in df.groupby("loc"):
    kind = rows["type"].iloc[0]
    locations[name] = {
        "type": kind,
        "listings": len(rows),
        "band": band(rows) if len(rows) >= MIN_FOR_OWN_BAND else type_band[kind],
        "area": [round(float(q), 1) for q in rows[AREA].quantile([0.01, 0.99])],
        "median_lakh_per_marla": round(float((rows[PRICE] / rows[AREA]).median()), 1),
    }

model = new_model().fit(X, y)
trees = []
for est in model.estimators_[:, 0]:
    t = est.tree_
    # Leaf: a number. Split: [feature, threshold, left, right]
    trees.append([round(float(t.value[i][0][0]), 5) if t.children_left[i] == -1
                  else [int(t.feature[i]), float(t.threshold[i]),
                        int(t.children_left[i]), int(t.children_right[i])]
                  for i in range(t.node_count)])

bundle = {
    "base": float(model.init_.predict(X[:1])[0]),
    "learning_rate": model.learning_rate,
    "features": ["area", "beds", "baths"] + [f"loc:{n}" for n in locs] + [f"type:{n}" for n in types],
    "metrics": {
        "listings": len(df),
        "mean_error_pct": round(float(df["error"].mean()), 1),
        "median_error_pct": round(float(df["error"].median()), 1),
    },
    "locations": locations,
    "aliases": aliases,
    "trees": trees,
}
OUT.write_text(json.dumps(bundle, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")

# The JSON must give the same answers as scikit-learn
sys.path.insert(0, str(OUT.parent))
from check_price import load_model, predict  # noqa: E402

loaded = load_model()
exported = np.array([predict(loaded, r[AREA], r["beds"], r["baths"], r["loc"])
                     for _, r in df.iterrows()])
gap = np.max(np.abs(exported / np.expm1(model.predict(X)) - 1))
assert gap < 0.001, f"Exported model differs from scikit-learn by {gap:.2%}"
print(bundle["metrics"], f"| {OUT.stat().st_size / 1e6:.1f} MB | max export gap {gap:.4%}")
