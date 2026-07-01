"""
EduPro Learner Segmentation & Personalized Course Recommendation System
Streamlit Dashboard
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from scipy.cluster.hierarchy import dendrogram
from sklearn.decomposition import PCA

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import load_csv_data
from src.evaluation import (
    clustering_metrics,
    plot_cluster_metrics_dashboard,
    plot_correlation_heatmap,
    plot_k_metrics,
    plot_pca_clusters,
)
from src.feature_engineering import build_learner_profiles, get_feature_columns
from src.preprocessing import load_preprocessor, transform_profiles
from src.recommendation import build_recommender

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="EduPro Learner Segmentation",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

MODELS_DIR = PROJECT_ROOT / "models"
DATA_DIR = PROJECT_ROOT / "data"


@st.cache_data
def load_all_data():
    """Load datasets, profiles, models, and artifacts."""
    users, courses, transactions = load_csv_data()

    profiles_path = DATA_DIR / "learner_profiles.csv"
    if profiles_path.exists():
        profiles = pd.read_csv(profiles_path, dtype={"UserID": str})
    else:
        profiles = build_learner_profiles(users, courses, transactions)

    preprocessor = load_preprocessor()
    kmeans = joblib.load(MODELS_DIR / "kmeans.pkl")
    X = transform_profiles(profiles, preprocessor)

    if "Cluster" not in profiles.columns:
        profiles["Cluster"] = kmeans.predict(X)

    artifacts_path = MODELS_DIR / "artifacts.json"
    if artifacts_path.exists():
        with open(artifacts_path) as f:
            artifacts = json.load(f)
        segment_names = {int(k): v for k, v in artifacts.get("segment_names", {}).items()}
    else:
        segment_names = {c: f"Cluster {c}" for c in profiles["Cluster"].unique()}

    if "SegmentName" not in profiles.columns:
        profiles["SegmentName"] = profiles["Cluster"].map(segment_names)

    recommender = build_recommender(
        profiles, courses, transactions, X, profiles["Cluster"].values
    )

    k_metrics = None
    k_path = MODELS_DIR / "k_selection_metrics.csv"
    if k_path.exists():
        k_metrics = pd.read_csv(k_path)

    linkage_matrix = None
    link_path = MODELS_DIR / "linkage_matrix.pkl"
    if link_path.exists():
        linkage_matrix = joblib.load(link_path)

    return {
        "users": users,
        "courses": courses,
        "transactions": transactions,
        "profiles": profiles,
        "X": X,
        "kmeans": kmeans,
        "segment_names": segment_names,
        "recommender": recommender,
        "k_metrics": k_metrics,
        "linkage_matrix": linkage_matrix,
        "artifacts": artifacts if artifacts_path.exists() else {},
    }


def render_home(data):
    st.title("🎓 EduPro Learner Segmentation Dashboard")
    st.markdown(
        "A learner-centric personalization engine for understanding behavior, "
        "segmenting learners, and delivering personalized course recommendations."
    )

    c1, c2, c3 = st.columns(3)
    c1.metric("Total Learners", f"{len(data['users']):,}")
    c2.metric("Total Courses", f"{len(data['courses']):,}")
    c3.metric("Total Transactions", f"{len(data['transactions']):,}")

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        fig_age = px.histogram(
            data["users"],
            x="Age",
            nbins=30,
            title="Age Distribution",
            color_discrete_sequence=["#636EFA"],
        )
        st.plotly_chart(fig_age, use_container_width=True)

    with col_b:
        gender_counts = data["users"]["Gender"].value_counts().reset_index()
        gender_counts.columns = ["Gender", "Count"]
        fig_gender = px.pie(
            gender_counts,
            names="Gender",
            values="Count",
            title="Gender Distribution",
        )
        st.plotly_chart(fig_gender, use_container_width=True)

    col_c, col_d = st.columns(2)
    with col_c:
        cat_pop = (
            data["transactions"]
            .merge(data["courses"], on="CourseID")
            ["CourseCategory"]
            .value_counts()
            .reset_index()
        )
        cat_pop.columns = ["Category", "Enrollments"]
        fig_cat = px.bar(
            cat_pop,
            x="Category",
            y="Enrollments",
            title="Course Category Popularity",
            color="Enrollments",
            color_continuous_scale="Blues",
        )
        fig_cat.update_layout(xaxis_tickangle=-45)
        st.plotly_chart(fig_cat, use_container_width=True)

    with col_d:
        level_dist = (
            data["transactions"]
            .merge(data["courses"], on="CourseID")
            ["CourseLevel"]
            .value_counts()
            .reset_index()
        )
        level_dist.columns = ["Level", "Count"]
        fig_level = px.bar(
            level_dist,
            x="Level",
            y="Count",
            title="Course Level Distribution",
            color="Level",
        )
        st.plotly_chart(fig_level, use_container_width=True)

    fig_spend = px.histogram(
        data["transactions"],
        x="Amount",
        nbins=40,
        title="Spending Distribution",
        color_discrete_sequence=["#EF553B"],
    )
    st.plotly_chart(fig_spend, use_container_width=True)


def render_learner_profile(data, user_id):
    st.title("👤 Learner Profile Explorer")
    profile = data["profiles"][data["profiles"]["UserID"] == user_id]

    if profile.empty:
        st.warning(f"No profile found for UserID: {user_id}")
        return

    row = profile.iloc[0]
    st.subheader(f"Profile: {user_id}")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Age", int(row["Age"]))
    c2.metric("Gender", row["Gender"])
    c3.metric("Total Spending", f"${row['TotalSpending']:,.2f}")
    c4.metric("Courses Enrolled", int(row["TotalCoursesEnrolled"]))

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Diversity Score", int(row["DiversityScore"]))
    c6.metric("Learning Depth Index", f"{row['LearningDepthIndex']:.2f}")
    c7.metric("Preferred Category", row["PreferredCategory"])
    c8.metric("Preferred Level", row["PreferredLevel"])

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        level_data = pd.DataFrame(
            {
                "Level": ["Beginner", "Intermediate", "Advanced"],
                "Ratio": [
                    row["BeginnerRatio"],
                    row["IntermediateRatio"],
                    row["AdvancedRatio"],
                ],
            }
        )
        fig = px.bar(
            level_data,
            x="Level",
            y="Ratio",
            title="Learning Level Mix",
            color="Level",
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        user_trans = data["transactions"][data["transactions"]["UserID"] == user_id]
        user_courses = user_trans.merge(data["courses"], on="CourseID")
        if not user_courses.empty:
            cat_enroll = user_courses["CourseCategory"].value_counts().reset_index()
            cat_enroll.columns = ["Category", "Count"]
            fig2 = px.pie(cat_enroll, names="Category", values="Count", title="Enrolled Categories")
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No enrollments recorded for this learner.")


def render_clusters(data):
    st.title("🔍 Cluster Visualization")

    segment_names = data["segment_names"]
    fig_pca = plot_pca_clusters(
        data["X"], data["profiles"]["Cluster"].values, segment_names
    )
    st.plotly_chart(fig_pca, use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        cluster_counts = (
            data["profiles"]["SegmentName"].value_counts().reset_index()
        )
        cluster_counts.columns = ["Segment", "Count"]
        fig_dist = px.bar(
            cluster_counts,
            x="Segment",
            y="Count",
            title="Cluster Size Distribution",
            color="Segment",
        )
        fig_dist.update_layout(xaxis_tickangle=-30)
        st.plotly_chart(fig_dist, use_container_width=True)

    with col_b:
        if data["k_metrics"] is not None:
            fig_k = plot_k_metrics(data["k_metrics"])
            st.plotly_chart(fig_k, use_container_width=True)

    st.subheader("Segment Summaries")
    stats = (
        data["profiles"]
        .groupby(["Cluster", "SegmentName"])
        .agg(
            Learners=("UserID", "count"),
            AvgSpending=("TotalSpending", "mean"),
            AvgEnrollments=("TotalCoursesEnrolled", "mean"),
            AvgDiversity=("DiversityScore", "mean"),
            AvgDepth=("LearningDepthIndex", "mean"),
        )
        .reset_index()
    )
    st.dataframe(stats.round(2), use_container_width=True)

    if data["linkage_matrix"] is not None:
        st.subheader("Hierarchical Clustering Dendrogram")
        import matplotlib.pyplot as plt

        fig, ax = plt.subplots(figsize=(12, 5))
        dendrogram(data["linkage_matrix"], ax=ax, truncate_mode="lastp", p=20)
        ax.set_title("Agglomerative Clustering Dendrogram")
        ax.set_xlabel("Sample Index")
        ax.set_ylabel("Distance")
        st.pyplot(fig)
        plt.close(fig)


def render_recommendations(data, user_id, category_filter, level_filter):
    st.title("⭐ Personalized Recommendations")

    profile = data["profiles"][data["profiles"]["UserID"] == user_id]
    if profile.empty:
        st.warning(f"No profile found for UserID: {user_id}")
        return

    row = profile.iloc[0]
    cluster_id = int(row["Cluster"])
    segment = data["segment_names"].get(cluster_id, f"Cluster {cluster_id}")

    c1, c2 = st.columns(2)
    c1.metric("Assigned Segment", segment)
    c2.metric("Cluster ID", cluster_id)

    recs = data["recommender"].recommend(
        user_id,
        top_k=10,
        category_filter=category_filter,
        level_filter=level_filter,
    )

    if recs.empty:
        st.info("No recommendations available with the current filters.")
        return

    st.subheader("Top 10 Recommended Courses")
    st.dataframe(recs, use_container_width=True)

    fig = go.Figure(
        data=[
            go.Bar(
                x=recs["CourseID"],
                y=recs["RecommendationScore"],
                marker_color=recs["RecommendationScore"],
                marker_colorscale="Viridis",
            )
        ]
    )
    fig.update_layout(
        title="Recommendation Scores",
        xaxis_title="Course ID",
        yaxis_title="Score",
        template="plotly_white",
    )
    st.plotly_chart(fig, use_container_width=True)

    fig2 = px.scatter(
        recs,
        x="SimilarityScore",
        y="ClusterPopularity",
        size="RatingScore",
        color="RecommendationScore",
        hover_data=["CourseID", "CourseCategory", "CourseLevel"],
        title="Recommendation Component Analysis",
        color_continuous_scale="Plasma",
    )
    st.plotly_chart(fig2, use_container_width=True)


def render_segment_comparison(data):
    st.title("📊 Segment Comparison")

    profiles = data["profiles"]
    segment_col = "SegmentName"

    metrics = ["TotalSpending", "TotalCoursesEnrolled", "DiversityScore", "LearningDepthIndex"]
    fig = px.box(
        profiles,
        x=segment_col,
        y="TotalSpending",
        color=segment_col,
        title="Spending by Segment",
    )
    fig.update_layout(xaxis_tickangle=-30, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)

    col_a, col_b = st.columns(2)
    with col_a:
        fig_eng = px.box(
            profiles,
            x=segment_col,
            y="TotalCoursesEnrolled",
            color=segment_col,
            title="Enrollments by Segment",
        )
        fig_eng.update_layout(xaxis_tickangle=-30, showlegend=False)
        st.plotly_chart(fig_eng, use_container_width=True)

    with col_b:
        fig_div = px.box(
            profiles,
            x=segment_col,
            y="DiversityScore",
            color=segment_col,
            title="Diversity by Segment",
        )
        fig_div.update_layout(xaxis_tickangle=-30, showlegend=False)
        st.plotly_chart(fig_div, use_container_width=True)

    st.subheader("Category Preferences by Segment")
    merged = (
        data["transactions"]
        .merge(data["courses"], on="CourseID")
        .merge(profiles[["UserID", "SegmentName"]], on="UserID")
    )
    cat_seg = (
        merged.groupby(["SegmentName", "CourseCategory"])
        .size()
        .reset_index(name="Count")
    )
    fig_heat = px.density_heatmap(
        cat_seg,
        x="CourseCategory",
        y="SegmentName",
        z="Count",
        title="Category Enrollment Heatmap by Segment",
        color_continuous_scale="YlOrRd",
    )
    fig_heat.update_layout(xaxis_tickangle=-45)
    st.plotly_chart(fig_heat, use_container_width=True)

    # Evaluation dashboard
    st.subheader("Model Evaluation")
    cluster_eval = clustering_metrics(data["X"], data["profiles"]["Cluster"].values)
    rec_eval = data["artifacts"].get("recommendation_metrics", {})
    if rec_eval:
        fig_eval = plot_cluster_metrics_dashboard(cluster_eval, rec_eval)
        st.plotly_chart(fig_eval, use_container_width=True)

    cols = get_feature_columns()
    fig_corr = plot_correlation_heatmap(data["profiles"], cols["numerical"])
    st.plotly_chart(fig_corr, use_container_width=True)


def main():
    data = load_all_data()

    st.sidebar.title("🎓 EduPro")
    st.sidebar.markdown("---")

    page = st.sidebar.radio(
        "Navigation",
        [
            "Dashboard Home",
            "Learner Profile Explorer",
            "Cluster Visualization",
            "Personalized Recommendations",
            "Segment Comparison",
        ],
    )

    user_ids = sorted(data["profiles"]["UserID"].unique())
    selected_user = st.sidebar.selectbox("Select UserID", user_ids, index=0)

    categories = ["All"] + sorted(data["courses"]["CourseCategory"].unique().tolist())
    levels = ["All"] + sorted(data["courses"]["CourseLevel"].unique().tolist())
    category_filter = st.sidebar.selectbox("Category Filter", categories)
    level_filter = st.sidebar.selectbox("Course Level Filter", levels)

    st.sidebar.markdown("---")
    st.sidebar.caption("EduPro Learner Segmentation System v1.0")

    if page == "Dashboard Home":
        render_home(data)
    elif page == "Learner Profile Explorer":
        render_learner_profile(data, selected_user)
    elif page == "Cluster Visualization":
        render_clusters(data)
    elif page == "Personalized Recommendations":
        render_recommendations(data, selected_user, category_filter, level_filter)
    elif page == "Segment Comparison":
        render_segment_comparison(data)


if __name__ == "__main__":
    main()
