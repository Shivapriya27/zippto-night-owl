"""Independent verification of the Zippto report. Usage: python report_checks.py path/to/dataset"""
from pathlib import Path
import sys
import json
import numpy as np
import pandas as pd
from scipy import stats

D = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("data/raw")
raw = pd.read_csv(D / "orders.csv")
stores = pd.read_csv(D / "stores.csv")
customers = pd.read_csv(D / "customers.csv")
assignment = pd.read_csv(D / "experiment_assignment.csv")
rider = pd.read_csv(D / "cost_rider_by_hour.csv")
cost = json.loads((D / "cost_sheet.json").read_text())
launch = pd.Timestamp("2026-09-28")
end = pd.Timestamp("2026-11-23")  # exclusive

# Normalize city and time before removing repeated order IDs.
clean = raw.copy()
clean["city"] = clean.store_id.map(stores.set_index("store_id").city)
utc = raw.created_at.str.endswith("Z")
clean["created_ist"] = (
    pd.to_datetime(clean.created_at, format="mixed", utc=True)
    .dt.tz_localize(None) + pd.to_timedelta(utc.astype(int) * 330, unit="min")
)
assert clean.city.notna().all()
assert not clean.drop(columns=["created_at", "source_system"]).drop_duplicates().order_id.duplicated().any()
clean = clean.drop_duplicates("order_id")
dedup_count = len(raw) - len(clean)
clean = clean.loc[~clean.is_test].copy()
refunds = clean.loc[clean.status.eq("REFUNDED")].copy()
refunds["original_id"] = refunds.order_id.str.replace(r"-R$", "", regex=True)
orders = clean.loc[clean.status.eq("DELIVERED")].copy()
assert refunds.original_id.isin(orders.order_id).all()
orders["refund_amount"] = orders.order_id.map(-refunds.groupby("original_id").gmv.sum()).fillna(0)
orders["net_gmv"] = orders.gmv - orders.refund_amount
orders["hour"] = orders.created_ist.dt.hour
orders["hour_band"] = np.where(orders.hour.lt(4), "Night", "Day")
orders["date"] = orders.created_ist.dt.normalize()
orders["on_time"] = orders.delivered_minutes.le(orders.promised_minutes)

post = orders.loc[orders.created_ist.ge(launch) & orders.created_ist.lt(end)].copy()
post["net_revenue"] = cost["gross_margin_on_goods"] * (post.gmv-post.discount) + post.delivery_fee
post["rider_cost"] = post.hour.map(rider.set_index("hour").rider_cost_per_order)
post["packaging_cost"] = cost["packaging_cost_per_order"]
post["variable_cm"] = post.net_revenue - post.rider_cost - post.packaging_cost
# Include all enabled store-nights even when zero orders.
store_nights = stores.loc[stores.night_enabled, ["store_id", "city"]].merge(
    pd.DataFrame({"date": pd.date_range(launch, end-pd.Timedelta(days=1))}), how="cross"
)
store_nights["store_cost"] = cost["night_store_cost_per_store_per_night_inr"]
counts = post.loc[post.hour_band.eq("Night")].groupby(["store_id", "date"]).size().rename("orders")
store_nights = store_nights.merge(counts, on=["store_id", "date"], how="left").fillna({"orders":0})
post = post.merge(store_nights[["store_id","date","orders"]], on=["store_id","date"], how="left")
night = post.loc[post.hour_band.eq("Night")].copy()
day = post.loc[post.hour_band.eq("Day")].copy()
assert night.orders.gt(0).all()

# Answer table queries (same aliases as in the report).
q2 = post.groupby("city").net_gmv.sum().sort_values(ascending=False)
q6 = (post.groupby("hour_band").variable_cm.sum()
      - pd.Series({"Day":0, "Night":store_nights.store_cost.sum()})) / post.groupby("hour_band").size()
q7 = (night.groupby("city").variable_cm.sum()
      - store_nights.groupby("city").store_cost.sum()) / night.groupby("city").size()
users = assignment.merge(night.groupby("customer_id").size().rename("night_orders"),
                         on="customer_id", how="left").fillna({"night_orders":0})
freq = users.groupby("experiment_group").night_orders.mean()
answers = {
    "Q1": len(orders),
    "Q2": q2,
    "Q3": 100*len(night)/len(post),
    "Q4": post.groupby("hour_band").gmv.mean(),
    "Q5": 100*post.groupby("hour_band").on_time.mean(),
    "Q6": q6,
    "Q7": (q7.idxmin(), q7.min()),
    "Q8": 100*night.groupby("customer_id").size().ge(2).mean(),
    "Q9": 100*post.groupby("hour_band").refund_amount.sum()/post.groupby("hour_band").gmv.sum(),
    "Q10": dedup_count,
    "Q11": int(utc.sum()),
    "Q12": (freq, 100*(freq["free_delivery"]/freq["control"]-1)),
}
for q, value in answers.items():
    print(q, value, sep="\n")
print("Store nights:", len(store_nights), "zero order nights:", store_nights.orders.eq(0).sum())

# Correct pre-launch balance: use all cleaned orders, not post-launch economics.
pre = orders.loc[orders.created_ist.lt(launch)].groupby("customer_id").agg(
    pre_orders=("order_id","size"), pre_gmv=("gmv","sum"))
balance = assignment.merge(customers, on="customer_id", validate="one_to_one").merge(
    pre, on="customer_id", how="left").fillna({"pre_orders":0,"pre_gmv":0})
balance["active"] = balance.pre_orders.gt(0).astype(float)
balance["tenure_days"] = (launch - pd.to_datetime(balance.signup_date)).dt.days
print("\nPRE-LAUNCH BALANCE (all assigned users)")
print(balance.groupby("experiment_group")[["pre_orders","pre_gmv","active","tenure_days"]].mean())
for metric in ["pre_orders","pre_gmv","active","tenure_days"]:
    control = balance.loc[balance.experiment_group.eq("control"),metric]
    treatment = balance.loc[balance.experiment_group.eq("free_delivery"),metric]
    smd = (treatment.mean()-control.mean())/np.sqrt((control.var()+treatment.var())/2)
    print(metric, "SMD:", round(smd,4), "Welch p:", stats.ttest_ind(treatment,control,equal_var=False).pvalue)
city_counts = pd.crosstab(balance.city,balance.experiment_group)
print(city_counts)
print("City balance chi-square p:", stats.chi2_contingency(city_counts).pvalue)
