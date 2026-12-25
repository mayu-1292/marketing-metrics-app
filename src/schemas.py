from __future__ import annotations

REQUIRED_COLUMNS: dict[str, list[str]] = {
    "course_master": [
        "course_id",
        "course_name",
        "landing_page",
        "term_id",
        "term_name",
        "recruitment_start",
        "recruitment_end",
        "course_start",
        "target_applications",
        "ad_budget_jpy",
    ],
    "ga4_daily": [
        "date",
        "landingPage",
        "sessionDefaultChannelGroup",
        "sessions",
        "totalUsers",
        "newUsers",
        "engagedSessions",
        "keyEvents_form_start",
        "keyEvents_application_submit",
    ],
    "ads_daily": [
        "date",
        "platform",
        "campaign_name",
        "course_id",
        "term_id",
        "impressions",
        "clicks",
        "cost_jpy",
        "platform_conversions",
    ],
    "applications_daily": [
        "date",
        "course_id",
        "term_id",
        "applications",
    ],
}


def validate_columns(dataset_name: str, columns: list[str]) -> list[str]:
    required = REQUIRED_COLUMNS[dataset_name]
    return [col for col in required if col not in columns]
