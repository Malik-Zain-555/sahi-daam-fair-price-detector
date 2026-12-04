# %% 1: Getting Data
import pandas as pd
from seaborn.external.husl import m_inv

df = pd.read_csv("./Data/raw/ISB_areas.csv")
df.head()
# %% 2: Data Shape
print(df.shape)
print(df.columns)
# %% 3: Checking Null Values
print("Null Values:", df.isnull().sum())
print("-" * 30)
print("Duplicates: ", df.duplicated().sum())
# %% 4: Fixing Null Values with (Mean)
df["beds"] = df["beds"].fillna(df["beds"].median())
df["baths"] = df["baths"].fillna(df["baths"].median())

df.isnull().sum()
# %% 5: Duplicates Dropped
df = df.drop_duplicates()
df.dtypes
df.head()
# %% 6: Unique

print(df["area"].unique())
print(df["price"].unique())
# %% 7: Total Stuff
print(df["price"].str.findall(r"[a-zA-Z]+").explode().value_counts())
print("-" * 30)
print(df["area"].str.findall(r"[a-zA-Z]+").explode().value_counts())
# %% 8: Price Fixing
import re

price_values = {"lakh": 1, "crore": 100, "arab": 10000}


def price_cal(text):
    matches = re.findall(r"(\d+\.?\d*)\s*(crore|lakh|arab)", str(text).lower())
    return sum(float(count) * price_values[price] for count, price in matches)


df["Price (Lakh)"] = df["price"].apply(price_cal)

# %% 9: Data Updated - (After Price in one cal)

df.head()
# %% 10: Area Fixing

area_values = {"marla": 1, "kanal": 20}


def area_cal(text):
    area_matches = re.findall(r"(\d+\.?\d*)\s*(marla|kanal)", str(text).lower())
    return sum(float(count) * area_values[area] for count, area in area_matches)


df["Area (Marla)"] = df["area"].apply(area_cal)

# %% 11: Data Updated - (After Area in one cal)

df.tail()
# %% 12: Checking 0 Values

print((df["Area (Marla)"] == 0).sum())
print((df["Price (Lakh)"] == 0).sum())

# %% 13:
df[df["Area (Marla)"] == 0][["area", "price", "location"]]
bad = [16881, 16582, 13622, 4374, 4780]
df = df[df["Area (Marla)"] > 0].drop(index=bad)
# %%
print(df[["Price (Lakh)", "Area (Marla)", "beds", "baths"]].describe())
# %%

df["ppm"] = df["Price (Lakh)"] / df["Area (Marla)"]

print(df["ppm"].describe())

cols = ["location", "area", "beds", "price", "ppm"]
print("-" * 50)
print("Head")
print(df.sort_values("ppm").head(10)[cols])
print("-" * 50)
print("Tail")
print(df.sort_values("ppm").tail(10)[cols])
print("-" * 50)
print("Quantile")
print(df["ppm"].quantile([0.01, 0.05, 0.95, 0.99]))
# %%

df = df.drop(columns="ppm").reset_index(drop=True)
df.to_csv("./Data/processed/ISB_clean.csv", index=False, encoding="utf-8")
print(df.shape)

# %% 14: Histogram Plot
import matplotlib.pyplot as plt
import seaborn as sns

plt.figure(figsize=(7, 4))
sns.histplot(data=df, x="Price (Lakh)", kde=True, bins=50)
plt.title("Price (Lakh) Distribution")
plt.show()

# %% 14: Scatter Plot

plt.figure(figsize=(7, 4))
sns.scatterplot(data=df, x="Area (Marla)", y="Price (Lakh)", s=15, alpha=0.3)
plt.title("Area vs Price")
plt.show()
# %% 14: Box Plot

plt.figure(figsize=(7, 4))
sns.boxenplot(data=df, x="beds", y="Price (Lakh)", palette="Set2")
plt.title("Beds vs Baths")
plt.show()
# %% 15: Bar Plot

plt.figure(figsize=(12, 6))
sns.barplot(data=df, x="Area (Marla)", y="Price (Lakh)", errorbar=None, color="teal")
plt.title("Bar Plot")
plt.show()
# %% 16: Heatmap

