"""Step 4: arrival volume, revenue scenario, significance check, Power BI exports.

Run in the same folder as online_retail_II.xlsx: python retention_step4.py
"""
from statistics import NormalDist
import pandas as pd

df = pd.concat(pd.read_excel("online_retail_II.xlsx", sheet_name=None).values(), ignore_index=True)
df = df.drop_duplicates().dropna(subset=["Customer ID"])
df = df[~df["Invoice"].astype(str).str.startswith("C")]
df = df[(df["Quantity"] > 0) & (df["Price"] > 0)].copy()
df["day"] = df["InvoiceDate"].dt.normalize()
df["value"] = df["Quantity"] * df["Price"]
start, end = df["day"].min(), df["day"].max()
cutoff_new = start + pd.offsets.MonthBegin(1)

# One row per customer per purchase day
days = df.groupby(["Customer ID", "day"]).agg(
    value=("value", "sum"), products=("StockCode", "nunique"),
    country=("Country", "first")).reset_index()
days["n"] = days.groupby("Customer ID").cumcount()

c = days[days["n"] == 0].set_index("Customer ID").rename(columns={"day": "first_day"})
second = days[days["n"] == 1].set_index("Customer ID")
c["gap_2nd"] = (second["day"].reindex(c.index) - c["first_day"]).dt.days
c["second_value"] = second["value"].reindex(c.index)
c["purchase_days"] = days.groupby("Customer ID").size()
c["last_day"] = days.groupby("Customer ID")["day"].max()
c["first_observed"] = c["first_day"] >= cutoff_new
c["full_window"] = c["first_observed"] & (c["first_day"] <= end - pd.Timedelta(days=90))
c["repeat_90"] = (c["gap_2nd"] <= 90).astype(int)

# ---------- 1. Arrival volume (supports the test duration) ----------
arrivals = c[c["first_observed"]].groupby(c["first_day"].dt.to_period("M")).size()
arrivals = arrivals[arrivals.index < end.to_period("M")]  # drop part month
last12 = arrivals.tail(12)
print("First-observed customers per month:")
print(arrivals.to_string())
print(f"\nLast 12 full months: mean {last12.mean():.0f}, median {last12.median():.0f}, "
      f"min {last12.min()}, max {last12.max()}")
print(f"Months to enrol 1,582 at the mean: {1582 / last12.mean():.1f}")

# ---------- 2. Low vs high first-order value: gap and 95% CI ----------
f = c[c["full_window"]].copy()
f["quartile"] = pd.qcut(f["value"].rank(method="first"), 4, labels=["Q1", "Q2", "Q3", "Q4"])
lo, hi = f[f["quartile"] == "Q1"]["repeat_90"], f[f["quartile"] == "Q4"]["repeat_90"]
diff = hi.mean() - lo.mean()
se = (hi.mean() * (1 - hi.mean()) / len(hi) + lo.mean() * (1 - lo.mean()) / len(lo)) ** 0.5
z = NormalDist().inv_cdf(0.975)
print(f"\nQ4 - Q1 repeat gap: {diff:.1%} (95% CI {diff - z*se:.1%} to {diff + z*se:.1%})")
print(f"Median first-order value (segment split): {f['value'].median():,.0f} GBP")

# ---------- 3. Revenue scenario (not actual impact) ----------
rep = f[f["repeat_90"] == 1]["second_value"]
yearly = last12.sum()
print(f"\nSecond-purchase-day value: median {rep.median():,.0f}, mean {rep.mean():,.0f} GBP")
print(f"Scenario on {yearly:,} first-observed customers a year:")
for lift in (0.03, 0.05, 0.07):
    extra = yearly * lift
    print(f"  +{lift*100:.0f} pts: {extra:,.0f} extra repeaters, "
          f"{extra * rep.median():,.0f} GBP (median) to {extra * rep.mean():,.0f} GBP (mean)")

# ---------- 4. Power BI exports ----------
since = (end - c["last_day"]).dt.days
c["stage"] = "Habitual"
c.loc[c["purchase_days"] == 2, "stage"] = "Habit forming"
c.loc[since >= 70, "stage"] = "At risk"
c.loc[c["purchase_days"] == 1, "stage"] = "Lapsed one-time"
c.loc[(c["purchase_days"] == 1) & (since <= 90), "stage"] = "Onboarding"
c.loc[since >= 180, "stage"] = "Dormant"

c["value_segment"] = (c["value"] > f["value"].median()).map({True: "Upper half", False: "Lower half"})
c["value_quartile"] = f["quartile"].reindex(c.index)
c["market"] = c["country"].where(c["country"] == "United Kingdom", "Outside UK")
c["join_quarter"] = "Q" + c["first_day"].dt.quarter.astype(str)
c["cohort"] = c["first_day"].dt.strftime("%Y-%m")
c.reset_index()[["Customer ID", "first_day", "cohort", "first_observed", "full_window", "repeat_90",
                 "value", "products", "value_segment", "value_quartile", "market", "join_quarter",
                 "purchase_days", "stage"]].to_csv("pbi_customers.csv", index=False)

last_full = end.to_period("M") if end.is_month_end else end.to_period("M") - 1
days["month"] = days["day"].dt.to_period("M")
days["cohort"] = days.groupby("Customer ID")["month"].transform("min")
o = days[(days["month"] <= last_full) & (days["cohort"] > start.to_period("M"))].copy()
o["age"] = (o["month"] - o["cohort"]).apply(lambda x: x.n)
active = o.groupby(["cohort", "age"])["Customer ID"].nunique()
size = o[o["age"] == 0].groupby("cohort")["Customer ID"].nunique()
rows = [(str(k), a, int(active.get((k, a), 0)), int(size[k]))
        for k in size.index for a in range((last_full - k).n + 1)]
pd.DataFrame(rows, columns=["cohort", "age", "active", "cohort_size"]).to_csv(
    "pbi_retention.csv", index=False)
print("\nSaved: pbi_customers.csv, pbi_retention.csv")
