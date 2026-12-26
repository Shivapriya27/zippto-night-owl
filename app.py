import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
from bonus_dashboard import show_bonus_dashboard


# PAGE CONFIGURATION

st.set_page_config(
    page_title="Zippto | Night Owl Analytics",
    page_icon="🌙",
    layout="wide"
)

st.markdown("""
<style>

.stApp {
    background: #0b1120;
    color: #f1f5f9;
}

[data-testid="stSidebar"] {
    background: #111827;
}

[data-testid="stMetric"] {
    background: #172033;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #293548;
}

</style>
""", unsafe_allow_html=True)


# DATA CONFIGURATION

DATA_DIR = Path(__file__).resolve().parent / "dashboard_data"

DIMS = [
    "city",
    "hour_band",
    "week",
    "experiment_group"
]


@st.cache_data
def load(name):

    return pd.read_csv(
        DATA_DIR / (name + ".csv"),
        dtype={c: str for c in DIMS}
    )


# LOAD DATASETS

try:

    day_night = load("day_night_summary")
    city = load("city_profitability")
    store = load("store_profitability")
    hourly = load("night_hourly")
    costs = load("cost_driver_summary")
    scenarios = load("scenarios")
    thresholds = load("break_even_thresholds")
    sensitivity = load("sensitivity_analysis")
    retention = load("retention_summary")
    city_retention = load("city_retention")
    experiment = load("experiment_summary")
    experiment_lift = load("experiment_lift")
    audit = load("data_quality_audit")
    metrics = load("dashboard_metrics")
    dynamic_retention = load("dynamic_retention")

    statistical = load(
        "experiment_statistical_results"
    )

    financial = load(
        "experiment_financial_summary"
    )

    confidence = load(
        "experiment_confidence_intervals"
    )

    decision = load(
        "experiment_decision_summary"
    )

except FileNotFoundError as e:

    st.error(f"Missing dataset: {e.filename}")

    st.stop()


night = day_night.loc[
    day_night.hour_band == "Night"
].iloc[0]


for df in [metrics, dynamic_retention]:

    for c in DIMS:

        df[c] = df[c].fillna(
            "Unknown"
        ).astype(str)


# HELPER FUNCTIONS

def money(v):

    sign = "−" if v < 0 else ""

    v = abs(v)

    if v >= 1e7:

        return sign + f"₹{v / 1e7:.2f} Cr"

    elif v >= 1e5:

        return sign + f"₹{v / 1e5:.2f} L"

    else:

        return sign + f"₹{v:,.2f}"


def chart(fig):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#0b1120",
        plot_bgcolor="#111827",
        margin=dict(
            l=20,
            r=20,
            t=60,
            b=20
        )
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


def table(df):

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )


def cards(items, n=3):

    cols = st.columns(n)

    for i, (label, value) in enumerate(items):

        cols[i % n].metric(
            label,
            value
        )


def bar(df, x, y, title, **kwargs):

    fig = px.bar(
        df,
        x=x,
        y=y,
        title=title,
        **kwargs
    )

    chart(fig)


def ratio(a, b):

    return a / b if b else 0


# SIDEBAR NAVIGATION

with st.sidebar:

    st.title("🌙 ZIPPTO")

    st.caption("NIGHT OWL INTELLIGENCE")

    st.divider()

    page = st.radio(
        "Navigation",
        [
            "Executive Overview",
            "Demand Analysis",
            "Profitability Analysis",
            "Customer & Experiment",
            "What-If Simulator",
            "Business Recommendations",
            "Advanced Insights"
        ]
    )

    st.divider()

    st.caption(
        "Analysis Period: 28 Sep – 22 Nov 2026"
    )

    st.caption(
        "Night Window: 12 AM – 4 AM IST"
    )

    st.caption(
        "Developed by Shivapriya Sheri"
    )


# ==================================================
# PAGE 1: EXECUTIVE OVERVIEW
# ==================================================