plt.figure(figsize=(7, 4))
corr_matrix = df[["Price (Lakh)", "Area (Marla)", "beds", "baths"]].corr()
sns.heatmap(corr_matrix, annot=True, cmap="coolwarm", vmin=-1, vmax=1, linewidths=0.5)
plt.title("Numerical Feature Correlations")

# %% 17: New Histogram using Numpy
import numpy as np

new = np.log1p(df["Price (Lakh)"])
plt.figure(figsize=(7, 4))
sns.histplot(new)
plt.xlabel("Log")
# %%
df["ppm"] = df["Price (Lakh)"] / df["Area (Marla)"]
df.head()
# %%
cleaned_df = df.groupby("location", as_index=False).agg(
    Median_Price=("ppm", "median"),
    Max_Price=("ppm", "max"),
    Mean_Price=("ppm", "mean"),
    Min_Price=("ppm", "min"),
    loc_count=("location", "count"),
)

# %%
cleaned_df = cleaned_df[cleaned_df["loc_count"] >= 50]
cleaned_df = cleaned_df.sort_values(by="Median_Price", ascending=False)
print(cleaned_df.shape)
cleaned_df.head(15)

# %%
plt.figure(figsize=(12, 10))
sns.barplot(data=cleaned_df, x="Median_Price", y="location")
plt.title("BarPlot")
plt.show()
# %%
plt.figure(figsize=(8, 6))
sns.barplot(data=df, y="Price (Lakh)", x="beds")
plt.title("Price x Beds")
plt.show()
# %% Nov - 9
df.head()
# %%
df["loc_family"] = df["location"].str.extract(r"([A-Z]-\d+)", expand=False)
df["loc_family"] = df["loc_family"].fillna("others")

# %%
others = df[df["loc_family"] == "others"]
others.head()
# %%
plt.figure(figsize=(14, 10))
sns.barplot(data=df, x="ppm", y="loc_family")
plt.title("Location Families")
plt.show()
# %%
print(df["loc_family"].value_counts())
print(df["loc_family"].unique())
# %%
others.head(15)
# %%
others["location"].value_counts().head(30)
# %%
others[others["location"].str.contains("DHA Defence")]
others[others["location"].str.contains("Bani")]
others[others["location"].str.contains("Top City")]
others[others["location"].str.contains("Jinnah Gardens")]
# %% Location division in parents
parts = df["location"].str.split(",")

df["parent_loc"] = np.where(
    parts.str[1].str.strip() == "Islamabad",
    parts.str[0].str.strip(),
    parts.str[1].str.strip(),
)

# %%
df.head()
# %%
print("Total: ", df["parent_loc"].nunique())
df["parent_loc"].value_counts()
# %%
print(df["parent_loc"].nunique())
counts = df["parent_loc"].value_counts()
print((counts < 30).sum())
print(counts[counts < 30].sum())
print(counts[counts == 1].sum())
# %%
print(df["loc_family"].str.contains("/").sum())
print(df["parent_loc"].str.contains("/").sum())
df[df["parent_loc"].str.contains("/")]
# %%
df["loc_group"] = df["parent_loc"].str.replace(r"/\d+$", "", regex=True)

print(df["loc_group"].str.contains("/").sum())
print(df["loc_group"].nunique())
# %%
counts = df["loc_group"].value_counts()
for t in [20, 30, 50]:
    small = counts[counts < t]
    print(t, len(small), small.sum())
# %%
small_groups = counts[counts < 30].index
small_groups
# %%
small_df = df[df["loc_group"].isin(small_groups)]
# %%
small_df.shape
small_df.head()
# %%
small_df["ppm"].describe()
# %%
plt.figure(figsize=(8, 6))
sns.histplot(data=small_df, x="ppm", kde=True)
plt.show()
# %%
counts = df["loc_group"].value_counts()
df["final_loc"] = np.where(
    df["loc_group"].isin(counts[counts >= 30].index), df["loc_group"], "Others"
)
# %%
df.head()
# %%
df["final_loc"].value_counts()
# %%
conditions = [
    (df["final_loc"].str.contains("others", case=False, na=False)),
    (df["final_loc"].str.contains(r"^[A-Z]-\d+$", na=False)),
]

