"""
CCS3133 Information Visualisation project - Member 3 (Dashboard developer)
Interactive air quality dashboard built with Streamlit + Plotly.

Data: UCI Machine Learning Repository, Air Quality (ID 360), Vito, S. (2008),
DOI 10.24432/C59K5F, cleaned by Member 1 into air_quality_clean.csv.

Run locally:   streamlit run app.py
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Air Quality Dashboard", page_icon="🌫️", layout="wide")

# ---------------------------------------------------------------------------
# Settings shared by every chart
# ---------------------------------------------------------------------------
POLLUTANTS = {
    # column      : (label,                      unit,     colour,    reference level, reference note)
    "CO(GT)":   ("Carbon monoxide (CO)",          "mg/m³",  "#d62728", 4.0,   "WHO 24-hour guideline (4 mg/m³), used as an hourly reference"),
    "NO2(GT)":  ("Nitrogen dioxide (NO₂)",        "µg/m³",  "#1f77b4", 200.0, "EU 1-hour limit value (200 µg/m³)"),
    "NOx(GT)":  ("Nitrogen oxides (NOx)",         "ppb",    "#ff7f0e", 400.0, "No official hourly limit; 400 ppb used as a high-traffic reference"),
    "C6H6(GT)": ("Benzene (C₆H₆)",                "µg/m³",  "#2ca02c", 5.0,   "EU annual limit (5 µg/m³), used as an hourly reference"),
}
SENSOR_FOR = {  # low-cost sensor that targets each reference pollutant
    "CO(GT)": "PT08.S1(CO)", "C6H6(GT)": "PT08.S2(NMHC)",
    "NOx(GT)": "PT08.S3(NOx)", "NO2(GT)": "PT08.S4(NO2)",
}
WEATHER = {"T": "Temperature (°C)", "RH": "Relative humidity (%)", "AH": "Absolute humidity (g/m³)"}
MONTH_ORDER = ["January", "February", "March", "April", "May", "June", "July",
               "August", "September", "October", "November", "December"]
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
SEASON_ORDER = ["Spring", "Summer", "Autumn", "Winter"]
DAYTYPE_COLOURS = {"Weekday": "#4C72B0", "Weekend": "#DD8452"}


def label(col):
    return f"{POLLUTANTS[col][0]} ({POLLUTANTS[col][1]})"


@st.cache_data
def load_data(path="air_quality_clean.csv"):
    df = pd.read_csv(path, parse_dates=["DateTime"])
    df["Date"] = df["DateTime"].dt.date
    df["Month"] = pd.Categorical(df["Month"], categories=MONTH_ORDER, ordered=True)
    df["Weekday"] = pd.Categorical(df["Weekday"], categories=DAY_ORDER, ordered=True)
    df["Season"] = pd.Categorical(df["Season"], categories=SEASON_ORDER, ordered=True)
    df["Day type"] = df["Weekend"].map({True: "Weekend", False: "Weekday"})
    df["YearMonth"] = df["DateTime"].dt.to_period("M").dt.to_timestamp()
    return df


df = load_data()

# ---------------------------------------------------------------------------
# Sidebar: filters
# ---------------------------------------------------------------------------
st.sidebar.title("Filters")
st.sidebar.caption("Every chart and number on the page follows these filters.")

focus = st.sidebar.selectbox(
    "Pollutant", list(POLLUTANTS), format_func=lambda c: POLLUTANTS[c][0],
    help="The pollutant shown in the KPI cards and most charts.")

min_d, max_d = df["Date"].min(), df["Date"].max()
date_range = st.sidebar.slider("Date range", min_value=min_d, max_value=max_d,
                               value=(min_d, max_d), format="DD MMM YYYY")

day_type = st.sidebar.radio("Day type", ["All days", "Weekday", "Weekend"], horizontal=True)

hour_range = st.sidebar.slider("Hour of day", 0, 23, (0, 23))

seasons = st.sidebar.multiselect("Season", SEASON_ORDER, default=SEASON_ORDER)

ref_default = POLLUTANTS[focus][3]
threshold = st.sidebar.number_input(
    f"High-level threshold ({POLLUTANTS[focus][1]})", min_value=0.0,
    value=float(ref_default), step=float(ref_default) / 10,
    help=POLLUTANTS[focus][4])
st.sidebar.caption(f"Default: {POLLUTANTS[focus][4]}.")

# apply filters
mask = (
    (df["Date"] >= date_range[0]) & (df["Date"] <= date_range[1])
    & df["Hour"].between(*hour_range)
    & df["Season"].isin(seasons)
)
if day_type != "All days":
    mask &= df["Day type"] == day_type
f = df[mask]

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("When is the air worst? Traffic pollution in an Italian city, 2004–2005")
st.markdown(
    "Hourly readings from a road-level monitoring station, March 2004 to April 2005. "
    "Use the filters on the left to explore when pollution peaks and what it is linked to. "
    "Source: [UCI Machine Learning Repository, Air Quality dataset](https://archive.ics.uci.edu/dataset/360/air+quality) "
    "(Vito, 2008), cleaned by the project team.")

if f.empty or f[focus].notna().sum() == 0:
    st.warning("No readings match these filters. Widen the date range, hours or seasons.")
    st.stop()

name, unit, colour, _, _ = POLLUTANTS[focus]
s = f[focus].dropna()

# ---------------------------------------------------------------------------
# KPI cards
# ---------------------------------------------------------------------------
k1, k2, k3, k4 = st.columns(4)
overall_mean = df[focus].mean()
k1.metric(f"Average {name.split('(')[-1].rstrip(')')}", f"{s.mean():.2f} {unit}",
          delta=(f"{s.mean() - overall_mean:+.2f} vs full year" if len(f) < len(df) else None),
          delta_color="inverse")
peak_row = f.loc[f[focus].idxmax()]
k2.metric("Highest hourly reading", f"{s.max():.1f} {unit}",
          help=f"Recorded {peak_row['DateTime']:%d %b %Y, %H:%M}")
k2.caption(f"on {peak_row['DateTime']:%d %b %Y, %H:%M}")
k3.metric("Hours above threshold", f"{(s > threshold).mean() * 100:.1f}%",
          help=f"Share of hours with {name} above {threshold:g} {unit}")
k3.caption(f"{int((s > threshold).sum()):,} of {len(s):,} hours")
k4.metric("Hours shown", f"{len(f):,}")
k4.caption(f"{len(s):,} with a {name.split('(')[-1].rstrip(')')} reading")

st.divider()

tab_trend, tab_dist, tab_rel, tab_data = st.tabs(
    ["📈 Trends over time", "📊 Distribution", "🔗 Relationships", "📄 Data and notes"])

# ---------------------------------------------------------------------------
# Tab 1: trends (V1 line, V2 hourly bars, weekday bars)
# ---------------------------------------------------------------------------
with tab_trend:
    # V1 line chart
    compare = st.multiselect("Pollutants to compare", list(POLLUTANTS), default=[focus],
                             format_func=lambda c: POLLUTANTS[c][0], key="compare")
    if compare:
        daily = f.groupby("Date")[compare].mean().reset_index()
        normalise = len(compare) > 1
        fig = go.Figure()
        for c in compare:
            y = daily[c] / df[c].mean() * 100 if normalise else daily[c]
            fig.add_trace(go.Scatter(x=daily["Date"], y=y, mode="lines", name=POLLUTANTS[c][0],
                                     line=dict(color=POLLUTANTS[c][2], width=1.5),
                                     connectgaps=False))
        fig.update_layout(
            title="V1. Daily average level over the year" + (" (100 = yearly average)" if normalise else ""),
            xaxis_title="Date",
            yaxis_title="% of yearly average" if normalise else label(compare[0]),
            legend_title="Pollutant", hovermode="x unified", height=420)
        st.plotly_chart(fig, width="stretch")
        st.caption("Gaps in the line are days when the analyser was offline. "
                   "With more than one pollutant, each is shown as a % of its own yearly average so they can share one axis.")

    c1, c2 = st.columns(2)
    with c1:
        # V2 bar chart: by hour, weekday vs weekend
        hourly = f.groupby(["Hour", "Day type"])[focus].mean().reset_index()
        fig = px.bar(hourly, x="Hour", y=focus, color="Day type", barmode="group",
                     color_discrete_map=DAYTYPE_COLOURS,
                     labels={focus: label(focus), "Hour": "Hour of day"},
                     title=f"V2. Average {name} by hour of day")
        fig.add_hline(y=threshold, line_dash="dot", line_color="grey",
                      annotation_text=f"threshold {threshold:g}", annotation_position="top left")
        fig.update_layout(height=400, xaxis=dict(dtick=2), legend_title="")
        st.plotly_chart(fig, width="stretch")
    with c2:
        weekly = f.groupby("Weekday", observed=True)[focus].mean().reset_index()
        fig = px.bar(weekly, x="Weekday", y=focus, color_discrete_sequence=[colour],
                     labels={focus: label(focus), "Weekday": "Day of week"},
                     title=f"Average {name} by day of week")
        fig.update_layout(height=400)
        st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------------------
# Tab 2: distribution (V3 histogram, V4 box plot, V7 donut)
# ---------------------------------------------------------------------------
with tab_dist:
    c1, c2 = st.columns(2)
    with c1:
        # V3 histogram
        fig = px.histogram(f, x=focus, nbins=50, color_discrete_sequence=[colour],
                           labels={focus: label(focus)},
                           title=f"V3. How often each {name} level occurs")
        fig.add_vline(x=s.mean(), line_dash="dash", line_color="black",
                      annotation_text=f"mean {s.mean():.1f}", annotation_position="top right")
        fig.add_vline(x=s.median(), line_dash="dot", line_color="grey",
                      annotation_text=f"median {s.median():.1f}", annotation_position="top left")
        fig.update_layout(yaxis_title="Number of hours", height=400, bargap=0.05)
        st.plotly_chart(fig, width="stretch")
        st.caption(f"Skewness: {s.skew():.2f}. A value above 0 means most hours are low with a long tail of high peaks.")
    with c2:
        # V7 donut chart
        bands = pd.cut(s, bins=[-float("inf"), threshold / 2, threshold, float("inf")],
                       labels=[f"Low (< {threshold / 2:g})", f"Moderate ({threshold / 2:g}–{threshold:g})",
                               f"High (> {threshold:g})"])
        share = bands.value_counts().reindex(bands.cat.categories).reset_index()
        share.columns = ["Level", "Hours"]
        fig = px.pie(share, names="Level", values="Hours", hole=0.55,
                     color="Level", color_discrete_sequence=["#9ecae1", "#fdae6b", "#d62728"],
                     title=f"V7. Share of hours by {name} level ({unit})")
        fig.update_traces(sort=False, textinfo="percent+label", textposition="outside")
        fig.update_layout(height=400, showlegend=False)
        st.plotly_chart(fig, width="stretch")

    # V4 box plot by month
    box_df = f.dropna(subset=[focus])
    fig = px.box(box_df, x="YearMonth", y=focus, color_discrete_sequence=[colour],
                 labels={focus: label(focus), "YearMonth": "Month"},
                 title=f"V4. Spread of hourly {name} by month")
    fig.update_traces(marker=dict(size=2, opacity=0.4))
    fig.update_layout(height=420, xaxis=dict(dtick="M1", tickformat="%b\n%Y"))
    st.plotly_chart(fig, width="stretch")
    st.caption("The box shows the middle 50% of hours, the line inside is the median and dots are outliers "
               "(kept, because they are real rush-hour peaks). March 2004 and April 2005 are partial months, "
               "and October 2004 is missing about half its readings.")

# ---------------------------------------------------------------------------
# Tab 3: relationships (V5 scatter, V6 heatmap)
# ---------------------------------------------------------------------------
with tab_rel:
    c1, c2 = st.columns([1.1, 1])
    with c1:
        # V5 scatter plot
        x_options = {SENSOR_FOR[focus]: f"Low-cost sensor {SENSOR_FOR[focus]}"} | WEATHER | {
            c: POLLUTANTS[c][0] for c in POLLUTANTS if c != focus}
        x_col = st.selectbox("Compare against", list(x_options), format_func=lambda c: x_options[c])
        sc = f.dropna(subset=[focus, x_col, "T"])
        if len(sc) > 4000:
            sc = sc.sample(4000, random_state=1)
        r = f[[focus, x_col]].corr().iloc[0, 1]
        fig = px.scatter(sc, x=x_col, y=focus, color="T", color_continuous_scale="RdBu_r",
                         opacity=0.6, labels={focus: label(focus), x_col: x_options[x_col], "T": "Temp (°C)"},
                         title=f"V5. {name} vs {x_options[x_col]} (r = {r:.2f})")
        fig.update_traces(marker=dict(size=4))
        fig.update_layout(height=470)
        st.plotly_chart(fig, width="stretch")
        st.caption("Each dot is one hour, coloured by temperature. r is the Pearson correlation "
                   "(1 = perfect positive link, 0 = no link, −1 = perfect negative link).")
    with c2:
        # V6 correlation heatmap
        cols = list(POLLUTANTS) + list(WEATHER)
        short = {"CO(GT)": "CO", "NO2(GT)": "NO₂", "NOx(GT)": "NOx", "C6H6(GT)": "Benzene",
                 "T": "Temp", "RH": "RH", "AH": "AH"}
        corr = f[cols].corr().rename(index=short, columns=short)
        fig = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1, color_continuous_scale="RdBu_r",
                        aspect="auto", title="V6. Correlation between pollutants and weather")
        fig.update_layout(height=470, coloraxis_colorbar=dict(title="r"))
        st.plotly_chart(fig, width="stretch")
        st.caption("Red = rise together, blue = one rises as the other falls. "
                   "Strong red between CO, NOx and benzene points to a shared source: road traffic.")

# ---------------------------------------------------------------------------
# Tab 4: data and notes
# ---------------------------------------------------------------------------
with tab_data:
    st.subheader("Filtered data")
    show = f[["DateTime", *POLLUTANTS, *WEATHER, "Season", "Day type"]]
    st.dataframe(show, width="stretch", height=320, hide_index=True)
    st.download_button("Download filtered data (CSV)", show.to_csv(index=False).encode("utf-8"),
                       file_name="air_quality_filtered.csv", mime="text/csv")
    st.subheader("How to read this dashboard")
    st.markdown(
        "- **Filters** on the left apply to every chart and number.\n"
        "- **Threshold** sets what counts as a high hour in the KPI card, the hourly bar chart and the donut. "
        "Defaults come from WHO and EU reference values, but they are averaged over longer periods than one hour, "
        "so treat them as reference lines, not legal breaches.\n"
        "- **Missing hours** (analyser offline) are left out of averages, not counted as zero.\n"
        "- **NMHC** is not shown: it was missing in 90% of hours and was removed during cleaning.")