if page == "Executive Overview":

    st.title("Executive Overview")

    st.caption(
        "Filters apply to this page. "
        "Baseline comparisons are labeled separately."
    )

    cols = st.columns(4)

    selected = {}

    labels = [
        "City",
        "Hour Band",
        "Week",
        "Experiment Group"
    ]

    for col, d, label in zip(
        cols,
        DIMS,
        labels
    ):

        opts = ["All"] + sorted(
            metrics[d].unique()
        )

        default_index = (
            opts.index("Night")
            if d == "hour_band" and "Night" in opts
            else 0
        )

        selected[d] = col.selectbox(
            label,
            opts,
            index=default_index
        )

    f = metrics.copy()

    r = dynamic_retention.copy()

    for d, v in selected.items():

        if v != "All":

            f = f[f[d] == v]

        r = r[r[d] == v]

    if f.empty:

        st.warning(
            "No orders in this selection."
        )

        st.stop()

    n = f.orders.sum()

    g = f.total_gmv.sum()

    cm = f.total_cm.sum()

    repeat = (
        f"{r.repeat_rate_pct.iloc[0]:.2f}%"
        if len(r) == 1
        else "N/A"
    )

    cards([
        ("Total Orders", f"{n:,}"),
        ("GMV", money(g)),
        ("Average Order Value", money(g / n)),
        ("Contribution Margin per Order", money(cm / n)),
        ("Customer Repeat Rate", repeat),
        (
            "On-Time Delivery",
            f"{100 * f.on_time_orders.sum() / n:.2f}%"
        )
    ])

    st.caption(
        "Repeat rate: customers with at least two "
        "orders within the selected scope."
    )

    st.divider()

    st.subheader("Financial Performance")

    cards([
        (
            "Net Revenue",
            money(f.net_revenue.sum())
        ),
        (
            "Total Operating Costs",
            money(f.total_cost.sum())
        ),
        (
            "Total Contribution Margin",
            money(cm)
        )
    ])

    weekly = f.groupby(
        "week",
        as_index=False
    ).agg(
        orders=("orders", "sum"),
        total_cm=("total_cm", "sum")
    )

    weekly["cm_per_order"] = (
        weekly.total_cm / weekly.orders
    )

    w = pd.to_numeric(
        weekly.week,
        errors="coerce"
    )

    weekly = weekly.assign(
        sort_key=w
    ).sort_values(
        "sort_key"
        if w.notna().all()
        else "week"
    )

    st.subheader("Weekly Performance Trends")

    a, b = st.columns(2)

    with a:

        chart(px.line(
            weekly,
            x="week",
            y="orders",
            markers=True,
            title="Weekly Order Volume"
        ))

    with b:

        chart(px.line(
            weekly,
            x="week",
            y="cm_per_order",
            markers=True,
            title="Weekly Margin per Order"
        ))

    h = f.groupby(
        "hour",
        as_index=False
    ).orders.sum()

    h["Hour IST"] = h.hour.map(
        lambda x: f"{int(x):02d}:00"
    )

    bar(
        h,
        "Hour IST",
        "orders",
        "Hourly Demand",
        text_auto=True
    )

    c = f.groupby(
        "city",
        as_index=False
    ).agg(
        orders=("orders", "sum"),
        total_cm=("total_cm", "sum")
    )

    c["cm_per_order"] = (
        c.total_cm / c.orders
    )

    bar(
        c,
        "total_cm",
        "city",
        "City Contribution Margin",
        orientation="h",
        color="total_cm",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0
    )

    st.subheader("Store-Level Drill-Down")

    dc = st.selectbox(
        "Explore Stores in City",
        sorted(f.city.unique())
    )

    s = f[f.city == dc].groupby(
        "store_id",
        as_index=False
    ).agg(
        orders=("orders", "sum"),
        total_gmv=("total_gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        total_cost=("total_cost", "sum"),
        total_cm=("total_cm", "sum"),
        on_time_orders=("on_time_orders", "sum")
    )

    s["cm_per_order"] = (
        s.total_cm / s.orders
    )

    s["on_time_pct"] = (
        100 * s.on_time_orders / s.orders
    )

    bar(
        s,
        "store_id",
        "total_cm",
        "Store Performance",
        color="total_cm",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0
    )

    table(s.round(2))

    st.divider()

    st.subheader(
        "Overall Day vs Night Comparison"
    )

    st.caption(
        "Full post-launch baseline, "
        "independent of filters."
    )

    a, b = st.columns(2)

    with a:

        bar(
            day_night,
            "hour_band",
            "orders",
            "Day vs Night Orders",
            color="hour_band"
        )

    with b:

        bar(
            day_night,
            "hour_band",
            "cm_per_order",
            "Day vs Night Margin per Order",
            color="hour_band"
        )

    table(day_night.round(2))

    st.info(
        f"Selected scope: {n:,} orders, "
        f"AOV {money(g / n)}, "
        f"CM/order {money(cm / n)}. "
        "Contribution margin is not full company profit."
    )


# ==================================================
# PAGE 2: DEMAND ANALYSIS
# ==================================================

elif page == "Demand Analysis":

    st.title("Night Demand Analysis")

    h = hourly.sort_values(
        "hour"
    ).copy()

    h["hour_label"] = h.hour.map(
        lambda x: f"{int(x) or 12} AM"
    )

    n = h.orders.sum()

    cards([
        (
            "Night Orders",
            f"{n:,}"
        ),
        (
            "Peak Demand Hour",
            h.loc[h.orders.idxmax(), "hour_label"]
        ),
        (
            "Demand Before 2 AM",
            f"{100 * h.loc[h.hour < 2, 'orders'].sum() / n:.2f}%"
        )
    ])

    bar(
        h,
        "hour_label",
        "orders",
        "Hourly Night Demand",
        text_auto=True
    )

    a, b = st.columns(2)

    with a:

        chart(px.pie(
            h,
            names="hour_label",
            values="orders",
            hole=0.55,
            title="Demand Distribution"
        ))

    with b:

        chart(px.line(
            h,
            x="hour_label",
            y="cm_per_order",
            markers=True,
            title="Hourly CM per Order"
        ))

    w = metrics[
        metrics.hour_band == "Night"
    ].groupby(
        "week",
        as_index=False
    ).orders.sum()

    chart(px.line(
        w,
        x="week",
        y="orders",
        markers=True,
        title="Weekly Night Demand"
    ))

    st.divider()

    st.subheader("Operating Window Analysis")

    close = st.selectbox(
        "Proposed closing time",
        [1, 2, 3, 4],
        index=3,
        format_func=lambda x: f"{x} AM"
    )

    kept = h.loc[
        h.hour < close,
        "orders"
    ].sum()

    cards([
        (
            "Retained Orders",
            f"{kept:,}"
        ),
        (
            "Potential Lost Orders",
            f"{n - kept:,}"
        ),
        (
            "Demand Retained",
            f"{100 * kept / n:.2f}%"
        ),
        (
            "Hours Reduced",
            f"{100 * (4 - close) / 4:.0f}%"
        )
    ], 4)

    st.caption(
        "Assumes removed-hour orders are lost, "
        "not shifted. Cost savings need not be "
        "proportional to hours reduced."
    )


# ==================================================
# PAGE 3: PROFITABILITY ANALYSIS
# ==================================================

elif page == "Profitability Analysis":

    st.title("Profitability Analysis")

    choice = st.selectbox(
        "Select City",
        ["All Cities"] +
        sorted(city.city.unique())
    )

    c = (
        city
        if choice == "All Cities"
        else city[city.city == choice]
    )

    s = (
        store.copy()
        if choice == "All Cities"
        else store[store.city == choice].copy()
    )

    n = c.orders.sum()

    cm = c.total_cm.sum()

    cards([
        (
            "Night Orders",
            f"{n:,}"
        ),
        (
            "Net Revenue",
            money(c.net_revenue.sum())
        ),
        (
            "Contribution Margin",
            money(cm)
        ),
        (
            "CM per Order",
            money(ratio(cm, n))
        )
    ], 4)

    bar(
        c,
        "city",
        "cm_per_order",
        "City Margin per Order",
        color="cm_per_order",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0
    )

    bar(
        s.sort_values("total_cm"),
        "store_id",
        "total_cm",
        "Store Contribution Margin",
        color="total_cm",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0
    )

    fig = go.Figure()

    fig.add_bar(
        x=s.store_id,
        y=s.orders_per_night,
        name="Current"
    )

    fig.add_bar(
        x=s.store_id,
        y=s.break_even_orders_per_night,
        name="Break-even"
    )

    fig.update_layout(
        barmode="group",
        title="Current vs Required Orders per Night"
    )

    chart(fig)

    st.subheader("Store Performance Details")

    table(s.round(2))

    st.divider()

    st.subheader(
        "Overall Day vs Night Cost Drivers"
    )

    long = costs.melt(
        id_vars="hour_band",
        value_vars=[
            "rider_cost_per_order",
            "packaging_cost_per_order",
            "store_cost_per_order"
        ],
        var_name="Cost",
        value_name="INR"
    )

    bar(
        long,
        "Cost",
        "INR",
        "Cost per Order",
        color="hour_band",
        barmode="group"
    )

    st.caption(
        "Daytime store costs are not allocated "
        "in the supplied model."
    )


# ==================================================
# PAGE 4: CUSTOMER AND EXPERIMENT
# ==================================================

elif page == "Customer & Experiment":

    st.title("Customer & Experiment Analysis")

    st.caption(
        "Full post-launch experiment. Includes all "
        "assigned users, even zero-order users."
    )

    r = retention[
        retention.hour_band == "Night"
    ].iloc[0]

    d = decision.set_index(
        "Metric"
    )["Value"]

    def num(k):

        return float(d[k])

    lift = num(
        "Order Frequency Lift (%)"
    )

    cards([
        (
            "Night Customers",
            f"{r.unique_customers:,}"
        ),
        (
            "Repeat Customers",
            f"{r.repeat_customers:,}"
        ),
        (
            "Night Repeat Rate",
            f"{r.repeat_rate_pct:.2f}%"
        ),
        (
            "Order Frequency Lift",
            f"{lift:+.2f}%"
        )
    ], 4)

    bar(
        retention,
        "hour_band",
        "repeat_rate_pct",
        "Day vs Night Repeat Rate",
        color="hour_band"
    )

    bar(
        city_retention,
        "city",
        "repeat_rate_pct",
        "Repeat Rate by City",
        color="hour_band",
        barmode="group"
    )

    table(retention.round(2))

    st.divider()

    st.subheader("Free Delivery A/B Experiment")

    cards([
        (
            "Assigned Customers",
            f"{experiment.assigned_users.sum():,}"
        ),
        (
            "Estimated Incremental Orders",
            f"{num('Estimated Incremental Orders'):,.0f}"
        ),
        (
            "Incremental CM per User",
            money(num("Incremental CM per User"))
        ),
        (
            "Estimated Incremental CM",
            money(num("Estimated Total Incremental CM"))
        )
    ], 4)

    a, b = st.columns(2)

    with a:

        bar(
            experiment,
            "experiment_group",
            "orders_per_user",
            "Orders per Assigned User",
            color="experiment_group",
            text_auto=".4f"
        )

    with b:

        bar(
            experiment,
            "experiment_group",
            "conversion_rate_pct",
            "Conversion Rate (%)",
            color="experiment_group",
            text_auto=".2f"
        )

    bar(
        experiment,
        "experiment_group",
        "total_night_orders",
        "Night Orders by Group",
        color="experiment_group"
    )

    table(experiment.round(4))

    table(experiment_lift.round(4))

    st.subheader("Statistical Significance")

    display_df = statistical.copy()

    display_df["P-value"] = pd.to_numeric(
        display_df["P-value"],
        errors="coerce"
    ).map(
        lambda x: f"{x:.4e}"
        if pd.notna(x)
        else "N/A"
    )

    table(display_df)

    st.caption(
        "Welch t-tests for frequency and contribution; "
        "chi-square test for conversion; customer-level "
        "bootstrap uncertainty and approximate "
        "normal-test p-value for AOV. "
        "Significance level: 5%."
    )

    st.subheader("95% Confidence Intervals")

    for _, row in confidence.iterrows():

        estimate = float(row["Estimate"])

        lo = float(row["CI Lower"])

        hi = float(row["CI Upper"])

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=[lo, hi],
            y=[row["Metric"], row["Metric"]],
            mode="lines+markers",
            line=dict(
                color="#8b5cf6",
                width=4
            ),
            marker=dict(size=8),
            name="95% Confidence Interval"
        ))

        fig.add_trace(go.Scatter(
            x=[estimate],
            y=[row["Metric"]],
            mode="markers",
            marker=dict(
                size=14,
                color="#38bdf8"
            ),
            name="Estimated Effect"
        ))

        fig.add_vline(
            x=0,
            line_dash="dash"
        )

        fig.update_layout(
            title=(
                f"{row['Metric']}: "
                f"{estimate:.4f} "
                f"[{lo:.4f}, {hi:.4f}]"
            ),
            height=260,
            xaxis_title=(
                "Treatment minus control "
                "(units depend on metric)"
            ),
            showlegend=False
        )

        chart(fig)

    st.subheader("Incremental Profitability")

    bar(
        financial,
        "experiment_group",
        "variable_cm_per_user",
        "Variable Contribution per Assigned User (INR)",
        color="experiment_group",
        text_auto=".2f"
    )

    table(financial.round(4))

    rec = str(d["Recommendation"])

    st.subheader(
        "Final Experiment Recommendation"
    )

    if num("Financial CI Upper") < 0:

        st.error(
            rec +
            " — additional demand comes with a "
            "statistically significant reduction "
            "in variable contribution."
        )

    elif num("Financial CI Lower") > 0:

        st.success(rec)

    else:

        st.warning(rec)

    st.write(
        "Test minimum basket thresholds, targeted "
        "offers and high-demand windows. Evaluate "
        "incremental contribution before expansion."
    )

    st.caption(
        "Incremental model assumes unchanged fixed "
        "store costs and sufficient capacity. "
        "Causal interpretation requires valid random "
        "assignment and independent observations."
    )