choices = ["Others", "Sector"]

df["loc_type"] = np.select(conditions, choices, default="Society")

# %%
df["loc_type"].value_counts()
# %%
df[df["loc_type"] == "Sector"].head(2)
# %%
df[df["loc_type"] == "Society"].head(2)
# %%
df[df["loc_type"] == "Others"].head(2)
# %%
print(df["loc_type"].value_counts())
print("-" * 30)
print(df.groupby("loc_type")["ppm"].median())
# %%
plt.figure(figsize=(7, 4))
sns.barplot(data=df, x="loc_type", y="ppm")
plt.xlabel("Location Type")
plt.ylabel("Rater Per Marla")
plt.show()
# %%
df[df["final_loc"].str.contains("B-17")].head(2)
# %%
df.head()
df["final_loc"].value_counts().head()
# %%
df.groupby("final_loc")["loc_type"].value_counts().head()
# %%
df[df["final_loc"].str.contains("Bani Gala")]
df[df["final_loc"].str.contains("Kashmir Highway")]
df[df["final_loc"].str.contains("Kuri Road")].head(2)
# %%
df["loc_type"] = np.where(df["final_loc"] == "B-17", "Society", df["loc_type"])
# %%
print(df["loc_type"].value_counts())
print("-" * 30)
print(df.groupby("loc_type")["ppm"].median())
# %%
print(len(df[df["beds"] == 1]))
df[df["beds"] == 1][["location", "area", "beds", "baths", "Price (Lakh)", "loc_type"]]
# %%
print(len(df[df["beds"] >= 8]))
df[df["beds"] >= 8].head()
# %%
print(df["beds"].value_counts().sort_index())
# %% Model Training
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

features = ["Area (Marla)", "final_loc", "loc_type", "beds", "baths"]
X = df[features]
y = np.log1p(df["Price (Lakh)"])

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)
# %%
pre = ColumnTransformer(
    [('one', OneHotEncoder(handle_unknown="ignore"), ["final_loc","loc_type"])],
    remainder="passthrough"
)

models = {
    "Linear": LinearRegression(),
    "RandomForest": RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1),
}
# %%
for name, m in models.items():
    pipe = Pipeline([('pre',pre),('model',m)])
    pipe.fit(X_train,y_train)
    pred = np.expm1(pipe.predict(X_test))
    actual = np.expm1(y_test)
    mape = np.mean(np.abs(pred - actual) / actual) * 100
    print(name, "| R2:", round(r2_score(actual, pred), 3),
        "| MAE (Lakh):", round(mean_absolute_error(actual,pred)),
        "| MAPE %:", round(mape, 1))
# %%
import pandas as pd

rf = Pipeline([("pre", pre),
               ("model", RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1))])
rf.fit(X_train, y_train)

def check_price(area, beds, baths, final_loc, loc_type, asking):
    row = pd.DataFrame([{"Area (Marla)": area, "final_loc": final_loc,
                         "loc_type": loc_type, "beds": beds, "baths": baths}])
    predicted = np.expm1(rf.predict(row))[0]
    diff = (asking - predicted) / predicted * 100
    if diff > 15:
        label = "Overpriced"
    elif diff < -15:
        label = "Underpriced"
    else:
        label = "Fair"
    return round(predicted), round(diff, 1), label

# %%

samples = X_test.sample(3, random_state=1)

for idx, row in samples.iterrows():
    actual = np.expm1(y_test.loc[idx])
    for asking in [actual, actual * 1.3]:
        predicted, diff, label = check_price(
            row["Area (Marla)"], row["beds"], row["baths"],
            row["final_loc"], row["loc_type"], asking)
        print(row["final_loc"], "|", row["Area (Marla)"], "Marla",
              "| asking:", round(asking), "| predicted:", predicted,
              "|", diff, "%", label)
# %%
import joblib, os

os.makedirs("models", exist_ok=True)
loc_map = df.drop_duplicates("final_loc").set_index("final_loc")["loc_type"].to_dict()
joblib.dump({"model": rf, "loc_map": loc_map}, "models/model.joblib", compress=3)
print(len(loc_map), "locations saved")
