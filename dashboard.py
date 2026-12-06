from pathlib import Path

import altair as alt
import duckdb
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
EXPORTS = ROOT.parent / "data" / "exports" / "week3"
st.write("ROOT:", ROOT)
st.write("EXPORTS:", EXPORTS)
st.write("EXPORTS exists:", EXPORTS.exists())

st.set_page_config(page_title="FleetSense Operations", layout="wide")
st.title("FleetSense | Dispatch Operations")

desk = st.sidebar.radio("Dispatch desk", ["Airport", "City"])
view = st.sidebar.radio(
    "Report",
    [
        "Seasonality",
        "Revenue and rankings",
        "Hourly anomalies",
        "Hourly forecast",
        "Holiday-week accuracy",
        "Normal-week accuracy",
    ],
)
prefix = desk.lower()

st.header(f"{desk} — {view}")
st.caption("Historical observations: September 2025 through August 2026")


def export_file(suffix, extension="csv"):
    path = EXPORTS / f"{prefix}_{suffix}.{extension}"
    if not path.is_file():
        st.error(f"Missing file: {path}")
        st.stop()
    return path


@st.cache_data
def load_profile(filename, modified_time, start_date, end_date, zone_id):
    with duckdb.connect() as db:
        return db.execute("""
            SELECT
                hour_of_day,
                weekday_number,
                month_start,
                SUM(pickups)::BIGINT AS pickups
            FROM read_csv_auto(?)
            WHERE CAST(pickup_date AS DATE) BETWEEN ? AND ?
            AND (CAST(? AS INTEGER) IS NULL OR zone_id = ?)
            GROUP BY hour_of_day, weekday_number, month_start
        """, [str(filename), start_date, end_date, zone_id, zone_id]).fetchdf()


if view == "Seasonality":
    path = export_file("hourly_pickups", "csv")

    # Use the small daily export to populate the filter choices.
    daily_path = EXPORTS / f"{prefix}_daily_zone_metrics.parquet"
    if not daily_path.is_file():
        st.error(f"Missing daily export: {daily_path}")
        st.stop()

    daily = pd.read_parquet(
        daily_path,
        columns=["pickup_date", "zone_id", "zone_name"],
    )
    dates_available = pd.to_datetime(daily["pickup_date"]).dt.date
    first_day = dates_available.min()
    last_day = dates_available.max()

    dates = st.sidebar.date_input(
        "Reporting dates",
        value=(first_day, last_day),
        min_value=first_day,
        max_value=last_day,
        key=f"seasonality_dates_{prefix}",
    )
    if len(dates) != 2:
        st.info("Choose both a start date and an end date.")
        st.stop()

    start_date, end_date = dates

    zone_names = (
        daily[["zone_id", "zone_name"]]
        .drop_duplicates()
        .set_index("zone_id")["zone_name"]
        .to_dict()
    )
    selected_zone = st.sidebar.selectbox(
        "Filter by pickup zone",
        options=[None, *sorted(zone_names, key=zone_names.get)],
        format_func=lambda z: (
            "All zones" if z is None else f"{zone_names[z]} ({z})"
        ),
        key=f"seasonality_zone_{prefix}",
    )

    data = load_profile(
        str(path),
        path.stat().st_mtime_ns,
        start_date,
        end_date,
        selected_zone,
    )

    zone_label = "All zones" if selected_zone is None else zone_names[selected_zone]
    st.caption(f"{desk} · {zone_label} · {start_date} to {end_date}")

    st.metric("Total pickups", f"{int(data['pickups'].sum()):,}")

    left, right = st.columns(2)

    with left:
        st.subheader("Pickups by hour")
        hourly = data.groupby("hour_of_day")["pickups"].sum().sort_index()
        st.bar_chart(hourly)

    with right:
        st.subheader("Pickups by weekday")
        weekday = data.groupby("weekday_number")["pickups"].sum()
        weekday = weekday.reindex(range(1, 8), fill_value=0)
        weekday.index = [
            "1 Mon", "2 Tue", "3 Wed", "4 Thu", "5 Fri", "6 Sat", "7 Sun"
        ]
        st.bar_chart(weekday)

    st.subheader("Monthly pickup trend")
    monthly = data.groupby("month_start")["pickups"].sum().sort_index()
    st.line_chart(monthly)

