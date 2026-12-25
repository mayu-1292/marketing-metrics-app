import pandas as pd

from src.metrics import compute_term_progress


def test_compute_term_progress_basic():
    cm = pd.DataFrame([{
        "course_id": "C001",
        "course_name": "講座A",
        "landing_page": "/course-a/",
        "term_id": "A-2026S",
        "term_name": "2026 Spring",
        "recruitment_start": pd.Timestamp("2026-01-15"),
        "recruitment_end": pd.Timestamp("2026-03-31"),
        "course_start": pd.Timestamp("2026-04-10"),
        "target_applications": 1000,
        "ad_budget_jpy": 500000,
    }])
    apps = pd.DataFrame([
        {"date": pd.Timestamp("2026-02-01"), "course_id": "C001", "term_id": "A-2026S", "applications": 500}
    ])
    ads = pd.DataFrame([
        {"date": pd.Timestamp("2026-02-01"), "platform": "Google広告", "campaign_name": "A", "course_id": "C001", "term_id": "A-2026S", "impressions": 1000, "clicks": 100, "cost_jpy": 250000, "platform_conversions": 10}
    ])
    out = compute_term_progress(cm, apps, ads, pd.Timestamp("2026-02-20"))
    assert out.iloc[0]["gap"] == -500
    assert round(out.iloc[0]["achievement_rate"], 1) == 50.0
    assert out.iloc[0]["cpa_jpy"] == 500.0
