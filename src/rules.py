"""The lifecycle, scoring and routing rules, read from config/ so the same files drive the
simulation here and the HubSpot setup (src/hubspot_setup.py)."""
from pathlib import Path
import numpy as np
import pandas as pd
import yaml

CONFIG = Path(__file__).resolve().parents[1] / "config"
UTC_OFFSET = {"North America": -5, "Europe": 1, "Rest of world": 8}


def load(name):
    return yaml.safe_load((CONFIG / name).read_text())


def band(value, bands):
    """Pick points from bands like {"0-2": 0, "3-5": 10, "6+": 20}."""
    for key, pts in bands.items():
        if key.endswith("+") and value >= int(key[:-1]):
            return pts
        if "-" in key:
            lo, hi = map(int, key.split("-"))
            if lo <= value <= hi:
                return pts
    return 0


def score(df: pd.DataFrame, cfg=None) -> pd.DataFrame:
    cfg = cfg or load("scoring.yaml")
    f, e = cfg["fit"], cfg["engagement"]
    out = pd.DataFrame(index=df.index)
    out["fit_score"] = (df["company_size"].map(f["company_size"]) + df["job_role"].map(f["job_role"])
                        + df["work_email"].astype(bool).map(f["work_email"]))
    pv = e["pricing_page_views"]
    out["engagement_score"] = ((df["pricing_page_views"] * pv["per_view"]).clip(upper=pv["max"])
                               + df["webinar_attended"].astype(bool).map(e["webinar_attended"])
                               + df["workspace_active_users"].map(lambda v: band(v, e["workspace_active_users"]))
                               + df["recordings_30d"].map(lambda v: band(v, e["workspace_recordings_30d"])))
    out["lead_score"] = out["fit_score"] + out["engagement_score"]
    out["mql"] = ((out["lead_score"] >= cfg["mql_threshold"]) | (df["demo_request"] == 1)).astype(int)
    return out


def next_working_time(ts_utc, region, start=9, end=17):
    """Time the lead can first be worked, in hours after it arrived (local working hours, Monday to Friday)."""
    local = ts_utc + pd.Timedelta(hours=UTC_OFFSET[region])
    t = local
    for _ in range(8):
        if t.weekday() < 5 and start <= t.hour < end:
            return (t - local).total_seconds() / 3600
        nxt = t.normalize() + pd.Timedelta(hours=start)
        t = nxt if t.hour < start and t.weekday() < 5 else nxt + pd.Timedelta(days=1)
    return np.nan


def route(df: pd.DataFrame, scored: pd.DataFrame, rng, cfg=None) -> pd.DataFrame:
    """Assign every MQL an owner the moment it can be worked. Round robin within each rule's team,
    skipping reps who already hold the capacity limit of MQLs from the last 7 days."""
    cfg = cfg or load("routing.yaml")
    rules = {r["name"]: r for r in cfg["rules"]}
    cap = cfg["capacity"]["max_open_mqls_per_rep"]
    big = rules["Large companies by region"]
    small_team = rules["Everyone else"]["team"]
    pointer, recent = {}, {}
    out = pd.DataFrame(index=df.index, columns=["new_owner", "routing_rule", "hours_to_owner"])
    for i in df.index[scored["mql"] == 1].sort_values(key=lambda ix: df.loc[ix, "created_at"]):
        row = df.loc[i]
        wait = next_working_time(row["created_at"], row["region"])
        if row["company_has_owner"] == 1:
            owner, rule = row["company_owner"], "Existing account owner"
        else:
            if row["company_size"] in ["201-1000", "1000+"]:
                team, rule = big["team_by_region"][row["region"]], "Large companies by region"
            else:
                team, rule = small_team, "Everyone else"
            key = tuple(team)
            start = pointer.get(key, 0)
            owner = team[start % len(team)]
            for k in range(len(team)):  # skip reps at capacity
                cand = team[(start + k) % len(team)]
                load_7d = [t for t in recent.get(cand, []) if row["created_at"] - t < pd.Timedelta(days=7)]
                recent[cand] = load_7d
                if len(load_7d) < cap:
                    owner, start = cand, start + k
                    break
            pointer[key] = start + 1
        recent.setdefault(owner, []).append(row["created_at"])
        out.loc[i] = [owner, rule, wait]
    out["hours_to_owner"] = pd.to_numeric(out["hours_to_owner"])
    return out


def first_touch(routed: pd.DataFrame, rng, cfg=None) -> np.ndarray:
    """Hours from arrival to first call, email or meeting under the new process. Owners usually reach out
    within a few working hours; the 24-hour SLA alert catches most of the rest."""
    cfg = cfg or load("routing.yaml")
    sla = cfg["sla"]["first_touch_hours"]
    n = len(routed)
    pickup = rng.gamma(1.3, 1.6, n)                               # hours after the lead can first be worked
    late = rng.random(n) < 0.12                                   # some slip past the first day
    pickup = np.where(late, sla + rng.gamma(1.5, 8, n), pickup)
    pickup = np.where(late & (rng.random(n) < 0.6), sla + rng.uniform(0.5, 4, n), pickup)  # alert prompts a touch
    never = rng.random(n) < 0.03
    hours = routed["hours_to_owner"].to_numpy() + pickup
    return np.where(routed["new_owner"].isna().to_numpy() | never, np.nan, hours)
