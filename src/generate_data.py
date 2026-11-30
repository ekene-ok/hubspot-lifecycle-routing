"""Six months of made-up Ferncast contacts, with how they were handled under the old process.

Ferncast is the fictional video and podcast recording company from the crm-data-hygiene-audit repo.
Planted facts the analysis has to find:
  - Under the old process every content download, webinar sign-up or demo request became an MQL,
    and about 4 in 10 MQLs were never assigned an owner.
  - Fit (company size, role, work email) and engagement (pricing views, webinars, workspace usage)
    drive who becomes a customer.
  - Speed matters: leads first contacted within an hour are more likely to buy. This effect is an
    assumption built into the made-up data; real teams should measure their own.
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 2026
N = 9_000
DAYS = 180
OUT = Path(__file__).resolve().parents[1] / "data"
REGIONS = ["North America", "Europe", "Rest of world"]
SIZES = ["1-10", "11-50", "51-200", "201-1000", "1000+"]
ROLES = ["Marketing", "Founder", "Producer", "Sales", "Other", "Student"]
SOURCES = ["Content download", "Webinar", "Free workspace sign-up", "Demo request", "Newsletter"]
OLD_REPS = ["Ava", "Marcus", "Ines", "Priya", "Jonah", "Leah", "Sam"]


def speed_effect(hours):
    """Extra log-odds of buying by hours to first sales touch (NaN = never touched)."""
    h = np.asarray(hours, float)
    return np.select([np.isnan(h), h <= 1, h <= 24, h <= 72], [-0.15, 0.65, 0.35, 0.0], -0.15)


def buy_logit(df, hours):
    size = df["company_size"].map({"1-10": -0.9, "11-50": 0.0, "51-200": 0.5, "201-1000": 0.8, "1000+": 0.7})
    role = df["job_role"].map({"Marketing": 0.5, "Founder": 0.6, "Producer": 0.3, "Sales": 0.0, "Other": -0.4, "Student": -2.2})
    eng = (0.22 * df["pricing_page_views"].clip(upper=4) + 0.35 * df["webinar_attended"]
           + 1.1 * df["demo_request"] + 0.06 * df["workspace_active_users"].clip(upper=12)
           + 0.012 * df["recordings_30d"].clip(upper=60))
    return -4.15 + size + role + 0.5 * df["work_email"] + eng + speed_effect(hours)


def main():
    rng = np.random.default_rng(SEED)
    region = rng.choice(REGIONS, N, p=[0.55, 0.30, 0.15])
    # Most leads arrive on weekdays in local business hours
    day = rng.integers(0, DAYS, N)
    weekend = (pd.Timestamp("2026-03-02") + pd.to_timedelta(day, unit="D")).weekday >= 5
    day = np.where(weekend & (rng.random(N) < 0.7), day - 2, day).clip(0)
    local_hour = np.where(rng.random(N) < 0.8, rng.uniform(8, 18, N), rng.uniform(0, 24, N))
    offset = pd.Series(region).map({"North America": -5, "Europe": 1, "Rest of world": 8}).to_numpy()
    created = pd.Timestamp("2026-03-02") + pd.to_timedelta(day * 24 + local_hour - offset, unit="h")
    df = pd.DataFrame({
        "contact_id": np.arange(1, N + 1),
        "created_at": created.round("min"),
        "region": region,
        "company_size": rng.choice(SIZES, N, p=[0.34, 0.27, 0.19, 0.12, 0.08]),
        "job_role": rng.choice(ROLES, N, p=[0.26, 0.16, 0.22, 0.08, 0.18, 0.10]),
        "source": rng.choice(SOURCES, N, p=[0.30, 0.14, 0.34, 0.07, 0.15]),
    })
    df["work_email"] = (rng.random(N) < np.where(df["job_role"] == "Student", 0.08, 0.72)).astype(int)
    df["demo_request"] = (df["source"] == "Demo request").astype(int)
    df["webinar_attended"] = ((df["source"] == "Webinar") & (rng.random(N) < 0.55)).astype(int)
    df["pricing_page_views"] = rng.poisson(np.where(df["demo_request"] == 1, 2.2, 0.6))
    has_ws = (df["source"] == "Free workspace sign-up") | (rng.random(N) < 0.15)
    big = df["company_size"].isin(["51-200", "201-1000", "1000+"]).to_numpy()
    df["workspace_active_users"] = np.where(has_ws, rng.poisson(np.where(big, 4.0, 1.6)), 0)
    df["recordings_30d"] = np.where(has_ws, rng.poisson(1 + 4 * df["workspace_active_users"]), 0)
    df["plan"] = np.where(has_ws, rng.choice(["Free", "Creator", "Pro"], N, p=[0.62, 0.25, 0.13]), "None")
    df["company_has_owner"] = (rng.random(N) < np.where(big, 0.18, 0.04)).astype(int)
    df["company_owner"] = np.where(df["company_has_owner"] == 1, rng.choice(OLD_REPS[:3], N), "")

    # The old process: any form fill except the newsletter became an MQL
    df["old_mql"] = (df["source"] != "Newsletter").astype(int)
    mql = df["old_mql"] == 1
    assigned = mql & ((df["company_has_owner"] == 1) | (rng.random(N) < 0.56))
    df["old_owner"] = np.where(df["company_has_owner"] == 1, df["company_owner"],
                               np.where(assigned, rng.choice(OLD_REPS, N), ""))
    # Assigned leads were picked up from a shared queue: hours to first touch, often slow
    hours = np.where(assigned, rng.gamma(1.1, 22, N), np.nan)
    hours = np.where(assigned & (rng.random(N) < 0.22), np.nan, hours)  # assigned but never contacted
    df["old_hours_to_first_touch"] = np.round(hours, 2)
    df["customer_within_90d"] = (rng.random(N) < 1 / (1 + np.exp(-buy_logit(df, hours)))).astype(int)

    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / "contacts.csv", index=False)
    print(f"{len(df):,} contacts, {df.old_mql.sum():,} old MQLs, {df.customer_within_90d.sum():,} customers")


if __name__ == "__main__":
    main()