elif view == "Hourly forecast":
    forecast_path = EXPORTS / f"{prefix}_holiday_forecast.parquet"

    if not forecast_path.is_file():
        st.error(f"Missing forecast file: {forecast_path.name}")
        st.stop()

    forecast = pd.read_parquet(forecast_path)
    forecast["target_hour"] = pd.to_datetime(forecast["target_hour"])

    # Use the existing zone export to show names such as JFK Airport.
    zone_info = pd.read_csv(export_file("zone_metrics"))
    zone_names = zone_info.set_index("zone_id")["zone_name"].to_dict()

    zone_id = st.selectbox(
        "Choose a forecast pickup zone",
        options=sorted(forecast["zone_id"].unique()),
        format_func=lambda z: f"{zone_names.get(z, 'Zone')} ({z})",
        key=f"{prefix}_forecast_zone",
    )

    selected = (
        forecast.loc[forecast["zone_id"] == zone_id]
        .sort_values("target_hour")
        .copy()
    )

    first_hour = selected["target_hour"].min()
    last_hour = selected["target_hour"].max()
    cutoff = pd.Timestamp(selected["training_cutoff"].iloc[0])
    lead = int(selected["lead_weeks"].iloc[0])

    st.subheader(f"{desk} hourly pickup forecast")
    st.write(f"Forecast week: {first_hour:%d %B %Y} to {last_hour:%d %B %Y}")
    st.caption(
        f"Forecast based on observations before {cutoff:%d %B %Y}. "
        f"The target week starts {lead} weeks after that cutoff."
    )

    st.line_chart(
        selected.set_index("target_hour")["predicted_pickups"]
    )

    st.subheader("10 busiest predicted hours for this zone")
    busiest = selected.nlargest(10, "predicted_pickups")[
        ["target_hour", "predicted_pickups"]
    ].copy()
    busiest["predicted_pickups"] = busiest["predicted_pickups"].round(1)
    st.dataframe(busiest, hide_index=True, use_container_width=True)

elif view in ("Holiday-week accuracy", "Normal-week accuracy"):
    scores = pd.read_csv(export_file("weekly_accuracy"))

    week_type = "holiday" if view == "Holiday-week accuracy" else "normal"
    scores = scores.loc[scores["week_type"] == week_type].copy()

    if scores.empty:
        st.info(f"No historical {week_type} weeks were eligible for evaluation.")
        st.stop()

    weeks_evaluated = scores["week_start"].nunique()
    total_error = scores["absolute_error_sum"].sum()
    total_actual = scores["actual_sum"].sum()
    total_zone_hours = scores["zone_hours"].sum()

    mae = total_error / total_zone_hours if total_zone_hours else None
    wape = total_error / total_actual if total_actual else None

    first, second, third = st.columns(3)
    first.metric("Historical weeks evaluated", weeks_evaluated)
    second.metric(
        "MAE · pickups per zone-hour",
        f"{mae:.2f}" if mae is not None else "N/A",
    )
    third.metric("WAPE", f"{wape:.1%}" if wape is not None else "N/A")

    st.caption(
        "MAE shows the average number of pickups the forecast missed by "
        "per zone-hour. WAPE expresses total absolute error as a percentage "
        "of actual pickups. Lower values are better."
    )

    if week_type == "holiday" and weeks_evaluated == 1:
        st.info("Holiday accuracy is based on one historical holiday week.")

    scores["MAE"] = (
        scores["absolute_error_sum"]
        / scores["zone_hours"].where(scores["zone_hours"] > 0)
    )
    scores["WAPE (%)"] = (
        100 * scores["absolute_error_sum"]
        / scores["actual_sum"].where(scores["actual_sum"] > 0)
    )

    st.subheader("Results by historical week")
    st.dataframe(
        scores[["week_start", "lead_weeks", "zone_hours", "MAE", "WAPE (%)"]]
        .round({"MAE": 2, "WAPE (%)": 1}),
        hide_index=True,
        use_container_width=True,
    )

elif view == "Hourly anomalies":
    path = export_file("hourly_review")
    review = pd.read_csv(path, parse_dates=["pickup_time"])
    review["month"] = review["pickup_time"].dt.strftime("%Y-%m")

    month = st.selectbox("Review month", sorted(review["month"].unique()))
    selected = review[review["month"] == month]
    flagged = selected[selected["finding"] != "Typical"]

    left, right = st.columns(2)
    left.metric("Flagged spikes", int((flagged["finding"] == "Spike").sum()))
    right.metric("Flagged drops", int((flagged["finding"] == "Drop").sum()))

    st.subheader(f"{desk} hourly pickups — {month}")
    st.caption("Blue shows actual pickups. The dashed line shows typical pickups "
               "for the same weekday and hour. Hover over a flagged point for details.")

    base = alt.Chart(selected).encode(
        x=alt.X("pickup_time:T", title="Pickup time")
    )
    actual = base.mark_line(color="#2563eb").encode(
        y=alt.Y("actual_pickups:Q", title="Pickups")
    )
    typical = base.mark_line(color="#666666", strokeDash=[5, 4]).encode(
        y="typical_pickups:Q"
    )
    points = alt.Chart(flagged).mark_circle(size=75).encode(
        x="pickup_time:T",
        y="actual_pickups:Q",
        color=alt.Color("finding:N", title="Finding"),
        tooltip=[
            alt.Tooltip("pickup_time:T", title="Hour", format="%Y-%m-%d %H:%M"),
            "finding:N",
            "actual_pickups:Q",
            "typical_pickups:Q",
            "difference:Q",
        ],
    )
    st.altair_chart(actual + typical + points, use_container_width=True)

    st.subheader("Flagged hours for the decision log")
    st.dataframe(
        flagged[["pickup_time", "finding", "actual_pickups",
                 "typical_pickups", "difference"]],
        hide_index=True,
        use_container_width=True,
    )
