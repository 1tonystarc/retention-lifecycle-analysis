"""Step 3: customers who fails to make a 2nd purchase within 90 days, and a cohort heatmap.

Run in the same folder as online_retail_II.xlsx, after retention_step2.py
(it reads the new file cohort_retention.csv).
"""
import pandas as pd
import matplotlib.pyplot as plt

df = pd.concat(pd.read_excel("online_retail_II.xlsx", sheet_name=None).values(), ignore_index=True)
df = df.drop_duplicates().dropna(subset=["Customer ID"])
df = df[~df["Invoice"].astype(str).str.startswith("C")]
df = df[(df["Quantity"] > 0) & (df["Price"] > 0)].copy()
df["day"] = df["InvoiceDate"].dt.normalize()
df["value"] = df["Quantity"] * df["Price"]

start, end = df["day"].min(), df["day"].max()
df["first_day"] = df.groupby("Customer ID")["day"].transform("min")

# Features of the FIRST purchase only (known at the time we would intervene)
f = df[df["day"] == df["first_day"]].groupby("Customer ID").agg(
    first_day=("day", "min"), value=("value", "sum"),
    products=("StockCode", "nunique"), country=("Country", "first"))

second = df[df["day"] > df["first_day"]].groupby("Customer ID")["day"].min()
f["repeat_90"] = (second.reindex(f.index) - f["first_day"]).dt.days <= 90

# New customers with a full 90-day window (same rule as step 2)
f = f[(f["first_day"] >= start + pd.offsets.MonthBegin(1)) &
      (f["first_day"] <= end - pd.Timedelta(days=90))].copy()

f["order_value"] = pd.qcut(f["value"].rank(method="first"), 4, labels=["Q1 low", "Q2", "Q3", "Q4 high"])
f["breadth"] = pd.qcut(f["products"].rank(method="first"), 4,
                       labels=["Q1 narrow", "Q2", "Q3", "Q4 wide"])
f["market"] = f["country"].where(f["country"] == "United Kingdom", "Outside UK")
f["joined"] = "Q" + f["first_day"].dt.quarter.astype(str)

print(f"Overall 90-day repeat: {f['repeat_90'].mean():.1%} (n={len(f):,})")
for col in ["order_value", "breadth", "market", "joined"]:
    t = f.groupby(col, observed=True)["repeat_90"].agg(n="size", repeat_90="mean")
    t["repeat_90"] = t["repeat_90"].map("{:.1%}".format)
    print(f"\n--- {col} ---\n{t.to_string()}")

# Cohort heatmap
r = pd.read_csv("cohort_retention.csv", index_col=0).iloc[:, 1:13] * 100
plt.figure(figsize=(11, 9))
plt.imshow(r, cmap="Blues", aspect="auto", vmin=0, vmax=50)
plt.xticks(range(r.shape[1]), r.columns)
plt.yticks(range(len(r)), r.index)
for i in range(len(r)):
    for j in range(r.shape[1]):
        v = r.iat[i, j]
        if pd.notna(v):
            plt.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=7,
                     color="white" if v > 28 else "black")
plt.title("Cohort retention (%)")
plt.xlabel("Months since first purchase")
plt.ylabel("First purchase month")
plt.tight_layout()
plt.savefig("cohort_heatmap.png", dpi=150)
print("\nSaved: cohort_heatmap.png")
