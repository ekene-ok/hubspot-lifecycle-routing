"""Measure the old process, check the new lead score, and simulate the new routing on the same leads.
Writes results/*.csv. Every number in the README comes from these files."""
from pathlib import Path
import sys
import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rules
from generate_data import buy_logit, SEED

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def sql(con, name):
    return con.execute((ROOT / "sql" / name).read_text()).df()


def main():
    RES.mkdir(exist_ok=True)
    df = pd.read_csv(ROOT / "data" / "contacts.csv", parse_dates=["created_at"])
    con = duckdb.connect()
    con.register("contacts", df)

    # 1. The old process
    old = sql(con, "01_old_process.sql")
    speed = sql(con, "02_conversion_by_speed.sql")
    old.to_csv(RES / "old_process.csv", index=False)
    speed.to_csv(RES / "conversion_by_speed.csv", index=False)

    # 2. The new score: does it rank buyers near the top?
    s = rules.score(df)
    df = df.join(s)
    con.register("scored", df)
    bands = sql(con, "03_score_bands.sql")
    bands.to_csv(RES / "score_bands.csv", index=False)
    top = df.sort_values("lead_score", ascending=False)
    top20 = top.head(int(len(top) * 0.2))
    score_check = pd.DataFrame([{
        "contacts_in_top_20pct": len(top20),
        "share_of_customers_in_top_20pct": round(top20.customer_within_90d.sum() / df.customer_within_90d.sum(), 3),
        "new_mqls": int(df.mql.sum()), "old_mqls": int(df.old_mql.sum()),
        "customers_among_new_mqls_share": round(df.loc[df.mql == 1, "customer_within_90d"].sum() / df.customer_within_90d.sum(), 3),
        "customers_among_old_mqls_share": round(df.loc[df.old_mql == 1, "customer_within_90d"].sum() / df.customer_within_90d.sum(), 3),
    }])
    score_check.to_csv(RES / "score_check.csv", index=False)

    # 3. Simulate the new routing on the same six months of leads
    rng = np.random.default_rng(SEED + 1)
    routed = rules.route(df, s, rng)
    new_hours = rules.first_touch(routed, rng)
    new_hours = np.where(df["mql"] == 1, new_hours, np.nan)  # non-MQLs go to nurture emails, no sales touch
    old_hours = df["old_hours_to_first_touch"].to_numpy()
    p_old = 1 / (1 + np.exp(-buy_logit(df, old_hours)))
    p_new = 1 / (1 + np.exp(-buy_logit(df, new_hours)))
    old_m, new_m = df.old_mql == 1, df.mql == 1
    weeks = 180 / 7
    reps = 7
    compare = pd.DataFrame([
        {"measure": "MQLs per month", "old": old_m.sum() / 6, "new": new_m.sum() / 6},
        {"measure": "MQLs with an owner", "old": (df.loc[old_m, "old_owner"].fillna("") != "").mean(),
         "new": routed.loc[new_m, "new_owner"].notna().mean()},
        {"measure": "MQLs contacted within 24 hours", "old": np.nan_to_num(old_hours[old_m] <= 24).mean(),
         "new": np.nan_to_num(new_hours[new_m] <= 24).mean()},
        {"measure": "MQLs contacted within 1 hour", "old": np.nan_to_num(old_hours[old_m] <= 1).mean(),
         "new": np.nan_to_num(new_hours[new_m] <= 1).mean()},
        {"measure": "MQLs per rep per week", "old": old_m.sum() / weeks / reps, "new": new_m.sum() / weeks / reps},
        {"measure": "Expected customers in six months", "old": p_old.sum(), "new": p_new.sum()},
        {"measure": "Customer rate among MQLs", "old": p_old[old_m].sum() / old_m.sum(), "new": p_new[new_m].sum() / new_m.sum()},
    ])
    compare.round(4).to_csv(RES / "before_after.csv", index=False)
    pd.DataFrame({"hours_to_owner": routed["hours_to_owner"], "rule": routed["routing_rule"]}).dropna().groupby(
        "rule").agg(mqls=("hours_to_owner", "size"), median_hours_to_owner=("hours_to_owner", "median")
                    ).round(2).reset_index().to_csv(RES / "routing_rules_used.csv", index=False)
    rep_load = routed.loc[new_m, "new_owner"].value_counts().rename_axis("owner").reset_index(name="mqls")
    rep_load.to_csv(RES / "mqls_by_owner.csv", index=False)

    # Value: extra customers per year at Ferncast's average first-year contract value (an assumption)
    acv_low, acv_high = 3_600, 7_200
    extra = (p_new.sum() - p_old.sum()) * 2
    pd.DataFrame([{"extra_customers_per_year": round(extra, 1), "acv_low": acv_low, "acv_high": acv_high,
                   "value_low": round(extra * acv_low, -3), "value_high": round(extra * acv_high, -3)}]
                 ).to_csv(RES / "value.csv", index=False)
    print(compare.round(3).to_string(index=False))
    print(score_check.to_string(index=False))
    print(pd.read_csv(RES / "value.csv").to_string(index=False))


if __name__ == "__main__":
    main()