# ==================================================
# PAGE 5: WHAT-IF SIMULATOR
# ==================================================

elif page == "What-If Simulator":

    st.title(
        "Interactive Profitability Simulator"
    )

    st.caption(
        "Explore the potential financial impact "
        "of operational and demand changes."
    )

    a, b = st.columns(2)

    with a:

        demand = st.slider(
            "Night Demand Growth (%)",
            0,
            100,
            0,
            5
        )

        sr = st.slider(
            "Store Cost Reduction (%)",
            0,
            60,
            0,
            5
        )

    with b:

        rr = st.slider(
            "Rider Cost Reduction (%)",
            0,
            60,
            0,
            5
        )

        rg = st.slider(
            "Net Revenue per Order Growth (%)",
            0,
            50,
            0,
            5
        )

    m = 1 + demand / 100

    n = night.orders * m

    rev = (
        night.total_net_revenue *
        m *
        (1 + rg / 100)
    )

    rider = (
        night.total_rider_cost *
        m *
        (1 - rr / 100)
    )

    pack = (
        night.total_packaging_cost * m
    )

    fixed = (
        night.total_store_cost *
        (1 - sr / 100)
    )

    cost = rider + pack + fixed

    cm = rev - cost

    cards([
        (
            "Projected Orders",
            f"{n:,.0f}"
        ),
        (
            "Projected CM",
            money(cm)
        ),
        (
            "Projected CM per Order",
            money(cm / n)
        ),
        (
            "CM Improvement",
            money(cm - night.total_cm)
        )
    ], 4)

    if cm >= 0:

        st.success(
            "Modeled break-even reached."
        )

    else:

        st.warning(
            "Remaining break-even gap: " +
            money(-cm)
        )

    comparison = pd.DataFrame({

        "Scenario": [
            "Current",
            "Projected"
        ],

        "CM": [
            night.total_cm,
            cm
        ]
    })

    bar(
        comparison,
        "Scenario",
        "CM",
        "Current vs Projected Contribution",
        color="CM",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0
    )

    simulation_table = pd.DataFrame({

        "Metric": [
            "Net Revenue",
            "Rider Cost",
            "Packaging Cost",
            "Store Cost",
            "Total Cost",
            "Contribution Margin"
        ],

        "Current": [
            night.total_net_revenue,
            night.total_rider_cost,
            night.total_packaging_cost,
            night.total_store_cost,
            night.total_cost,
            night.total_cm
        ],

        "Projected": [
            rev,
            rider,
            pack,
            fixed,
            cost,
            cm
        ]
    })

    table(simulation_table.round(2))

    st.divider()

    st.subheader("Precomputed Scenarios")

    bar(
        scenarios,
        "scenario",
        "total_cm",
        "Scenario Comparison",
        color="total_cm",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0
    )

    table(scenarios.round(2))

    st.subheader("Break-Even Thresholds")

    bar(
        thresholds,
        "Required_percentage",
        "Strategy",
        "Single-Lever Break-Even Thresholds (%)",
        orientation="h",
        text_auto=".2f"
    )

    st.subheader("Sensitivity Analysis")

    chart(px.imshow(
        sensitivity.set_index(
            "demand_growth_pct"
        ),
        text_auto=".0f",
        aspect="auto",
        color_continuous_scale="RdYlGn",
        color_continuous_midpoint=0,
        labels={
            "x": "Store Cost Reduction (%)",
            "y": "Demand Growth (%)",
            "color": "CM (INR)"
        },
        title="Demand and Store Cost Sensitivity"
    ))

    st.caption(
        "Variable costs scale with demand. Fixed "
        "store costs remain unchanged unless adjusted. "
        "Capacity and demand response are not modeled."
    )


