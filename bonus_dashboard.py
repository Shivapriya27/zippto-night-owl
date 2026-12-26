import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "dashboard_data"


@st.cache_data
def load_data(filename):
    return pd.read_csv(DATA_DIR / filename)


def show_bonus_dashboard():

    st.title("Advanced Business Insights")

    st.caption(
        "Customer behaviour, demand forecasting "
        "and experiment validation"
    )

    customer_tab, forecast_tab, experiment_tab = st.tabs([
        "Customer Behaviour",
        "Demand Forecast",
        "Experiment Validation"
    ])

    # CUSTOMER BEHAVIOUR

    with customer_tab:

        segments = load_data(
            "customer_segment_summary.csv"
        )

        overlap = load_data(
            "customer_overlap_summary.csv"
        )

        metrics = overlap.set_index("Metric")["Value"]

        st.subheader("Day and Night Customer Behaviour")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Night Customers",
            f"{metrics['Night Customers']:,.0f}"
        )

        c2.metric(
            "Night Only",
            f"{metrics['Night Only']:,.0f}"
        )

        c3.metric(
            "Day and Night",
            f"{metrics['Day and Night']:,.0f}"
        )

        c4.metric(
            "Customer Overlap",
            f"{metrics['Night Customer Overlap (%)']:.2f}%"
        )

        left, right = st.columns(2)

        with left:

            fig = px.pie(
                segments,
                names="Segment",
                values="customers",
                hole=0.45,
                title="Customer Segments"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        with right:

            fig = px.bar(
                segments,
                x="Segment",
                y="orders_per_customer",
                color="Segment",
                title="Orders per Customer"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        fig = px.bar(
            segments,
            x="Segment",
            y="CM_per_customer",
            color="Segment",
            title="Contribution Margin per Customer"
        )

        fig.update_yaxes(title="Contribution (INR)")

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.subheader("Customer Segment Performance")

        st.dataframe(
            segments.round(2),
            use_container_width=True,
            hide_index=True
        )

        st.info(
            "Use customer overlap to design targeted "
            "promotions instead of blanket discounts. "
            "Observed customer behaviour does not "
            "establish causal customer acquisition."
        )

    # DEMAND FORECAST

    with forecast_tab:

        historical = load_data(
            "historical_daily_demand.csv"
        )

        forecast = load_data(
            "demand_forecast.csv"
        )

        weekly = load_data(
            "weekly_demand_forecast.csv"
        )

        evaluation = load_data(
            "forecast_model_evaluation.csv"
        )

        model_summary = load_data(
            "forecast_model_summary.csv"
        )

        model = model_summary.set_index("Metric")["Value"]

        st.subheader("Four-Week Night Demand Forecast")

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Forecast Orders",
            f"{forecast['forecast_orders'].sum():,}"
        )

        c2.metric(
            "Daily Average",
            f"{forecast['forecast_orders'].mean():.0f}"
        )

        c3.metric(
            "Forecast MAPE",
            f"{float(model['Forecast MAPE (%)']):.2f}%"
        )

        c4.metric(
            "Peak Weekday",
            str(model["Peak Weekday"])
        )

        st.write(
            "**Selected model:**",
            model["Selected Model"]
        )

        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=historical["date"],
            y=historical["orders"],
            name="Historical Demand",
            mode="lines",
            line=dict(color="#38bdf8")
        ))

        fig.add_trace(go.Scatter(
            x=forecast["date"],
            y=forecast["upper_estimate"],
            mode="lines",
            line=dict(width=0),
            showlegend=False
        ))

        fig.add_trace(go.Scatter(
            x=forecast["date"],
            y=forecast["lower_estimate"],
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor="rgba(245,158,11,0.2)",
            name="Approximate Uncertainty"
        ))

        fig.add_trace(go.Scatter(
            x=forecast["date"],
            y=forecast["forecast_orders"],
            mode="lines+markers",
            name="Forecast Demand",
            line=dict(
                color="#f59e0b",
                dash="dash"
            )
        ))

        fig.update_layout(
            title="Historical and Forecast Night Demand",
            xaxis_title="Date",
            yaxis_title="Night Orders",
            hovermode="x unified"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        fig = px.bar(
            weekly,
            x="forecast_week",
            y="predicted_orders",
            text="predicted_orders",
            title="Predicted Orders by Week"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.subheader("Forecast Model Evaluation")

        st.dataframe(
            evaluation.round(3),
            hide_index=True,
            use_container_width=True
        )

        st.subheader("Weekly Forecast")

        st.dataframe(
            weekly.round(2),
            hide_index=True,
            use_container_width=True
        )

        st.warning(
            "Forecast covers the 28 days following "
            "the historical dataset. Uncertainty "
            "ranges are approximate, not calibrated "
            "95% prediction intervals."
        )

    # EXPERIMENT VALIDATION

    with experiment_tab:

        randomisation = load_data(
            "experiment_randomisation.csv"
        )

        balance = load_data(
            "experiment_balance_summary.csv"
        )

        weekly = load_data(
            "experiment_weekly_summary.csv"
        )

        lift = load_data(
            "experiment_weekly_lift.csv"
        )

        novelty = load_data(
            "experiment_novelty_summary.csv"
        )

        aov = load_data(
            "experiment_aov_summary.csv"
        )

        st.subheader("Randomisation Check")

        random_metrics = randomisation.set_index(
            "Metric"
        )["Value"]

        srm_p = float(
            random_metrics["Sample Ratio P-value"]
        )

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Control Users",
            f"{random_metrics['Control Users']:,.0f}"
        )

        c2.metric(
            "Treatment Users",
            f"{random_metrics['Treatment Users']:,.0f}"
        )

        c3.metric(
            "SRM P-value",
            f"{srm_p:.4f}"
        )

        if srm_p >= 0.05:

            st.success(
                "No significant sample ratio mismatch "
                "under the assumed 50:50 allocation."
            )

        else:

            st.warning(
                "Potential sample ratio mismatch."
            )

        st.subheader("Pre-Experiment Balance")

        st.dataframe(
            balance.round(5),
            hide_index=True,
            use_container_width=True
        )

        st.subheader("Average Order Value")

        fig = px.bar(
            aov,
            x="experiment_group",
            y="AOV",
            color="experiment_group",
            title="AOV by Experiment Group"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.subheader("Weekly Novelty Effect")

        fig = px.line(
            weekly,
            x="experiment_week",
            y="orders_per_user",
            color="experiment_group",
            markers=True,
            title="Weekly Orders per Assigned User"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        fig = px.line(
            lift,
            x="experiment_week",
            y="lift_pct",
            markers=True,
            title="Weekly Free Delivery Lift (%)"
        )

        fig.add_hline(
            y=0,
            line_dash="dash"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.subheader("Weekly Experiment Performance")

        st.dataframe(
            weekly.round(4),
            hide_index=True,
            use_container_width=True
        )

        st.subheader("Novelty Effect Conclusion")

        st.dataframe(
            novelty,
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "The novelty test compares early and late "
            "complete weeks. Randomisation checks "
            "cannot rule out all unobserved imbalances."
        )