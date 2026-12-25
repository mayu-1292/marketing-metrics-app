from __future__ import annotations

from pathlib import Path
from typing import BinaryIO

import pandas as pd

from src.schemas import validate_columns


def _read_csv(source: Path | BinaryIO, dataset_name: str) -> pd.DataFrame:
    df = pd.read_csv(source)
    missing = validate_columns(dataset_name, list(df.columns))
    if missing:
        raise ValueError(f"{dataset_name} に必須列が不足しています: {missing}")
    return df


def load_datasets(
    course_master_src: Path | BinaryIO,
    ga4_src: Path | BinaryIO,
    ads_src: Path | BinaryIO,
    apps_src: Path | BinaryIO,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    course_master = _read_csv(course_master_src, "course_master")
    ga4 = _read_csv(ga4_src, "ga4_daily")
    ads = _read_csv(ads_src, "ads_daily")
    apps = _read_csv(apps_src, "applications_daily")

    ga4["date"] = pd.to_datetime(ga4["date"].astype(str), format="%Y%m%d", errors="coerce")
    for df in (ads, apps):
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for col in ("recruitment_start", "recruitment_end", "course_start"):
        course_master[col] = pd.to_datetime(course_master[col], errors="coerce")

    for col in ("target_applications", "ad_budget_jpy"):
        course_master[col] = pd.to_numeric(course_master[col], errors="coerce").fillna(0)
    for col in ("sessions", "totalUsers", "newUsers", "engagedSessions", "keyEvents_form_start", "keyEvents_application_submit"):
        ga4[col] = pd.to_numeric(ga4[col], errors="coerce").fillna(0)
    for col in ("impressions", "clicks", "cost_jpy", "platform_conversions"):
        ads[col] = pd.to_numeric(ads[col], errors="coerce").fillna(0)
    apps["applications"] = pd.to_numeric(apps["applications"], errors="coerce").fillna(0)

    return course_master, ga4, ads, apps
