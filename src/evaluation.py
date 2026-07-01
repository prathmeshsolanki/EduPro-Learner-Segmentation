"""
Evaluation metrics and visualization helpers for clustering and recommendations.
"""

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from sklearn.metrics import (
    calinski_harabasz_score,
    davies_bouldin_score,
    silhouette_score,
)


def clustering_metrics(X: np.ndarray, labels: np.ndarray) -> Dict[str, float]:
    """Compute Silhouette, Davies-Bouldin, and Calinski-Harabasz scores."""
    return {
        "Silhouette Score": round(silhouette_score(X, labels), 4),
        "Davies-Bouldin Score": round(davies_bouldin_score(X, labels), 4),
        "Calinski-Harabasz Score": round(calinski_harabasz_score(X, labels), 4),
    }


def precision_at_k(
    recommended: List[str],
    relevant: set,
    k: int = 10,
) -> float:
    """Precision@K for a single user."""
    if k == 0:
        return 0.0
    top_k = recommended[:k]
    hits = sum(1 for c in top_k if c in relevant)
    return hits / k


def recall_at_k(
    recommended: List[str],
    relevant: set,
    k: int = 10,
) -> float:
    """Recall@K for a single user."""
    if not relevant:
        return 0.0
    top_k = recommended[:k]
    hits = sum(1 for c in top_k if c in relevant)
    return hits / len(relevant)


def evaluate_recommendations(
    recommender,
    transactions: pd.DataFrame,
    test_fraction: float = 0.2,
    k: int = 10,
    random_state: int = 42,
    max_users: int = 100,
) -> Dict[str, float]:
    """
    Hold-out evaluation: hide a fraction of each user's enrollments and measure
    whether recommended courses recover them.
    """
    rng = np.random.default_rng(random_state)
    user_courses = transactions.groupby("UserID")["CourseID"].apply(list).to_dict()
    eligible = [uid for uid, courses in user_courses.items() if len(courses) >= 2]
    if len(eligible) > max_users:
        eligible = list(rng.choice(eligible, size=max_users, replace=False))

    precisions, recalls = [], []

    for user_id in eligible:
        courses = user_courses[user_id]
        n_test = max(1, int(len(courses) * test_fraction))
        indices = rng.choice(len(courses), size=n_test, replace=False)
        test_set = {courses[i] for i in indices}
        train_set = {c for i, c in enumerate(courses) if i not in indices}

        original = recommender.user_courses.get(user_id, set())
        recommender.user_courses[user_id] = train_set

        recs = recommender.recommend(user_id, top_k=k)
        recommended_ids = recs["CourseID"].tolist() if not recs.empty else []

        precisions.append(precision_at_k(recommended_ids, test_set, k))
        recalls.append(recall_at_k(recommended_ids, test_set, k))

        recommender.user_courses[user_id] = original

    return {
        f"Precision@{k}": round(float(np.mean(precisions)), 4) if precisions else 0.0,
        f"Recall@{k}": round(float(np.mean(recalls)), 4) if recalls else 0.0,
        "Users Evaluated": len(precisions),
    }


def plot_k_metrics(metrics_df: pd.DataFrame) -> go.Figure:
    """Plot elbow and silhouette curves for K selection."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Scatter(x=metrics_df["K"], y=metrics_df["Inertia"], name="Inertia (Elbow)"),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=metrics_df["K"],
            y=metrics_df["Silhouette"],
            name="Silhouette",
            line=dict(color="green"),
        ),
        secondary_y=True,
    )
    fig.update_layout(
        title="KMeans: Elbow Method & Silhouette Score",
        xaxis_title="Number of Clusters (K)",
        template="plotly_white",
    )
    fig.update_yaxes(title_text="Inertia", secondary_y=False)
    fig.update_yaxes(title_text="Silhouette Score", secondary_y=True)
    return fig


def plot_correlation_heatmap(profiles: pd.DataFrame, numerical_cols: list) -> go.Figure:
    """Interactive correlation heatmap for numerical learner features."""
    corr = profiles[numerical_cols].corr()
    fig = px.imshow(
        corr,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        title="Learner Feature Correlation Heatmap",
        aspect="auto",
    )
    return fig


def plot_cluster_metrics_dashboard(
    clustering_metrics_dict: Dict[str, float],
    recommendation_metrics_dict: Dict[str, float],
) -> go.Figure:
    """Combined evaluation dashboard for clustering and recommendation performance."""
    labels = list(clustering_metrics_dict.keys()) + list(recommendation_metrics_dict.keys())
    values = list(clustering_metrics_dict.values()) + list(recommendation_metrics_dict.values())

    fig = go.Figure(
        data=[
            go.Bar(
                x=labels,
                y=values,
                marker_color=["#636EFA"] * len(clustering_metrics_dict)
                + ["#EF553B"] * len(recommendation_metrics_dict),
            )
        ]
    )
    fig.update_layout(
        title="Model Evaluation Dashboard",
        yaxis_title="Score",
        template="plotly_white",
    )
    return fig


def plot_pca_clusters(
    X: np.ndarray,
    labels: np.ndarray,
    segment_names: Dict[int, str],
) -> go.Figure:
    """2D PCA projection of learner clusters."""
    from sklearn.decomposition import PCA

    pca = PCA(n_components=2, random_state=42)
    coords = pca.fit_transform(X)
    df = pd.DataFrame(
        {
            "PC1": coords[:, 0],
            "PC2": coords[:, 1],
            "Cluster": labels,
            "Segment": [segment_names.get(int(c), f"Cluster {c}") for c in labels],
        }
    )
    fig = px.scatter(
        df,
        x="PC1",
        y="PC2",
        color="Segment",
        title="Learner Segments (PCA 2D Projection)",
        opacity=0.7,
        template="plotly_white",
    )
    return fig
