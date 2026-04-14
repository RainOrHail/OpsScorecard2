import streamlit as st
import pandas as pd
import altair as alt

# ---------------------------------------------------------------------------
# Page config & custom CSS
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Scorecard Dashboard",
    page_icon=":bar_chart:",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
/* ---- KPI card ---- */
.kpi-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 16px 20px;
    text-align: center;
    box-shadow: 0 1px 3px rgba(0,0,0,0.06);
}
.kpi-label {
    font-size: 0.78rem;
    font-weight: 600;
    color: #64748b;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    margin-bottom: 4px;
}
.kpi-value {
    font-size: 1.75rem;
    font-weight: 700;
    line-height: 1.2;
}
.kpi-sub {
    font-size: 0.75rem;
    color: #94a3b8;
    margin-top: 2px;
}
.kpi-hit  { color: #16a34a; }
.kpi-miss { color: #dc2626; }
.kpi-neutral { color: #334155; }

/* ---- Sidebar polish ---- */
section[data-testid="stSidebar"] {
    background: #f8fafc;
}
section[data-testid="stSidebar"] h1 {
    font-size: 1.1rem;
}

/* ---- Dividers ---- */
.section-divider {
    border: none;
    border-top: 2px solid #e2e8f0;
    margin: 2rem 0 1.5rem;
}

/* ---- Header bar ---- */
.header-bar {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 0.5rem;
}
.header-bar h2 {
    margin: 0;
    font-size: 1.35rem;
}
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

def parse_excel(uploaded_file: st.runtime.uploaded_file_manager.UploadedFile) -> pd.DataFrame:
    """Read the scorecard Excel file and return a tidy (long) DataFrame."""
    try:
        df = pd.read_excel(uploaded_file, sheet_name="Scorecard", header=1)
    except Exception:
        uploaded_file.seek(0)
        df = pd.read_excel(uploaded_file, header=1)

    required = ["Who", "Metric", "Goal"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        st.error(f"Missing required columns: {', '.join(missing)}")
        st.stop()

    date_cols = [c for c in df.columns if c not in required]
    if not date_cols:
        st.error("No date/period columns found beyond Who, Metric, Goal.")
        st.stop()

    long = df.melt(
        id_vars=required,
        value_vars=date_cols,
        var_name="Date",
        value_name="Value",
    )
    long["Date"] = pd.to_datetime(long["Date"], errors="coerce")
    long["Value"] = pd.to_numeric(long["Value"], errors="coerce")
    long = long.dropna(subset=["Date", "Value"])
    return long


def parse_goal(raw_goal):
    """Return (numeric_goal, format_type) from the raw Goal cell."""
    if raw_goal is None or (isinstance(raw_goal, float) and pd.isna(raw_goal)):
        return None, "number"
    s = str(raw_goal).strip()
    if "%" in s:
        try:
            return float(s.replace("%", "").replace(",", "")) / 100, "percent"
        except ValueError:
            pass
    if "$" in s:
        try:
            return float(s.replace("$", "").replace(",", "")), "currency"
        except ValueError:
            pass
    try:
        g = float(s)
        if 0 < g <= 1:
            return g, "percent"
        return g, "number"
    except ValueError:
        return None, "number"


def fmt_value(v, fmt_type: str) -> str:
    try:
        v = float(v)
    except (TypeError, ValueError):
        return str(v)
    if fmt_type == "percent":
        return f"{v:.1%}"
    if fmt_type == "currency":
        return f"${v:,.2f}"
    if abs(v) >= 100:
        return f"{v:,.0f}"
    return f"{v:,.2f}"


def axis_format(fmt_type: str) -> str:
    if fmt_type == "percent":
        return ".0%"
    if fmt_type == "currency":
        return "$,.0f"
    return ",.2f"


def goal_status(value: float, goal: float, fmt_type: str) -> str:
    """Return 'hit', 'miss', or 'neutral'."""
    if goal is None:
        return "neutral"
    if fmt_type == "percent":
        return "hit" if value >= goal else "miss"
    return "hit" if value >= goal else "miss"


# ---------------------------------------------------------------------------
# Chart builder
# ---------------------------------------------------------------------------

def build_chart(chart_df: pd.DataFrame, goal: float | None, fmt_type: str):
    """Return a layered Altair chart with bars, value labels, and goal rule."""
    y_fmt = axis_format(fmt_type)

    # Determine bar color based on goal
    if goal is not None:
        chart_df = chart_df.copy()
        chart_df["Status"] = chart_df["Value"].apply(
            lambda v: "At/Above Goal" if v >= goal else "Below Goal"
        )
        color_enc = alt.Color(
            "Status:N",
            scale=alt.Scale(
                domain=["At/Above Goal", "Below Goal"],
                range=["#16a34a", "#dc2626"],
            ),
            legend=alt.Legend(title=None, orient="bottom"),
        )
    else:
        chart_df = chart_df.copy()
        chart_df["Status"] = "Value"
        color_enc = alt.value("#3b82f6")

    base = alt.Chart(chart_df).encode(
        x=alt.X("Label:N", title=None, sort=None, axis=alt.Axis(labelAngle=-45)),
    )

    bars = base.mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        y=alt.Y("Value:Q", title=None, axis=alt.Axis(format=y_fmt)),
        color=color_enc,
        tooltip=[
            alt.Tooltip("Label:N", title="Period"),
            alt.Tooltip("Display:N", title="Value"),
        ],
    )

    text = base.mark_text(dy=-10, fontSize=11, fontWeight="bold").encode(
        y="Value:Q",
        text="Display:N",
        color=alt.value("#334155"),
    )

    layers = [bars, text]

    if goal is not None:
        rule_df = pd.DataFrame({"goal": [goal]})
        goal_rule = (
            alt.Chart(rule_df)
            .mark_rule(color="#f59e0b", strokeWidth=2, strokeDash=[6, 4])
            .encode(y="goal:Q")
        )
        goal_label = (
            alt.Chart(rule_df)
            .mark_text(align="left", dx=4, dy=-8, fontSize=11, color="#f59e0b", fontWeight="bold")
            .encode(y="goal:Q", text=alt.value(f"Goal: {fmt_value(goal, fmt_type)}"))
        )
        layers += [goal_rule, goal_label]

    return alt.layer(*layers).properties(height=280).configure_axis(
        grid=False,
        labelFontSize=11,
    ).configure_view(strokeWidth=0)


# ---------------------------------------------------------------------------
# KPI card renderer
# ---------------------------------------------------------------------------

def render_kpi(label: str, value: str, status: str, subtitle: str = ""):
    css_class = f"kpi-{status}"
    sub_html = f'<div class="kpi-sub">{subtitle}</div>' if subtitle else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value {css_class}">{value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Main app
# ---------------------------------------------------------------------------

def main():
    # -- Sidebar --
    with st.sidebar:
        st.markdown("## Scorecard Dashboard")
        st.markdown("Upload your team scorecard Excel file to visualize operational metrics.")
        st.markdown("---")
        uploaded = st.file_uploader("Upload Scorecard (.xlsx)", type=["xlsx", "xls"])
        if not uploaded:
            st.info("Waiting for file upload...")

    if not uploaded:
        # Landing state
        st.markdown("# Scorecard Dashboard")
        st.markdown(
            "Upload your team scorecard Excel file in the sidebar to get started.  \n"
            "The file should have columns: **Who**, **Metric**, **Goal**, "
            "followed by date/period columns with numeric values."
        )
        st.stop()

    df = parse_excel(uploaded)

    # -- Filters --
    with st.sidebar:
        st.markdown("### Filters")

        people = sorted(df["Who"].dropna().unique())
        sel_people = st.multiselect("Team Member", people, default=people)
        if not sel_people:
            st.warning("Select at least one team member.")
            st.stop()

        available_metrics = sorted(df[df["Who"].isin(sel_people)]["Metric"].dropna().unique())
        sel_metrics = st.multiselect("Metrics", available_metrics, default=available_metrics)
        if not sel_metrics:
            st.warning("Select at least one metric.")
            st.stop()

        dates = sorted(df["Date"].dt.date.unique())
        if len(dates) > 1:
            date_range = st.slider(
                "Date Range",
                min_value=dates[0],
                max_value=dates[-1],
                value=(dates[0], dates[-1]),
            )
        else:
            date_range = (dates[0], dates[0])

    # Apply filters
    mask = (
        df["Who"].isin(sel_people)
        & df["Metric"].isin(sel_metrics)
        & (df["Date"].dt.date >= date_range[0])
        & (df["Date"].dt.date <= date_range[1])
    )
    filtered = df[mask].copy()

    if filtered.empty:
        st.warning("No data matches the current filters.")
        st.stop()

    # -- Header --
    st.markdown("# Scorecard Dashboard")
    period_label = (
        f"{date_range[0].strftime('%b %d, %Y')} - {date_range[1].strftime('%b %d, %Y')}"
        if date_range[0] != date_range[1]
        else date_range[0].strftime("%b %d, %Y")
    )
    st.caption(f"Showing {len(sel_people)} team member(s)  |  {len(sel_metrics)} metric(s)  |  {period_label}")

    # -- Per-person sections --
    for person in sel_people:
        st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
        st.markdown(f"## {person}")

        person_df = filtered[filtered["Who"] == person]
        person_metrics = [m for m in sel_metrics if m in person_df["Metric"].unique()]

        if not person_metrics:
            st.info(f"No data for {person} with current filters.")
            continue

        # --- KPI summary row (latest value per metric) ---
        kpi_cols = st.columns(min(len(person_metrics), 5))
        for idx, metric in enumerate(person_metrics):
            mdata = person_df[person_df["Metric"] == metric].sort_values("Date")
            if mdata.empty:
                continue
            latest = mdata.iloc[-1]
            raw_goal = mdata["Goal"].iloc[0]
            goal_num, fmt_type = parse_goal(raw_goal)
            val = latest["Value"]
            status = goal_status(val, goal_num, fmt_type)
            subtitle = f"Goal: {fmt_value(goal_num, fmt_type)}" if goal_num is not None else ""

            with kpi_cols[idx % len(kpi_cols)]:
                render_kpi(metric, fmt_value(val, fmt_type), status, subtitle)

        st.write("")  # spacer

        # --- Charts (2-up grid) ---
        chart_cols = st.columns(2)
        for idx, metric in enumerate(person_metrics):
            mdata = person_df[person_df["Metric"] == metric].sort_values("Date")
            if mdata.empty:
                continue

            raw_goal = mdata["Goal"].iloc[0]
            goal_num, fmt_type = parse_goal(raw_goal)

            chart_df = mdata[["Date", "Value"]].copy()
            chart_df["Label"] = chart_df["Date"].dt.strftime("%b %d")
            chart_df["Display"] = chart_df["Value"].apply(lambda v: fmt_value(v, fmt_type))

            chart = build_chart(chart_df, goal_num, fmt_type)

            with chart_cols[idx % 2]:
                st.markdown(f"**{metric}**")
                st.altair_chart(chart, use_container_width=True)

    # -- Footer --
    st.markdown("---")
    st.caption("Scorecard Dashboard  |  Built with Streamlit & Altair")


if __name__ == "__main__":
    main()
