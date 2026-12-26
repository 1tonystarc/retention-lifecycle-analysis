"""Step 2-3: clean Online Retail II, size lifecycle stages, build cohort retention.

Needs: pip install pandas openpyxl matplotlib
Put online_retail_II.xlsx in the same folder, then: python retention_step2.py
"""
import pandas as pd
import matplotlib.pyplot as plt

FILE = "online_retail_II.xlsx"

# ---------- Load and clean ----------
df = pd.concat(pd.read_excel(FILE, sheet_name=None).values(), ignore_index=True)
raw = len(df)
df = df.drop_duplicates()  # the two sheets overlap in early Dec 2010
df = df.dropna(subset=["Customer ID"])
df = df[~df["Invoice"].astype(str).str.startswith("C")]  # cancellations
df = df[(df["Quantity"] > 0) & (df["Price"] > 0)]
print(f"Rows: {raw:,} raw -> {len(df):,} clean")

# One row per customer per purchase day (same-day invoices = one visit)
df["day"] = df["InvoiceDate"].dt.normalize()
orders = df[["Customer ID", "day"]].drop_duplicates().sort_values(["Customer ID", "day"])
end = orders["day"].max()
start = orders["day"].min()

# ---------- Numbers that set the stage definitions ----------
orders["gap"] = orders.groupby("Customer ID")["day"].diff().dt.days
print("\nDays between purchases (percentiles):")
print(orders["gap"].quantile([0.25, 0.5, 0.75, 0.9]).round(0).to_string())

first = orders.groupby("Customer ID")["day"].min()
second = orders[orders.groupby("Customer ID").cumcount() == 1].set_index("Customer ID")["day"]
days_to_2nd = (second.reindex(first.index) - first).dt.days

# Drop Dec 2009 buyers: many are existing customers, not new ones
new = first >= (start + pd.offsets.MonthBegin(1))
print("\nShare of new customers with a 2nd purchase within N days:")
for n in (30, 60, 90, 180):
    eligible = new & (first <= end - pd.Timedelta(days=n))  # full window observed
    print(f"  {n:>3} days: {(days_to_2nd[eligible] <= n).mean():.1%}  (n={eligible.sum():,})")

# ---------- Monthly cohort retention ----------
orders["month"] = orders["day"].dt.to_period("M")
orders["cohort"] = orders.groupby("Customer ID")["month"].transform("min")
last_full = end.to_period("M") if end.is_month_end else end.to_period("M") - 1
o = orders[(orders["month"] <= last_full) & (orders["cohort"] > start.to_period("M"))].copy()
o["age"] = (o["month"] - o["cohort"]).apply(lambda x: x.n)

counts = o.groupby(["cohort", "age"])["Customer ID"].nunique().unstack()
# Observed months with no buyers are 0; future months stay blank
for c in counts.index:
    seen = [a for a in counts.columns if a <= (last_full - c).n]
    counts.loc[c, seen] = counts.loc[c, seen].fillna(0)

size = counts[0]
retention = counts.div(size, axis=0)

# Average curve, weighted by cohort size, using only cohorts old enough for each month
curve = pd.Series({a: counts[a].sum() / size[counts[a].notna()].sum() for a in counts.columns})
print("\nAverage retention by month since first purchase:")
print(curve.head(13).map("{:.1%}".format).to_string())

retention.to_csv("cohort_retention.csv")

plt.figure(figsize=(8, 5))
plt.plot(curve.index[:13], curve.values[:13] * 100, marker="o")
plt.title("Average monthly retention (cohorts Jan 2010 onwards)")
plt.xlabel("Months since first purchase")
plt.ylabel("% of cohort purchasing")
plt.ylim(0, 100)
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig("retention_curve.png", dpi=150)
print("\nSaved: cohort_retention.csv, retention_curve.png")
