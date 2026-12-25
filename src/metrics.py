from __future__ import annotations

import pandas as pd


def compute_term_progress(
    course_master: pd.DataFrame,
    apps: pd.DataFrame,
    ads: pd.DataFrame,
    as_of_date: pd.Timestamp,
) -> pd.DataFrame:
    apps_agg = (
        apps.groupby(["course_id", "term_id"], as_index=False)["applications"]
        .sum()
    )
    ads_agg = (
        ads.groupby(["course_id", "term_id"], as_index=False)[["cost_jpy", "clicks", "impressions"]]
        .sum()
    )

    df = (
        course_master.merge(apps_agg, on=["course_id", "term_id"], how="left")
        .merge(ads_agg, on=["course_id", "term_id"], how="left")
    )
    for col in ("applications", "cost_jpy", "clicks", "impressions"):
        df[col] = df[col].fillna(0)

    df["gap"] = df["applications"] - df["target_applications"]
    df["achievement_rate"] = (
        df["applications"] / df["target_applications"].replace(0, pd.NA) * 100
    ).astype(float)
    df["cpa_jpy"] = (
        df["cost_jpy"] / df["applications"].replace(0, pd.NA)
    ).astype(float)

    total_days = (df["recruitment_end"] - df["recruitment_start"]).dt.days.clip(lower=1)
    elapsed_days = (as_of_date - df["recruitment_start"]).dt.days.clip(lower=0)
    df["elapsed_days"] = elapsed_days
    df["time_progress_rate"] = (elapsed_days / total_days * 100).clip(upper=100.0)
    df["pace_diff_pct"] = df["achievement_rate"] - df["time_progress_rate"]

    def _status(row: pd.Series) -> str:
        if as_of_date > row["recruitment_end"] and row["achievement_rate"] < 100:
            return "未達終了"
        if row["pace_diff_pct"] < -10:
            return "要警戒（遅延）"
        if row["pace_diff_pct"] < 0:
            return "やや遅れ"
        return "順調"

    df["status"] = df.apply(_status, axis=1)
    return df.sort_values(["pace_diff_pct", "term_id"])


def compute_funnel_by_channel(
    ga4: pd.DataFrame,
    landing_page: str,
    start_dt: pd.Timestamp,
    end_dt: pd.Timestamp,
) -> pd.DataFrame:
    sub = ga4[
        (ga4["landingPage"] == landing_page)
        & (ga4["date"] >= start_dt)
        & (ga4["date"] <= end_dt)
    ]
    agg = (
        sub.groupby("sessionDefaultChannelGroup", as_index=False)[
            ["sessions", "keyEvents_form_start", "keyEvents_application_submit"]
        ]
        .sum()
    )
    agg["lp_to_form_cvr_pct"] = (
        agg["keyEvents_form_start"] / agg["sessions"].replace(0, pd.NA) * 100
    ).astype(float)
    agg["form_to_submit_cvr_pct"] = (
        agg["keyEvents_application_submit"] / agg["keyEvents_form_start"].replace(0, pd.NA) * 100
    ).astype(float)
    return agg.sort_values("sessions", ascending=False)


def build_elapsed_day_comparison(
    apps: pd.DataFrame,
    course_master: pd.DataFrame,
    course_id: str,
) -> pd.DataFrame:
    terms = course_master[course_master["course_id"] == course_id].copy()
    frames: list[pd.DataFrame] = []
    for _, row in terms.iterrows():
        sub = apps[
            (apps["course_id"] == course_id)
            & (apps["term_id"] == row["term_id"])
            & (apps["date"] >= row["recruitment_start"])
            & (apps["date"] <= row["recruitment_end"])
        ].sort_values("date").copy()
        if sub.empty:
            continue
        sub["elapsed_days"] = (sub["date"] - row["recruitment_start"]).dt.days
        sub["cumulative_apps"] = sub["applications"].cumsum()
        sub["cumulative_achievement_pct"] = sub["cumulative_apps"] / max(row["target_applications"], 1) * 100
        sub["term_label"] = f"{row['term_id']} ({row['term_name']})"
        frames.append(sub[["term_label", "elapsed_days", "cumulative_apps", "cumulative_achievement_pct"]])
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)