else:
    path = EXPORTS / f"{prefix}_daily_zone_metrics.parquet"
    if not path.is_file():
        st.error(f"Missing daily export: {path}")
        st.stop()

    daily = pd.read_parquet(path)
    daily["pickup_date"] = pd.to_datetime(daily["pickup_date"]).dt.date

    first_day = daily["pickup_date"].min()
    last_day = daily["pickup_date"].max()

    dates = st.sidebar.date_input(
        "Reporting dates",
        value=(first_day, last_day),
        min_value=first_day,
        max_value=last_day,
        key=f"revenue_dates_{prefix}",
    )
    if len(dates) != 2:
        st.info("Choose both a start date and an end date.")
        st.stop()

    start_date, end_date = dates
    calendar_hours = ((end_date - start_date).days + 1) * 24

    # Build the zone list from the currently selected desk.
    zone_names = daily.set_index("zone_id")["zone_name"].to_dict()
    selected_zone = st.sidebar.selectbox(
        "Filter by pickup zone",
        options=[None, *sorted(zone_names, key=zone_names.get)],
        format_func=lambda z: "All zones" if z is None else f"{zone_names[z]} ({z})",
        key=f"revenue_zone_{prefix}",
    )

    filtered = daily[daily["pickup_date"].between(start_date, end_date)]
    if selected_zone is not None:
        filtered = filtered[filtered["zone_id"] == selected_zone]

    amount_columns = [
        "trips",
        "fare_sum_usd",
        "total_trip_minutes",
        "revenue_including_charges_usd",
        "revenue_excluding_charges_usd",
        "tolls_usd",
        "surcharges_usd",
    ]

    zones = (
        filtered.groupby(["zone_id", "zone_name"], as_index=False)[amount_columns]
        .sum()
    )
    trips = int(zones["trips"].sum())

    if trips == 0:
        st.info("No eligible trips for this desk.")
        st.stop()

    included = "revenue_including_charges_usd"
    excluded = "revenue_excluding_charges_usd"

    first, second, third = st.columns(3)
    first.metric("Eligible trips", f"{trips:,}")
    second.metric("Revenue including charges", f"${zones[included].sum():,.2f}")
    third.metric("Revenue excluding charges", f"${zones[excluded].sum():,.2f}")

    first, second, third = st.columns(3)
    first.metric("Average fare", f"${zones['fare_sum_usd'].sum() / trips:,.2f}")
    second.metric(
        "Average duration",
        f"{zones['total_trip_minutes'].sum() / trips:,.1f} min",
    )
    # The exports cover 365 calendar days from Sep 2025 through Aug 2026.
    third.metric(
        "Occupied minutes per calendar hour",
        f"{zones['total_trip_minutes'].sum() / calendar_hours:,.1f}",
    )

    st.subheader("CR-1 | Revenue by pickup zone")
    zone_names = zones.set_index("zone_id")["zone_name"].to_dict()
    selected_id = st.selectbox(
        "Choose a pickup zone",
        options=zones["zone_id"].tolist(),
        format_func=lambda zone_id: f"{zone_names[zone_id]} ({zone_id})",
    )
    selected = zones.loc[zones["zone_id"] == selected_id].iloc[0]

    comparison = pd.Series({
        "Including tolls and surcharges": selected[included],
        "Excluding tolls and surcharges": selected[excluded],
    }, name="Revenue (USD)")
    st.bar_chart(comparison)

    st.subheader("Zone rankings by pickups")
    direction = st.radio("Show zones", ["Busiest", "Quietest"], horizontal=True)
    ranked = zones.sort_values(
        ["trips", "zone_id"],
        ascending=[direction == "Quietest", True],
    ).head(10)

    # Number the labels so the chart preserves the ranking order.
    chart = ranked.copy()
    chart["ranked_zone"] = [
        f"{rank:02d}  {name}"
        for rank, name in enumerate(chart["zone_name"], start=1)
    ]
    st.bar_chart(chart.set_index("ranked_zone")["trips"])
    ranking_table = ranked[["zone_id", "zone_name", "trips"]].reset_index(drop=True)
    ranking_table.insert(0, "Rank", ranking_table.index + 1)

    st.dataframe(
        ranking_table.rename(columns={
            "zone_id": "Zone ID",
            "zone_name": "Pickup zone",
            "trips": "Eligible pickups",
        }),
        hide_index=True,
        use_container_width=True,
    )
    ranking_table = ranked[["zone_name", "trips", included, excluded]].copy()
    ranking_table.insert(0, "Rank", range(1, len(ranking_table) + 1))
    st.dataframe(ranking_table, hide_index=True, use_container_width=True)
    st.caption("Rankings include zones with at least one eligible pickup.")

    with st.expander(f"View revenue and trips for all {desk.lower()} zones"):
        st.dataframe(
            zones[["zone_id", "zone_name", "trips", included, excluded]],
            hide_index=True,
            use_container_width=True,
        )
