from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.loader import load_datasets
from src.metrics import build_elapsed_day_comparison, compute_funnel_by_channel, compute_term_progress

st.set_page_config(page_title="マーケ数値管理App (PJT02)", layout="wide")
st.title("マーケ数値管理App（PJT02）")
st.caption("指標定義：目標進捗は申込実数（applications_daily）、チャネル推移・ファネルはGA4、CPAは広告費÷申込実数（参考値）")

DATA_DIR = Path("data/sample")

with st.sidebar:
    st.header("データ取り込み（CSV）")
    up_master = st.file_uploader("講座目標マスタ (course_master.csv)", type="csv")
    up_ga4 = st.file_uploader("GA4日次 (ga4_daily.csv)", type="csv")
    up_ads = st.file_uploader("広告日次 (ads_daily.csv)", type="csv")
    up_apps = st.file_uploader("申込日次 (applications_daily.csv)", type="csv")

    as_of_str = st.text_input("基準日（YYYY-MM-DD）", value="2026-10-31")
    as_of_date = pd.to_datetime(as_of_str, errors="coerce")
    if pd.isna(as_of_date):
        as_of_date = pd.Timestamp("2026-10-31")

try:
    course_master, ga4, ads, apps = load_datasets(
        up_master or DATA_DIR / "course_master.csv",
        up_ga4 or DATA_DIR / "ga4_daily.csv",
        up_ads or DATA_DIR / "ads_daily.csv",
        up_apps or DATA_DIR / "applications_daily.csv",
    )
except Exception as exc:
    st.error(f"データ読み込みエラー: {exc}")
    st.stop()

progress_df = compute_term_progress(course_master, apps, ads, as_of_date)

tab1, tab2, tab3, tab4 = st.tabs([
    "目標進捗・ギャップ (M-3)",
    "チャネル別時系列 (M-2)",
    "ファネル分析 (R-1)",
    "前回募集回比較 (R-3)",
])

with tab1:
    st.subheader("講座・募集回ごとの目標進捗とペース")
    st.dataframe(
        progress_df[[
            "term_id", "course_name", "status", "target_applications",
            "applications", "gap", "achievement_rate", "time_progress_rate",
            "pace_diff_pct", "cost_jpy", "cpa_jpy",
        ]],
        use_container_width=True,
    )
    fig_gap = px.bar(
        progress_df,
        x="term_id",
        y="achievement_rate",
        color="status",
        title="目標達成率（%）と進捗ステータス",
    )
    st.plotly_chart(fig_gap, use_container_width=True)

with tab2:
    term_options = course_master["term_id"].tolist()
    selected_term = st.selectbox("募集回を選択", term_options)
    row = course_master[course_master["term_id"] == selected_term].iloc[0]

    channels = sorted(ga4["sessionDefaultChannelGroup"].dropna().unique().tolist())
    selected_channels = st.multiselect("流入チャネル", channels, default=channels)

    sub_ga4 = ga4[
        (ga4["landingPage"] == row["landing_page"])
        & (ga4["date"] >= row["recruitment_start"])
        & (ga4["date"] <= row["recruitment_end"])
        & (ga4["sessionDefaultChannelGroup"].isin(selected_channels))
    ]
    fig_ts = px.line(
        sub_ga4.groupby(["date", "sessionDefaultChannelGroup"], as_index=False)["sessions"].sum(),
        x="date",
        y="sessions",
        color="sessionDefaultChannelGroup",
        title=f"{selected_term} チャネル別セッション推移",
    )
    st.plotly_chart(fig_ts, use_container_width=True)

with tab3:
    selected_term_f = st.selectbox("ファネル対象の募集回", term_options, key="funnel_term")
    row_f = course_master[course_master["term_id"] == selected_term_f].iloc[0]
    funnel_df = compute_funnel_by_channel(
        ga4, row_f["landing_page"], row_f["recruitment_start"], row_f["recruitment_end"]
    )
    st.dataframe(funnel_df, use_container_width=True)

with tab4:
    multi_courses = (
        course_master.groupby("course_id")["term_id"].nunique()
    )
    comparable_ids = multi_courses[multi_courses >= 2].index.tolist()
    selected_course = st.selectbox("比較する講座（複数募集回あり）", comparable_ids)
    comp_df = build_elapsed_day_comparison(apps, course_master, selected_course)
    if comp_df.empty:
        st.info("比較対象データがありません。")
    else:
        fig_comp = px.line(
            comp_df,
            x="elapsed_days",
            y="cumulative_achievement_pct",
            color="term_label",
            title=f"{selected_course} 募集開始からの経過日数別・累積達成率（%）",
        )
        st.plotly_chart(fig_comp, use_container_width=True)
