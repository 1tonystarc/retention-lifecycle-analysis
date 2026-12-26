# Retention lifecycle plan: e-commerce

Cohort retention analysis, a lifecycle email playbook and a proposed A/B test.

## Key findings
- 41.1% of first-observed customers bought again on a later day within 90 days
- Month-1 retention is 21.0%
- Repeat rate rises with first-order value: 30.5% (lowest quartile) to 50.4% (highest)
- Q4 joiners repeat least (32.6%)

## Proposal (not yet run)
Onboarding emails on days 3, 14 and 30, tested 50/50 against no emails.
Target: 90-day repeat rate from 41.1% to 48.1%.
Sample: 1,582 customers, about 15 months including the 90-day observation window.

Scenario if the target were reached: about 111 extra repeat customers a year,
£29.6K to £37.7K in gross second-order revenue.

## Dashboard
![Dashboard](dashboard.png)

## Run it
1. Download [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) and put `online_retail_II.xlsx` in this folder.
2. `pip install pandas openpyxl matplotlib`
3. Run in order:

| Script | Output |
|---|---|
| `retention_step2.py` | Cleaning, purchase gaps, retention curve |
| `retention_step3.py` | Segment repeat rates, cohort heatmap |
| `retention_step4.py` | Arrival volume, revenue scenario, Power BI CSVs |

## Limitations
- Data is from 2009 to 2011, with no signup, app or email events
- "First-observed" customers may include some returning ones
- Segment differences are associations, not causes