# ==================================================
# PAGE 6: BUSINESS RECOMMENDATIONS
# ==================================================

elif page == "Business Recommendations":

    st.title("Business Recommendations")

    st.info(
        "Continue Night Owl selectively. "
        "Restructure loss-making operations "
        "before expansion."
    )

    loss = city.loc[
        city.city.isin([
            "Hyderabad",
            "Gurugram"
        ]),
        "total_cm"
    ].sum()

    loss_share = 100 * ratio(
        abs(loss),
        abs(city.total_cm.sum())
    )

    cards([
        (
            "Night Contribution Margin",
            money(night.total_cm)
        ),
        (
            "Night Orders",
            f"{night.orders:,}"
        ),
        (
            "Hyderabad + Gurugram Share of Net Loss",
            f"{loss_share:.2f}%"
        )
    ])

    st.subheader("City-Level Strategy")

    c = city[
        [
            "city",
            "orders",
            "total_cm",
            "cm_per_order"
        ]
    ].copy()

    c["Recommendation"] = c.city.map({

        "Bengaluru": "Continue and optimize",

        "Mumbai": "Controlled pilot",

        "Hyderabad": "Restructure",

        "Gurugram": "Restructure"
    })

    table(c.round(2))

    city_actions = [

        (
            "Bengaluru",
            "Improve order density and store utilization."
        ),

        (
            "Mumbai",
            "Test targeted demand growth and rider efficiency."
        ),

        (
            "Hyderabad",
            "Test shorter operating windows and reduce fixed costs."
        ),

        (
            "Gurugram",
            "Review store break-even and restructure capacity."
        )
    ]

    for name, action in city_actions:

        with st.expander(name):

            st.write(action)

    st.divider()

    st.subheader("Store-Level Strategy")

    s = store.copy()

    s["Recommendation"] = s.apply(

        lambda r:

        "Continue"
        if r.total_cm >= 0

        else "Optimize"
        if r.order_gap <= 5

        else "Controlled Pilot"
        if r.order_gap <= 15

        else "Restructure",

        axis=1
    )

    chart(px.pie(
        s,
        names="Recommendation",
        hole=0.5,
        title="Store Strategy Distribution"
    ))

    table(
        s[
            [
                "city",
                "store_id",
                "total_cm",
                "cm_per_order",
                "order_gap",
                "Recommendation"
            ]
        ].round(2)
    )

    st.divider()

    st.subheader("Promotion Strategy")

    st.write(
        str(
            decision.set_index("Metric").loc[
                "Recommendation",
                "Value"
            ]
        )
    )

    st.write(
        "Evaluate minimum basket thresholds "
        "and targeted offers using incremental "
        "contribution."
    )

    st.subheader("Implementation Roadmap")

    roadmap = [

        (
            "Phase 1 — Immediate",
            "Review loss-making stores, rider "
            "allocation and avoidable costs."
        ),

        (
            "Phase 2 — Controlled Optimization",
            "Test shorter windows and redesigned "
            "promotions."
        ),

        (
            "Phase 3 — Sustainable Expansion",
            "Expand only after consistent positive "
            "contribution and capacity validation."
        )
    ]

    for title, body in roadmap:

        with st.expander(title):

            st.write(body)

    st.divider()

    st.subheader("Data Quality Audit")

    table(audit)

    st.caption(
        "Recommendations and thresholds are "
        "analytical proposals, not company policy."
    )


# ==================================================
# PAGE 7: ADVANCED INSIGHTS
# ==================================================

elif page == "Advanced Insights":

    try:

        show_bonus_dashboard()

    except FileNotFoundError as e:

        st.error(
            f"Missing advanced insights dataset: "
            f"{e.filename}"
        )

        st.info(
            "Run notebooks 08, 09 and 10 "
            "to generate the required datasets."
        )


# ==================================================
# FOOTER
# ==================================================

st.divider()

st.caption(
    "Zippto Night Owl | "
    "Business Analytics & Decision Support | "
    "Developed by Shivapriya Sheri"
)