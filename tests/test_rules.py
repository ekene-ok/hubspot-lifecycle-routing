"""Checks that the rules do what the config says. Run: python -m pytest tests"""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import rules


def contact(**kw):
    base = dict(company_size="11-50", job_role="Marketing", work_email=1, pricing_page_views=0, webinar_attended=0,
                workspace_active_users=0, recordings_30d=0, demo_request=0, region="North America",
                company_has_owner=0, company_owner="", created_at=pd.Timestamp("2026-03-03 15:00"))
    base.update(kw)
    return pd.DataFrame([base])


def test_fit_points_add_up():
    s = rules.score(contact())
    assert s.fit_score[0] == 10 + 15 + 10
    assert s.engagement_score[0] == 0


def test_demo_request_is_always_an_mql():
    s = rules.score(contact(job_role="Student", work_email=0, demo_request=1))
    assert s.lead_score[0] < 40 and s.mql[0] == 1


def test_students_on_personal_email_stay_out():
    s = rules.score(contact(job_role="Student", work_email=0, pricing_page_views=3))
    assert s.mql[0] == 0


def test_pricing_views_are_capped():
    s = rules.score(contact(pricing_page_views=10))
    assert s.engagement_score[0] == 15


def test_existing_owner_wins():
    df = contact(company_has_owner=1, company_owner="Ines", company_size="1000+", pricing_page_views=3,
                 workspace_active_users=8, recordings_30d=40)
    r = rules.route(df, rules.score(df), np.random.default_rng(0))
    assert r.new_owner[0] == "Ines" and r.routing_rule[0] == "Existing account owner"


def test_large_company_routes_by_region():
    df = contact(company_size="1000+", region="Europe", pricing_page_views=3, workspace_active_users=8, recordings_30d=40)
    r = rules.route(df, rules.score(df), np.random.default_rng(0))
    assert r.new_owner[0] == "Ines"


def test_weekend_lead_waits_for_monday():
    # Saturday 2026-03-07 at 15:00 UTC is 10:00 in Toronto, a weekend
    wait = rules.next_working_time(pd.Timestamp("2026-03-07 15:00"), "North America")
    assert 46 <= wait <= 48


def test_round_robin_spreads_work():
    df = pd.concat([contact(pricing_page_views=3, workspace_active_users=8, recordings_30d=40,
                            created_at=pd.Timestamp("2026-03-03 15:00") + pd.Timedelta(minutes=i)) for i in range(8)],
                   ignore_index=True)
    r = rules.route(df, rules.score(df), np.random.default_rng(0))
    assert r.new_owner.value_counts().max() == 2
