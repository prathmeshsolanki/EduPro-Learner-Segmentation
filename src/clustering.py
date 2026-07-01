"""
KMeans learner segmentation with optimal K selection and cluster interpretation.
"""

from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.metrics import calinski_harabasz_score, davies_bouldin_score, silhouette_score

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"


def find_optimal_k(
    X: np.ndarray,
    k_range: range = range(2, 11),
) -> Tuple[int, pd.DataFrame]:
    """
    Evaluate KMeans for K in k_range using elbow (inertia) and silhouette score.

    Returns optimal K (highest silhouette) and metrics DataFrame.
    """
    records = []
    for k in k_range:
        km = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels = km.fit_predict(X)
        records.append(
            {
                "K": k,
                "Inertia": km.inertia_,
                "Silhouette": silhouette_score(X, labels),
                "DaviesBouldin": davies_bouldin_score(X, labels),
                "CalinskiHarabasz": calinski_harabasz_score(X, labels),
            }
        )

    metrics_df = pd.DataFrame(records)
    optimal_k = int(metrics_df.loc[metrics_df["Silhouette"].idxmax(), "K"])
    return optimal_k, metrics_df


def train_kmeans(X: np.ndarray, n_clusters: int) -> KMeans:
    """Train and return a KMeans model."""
    model = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    model.fit(X)
    return model


def save_kmeans(model: KMeans, models_dir: Path = MODELS_DIR) -> None:
    """Persist KMeans model to disk."""
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, models_dir / "kmeans.pkl")


def load_kmeans(models_dir: Path = MODELS_DIR) -> KMeans:
    """Load saved KMeans model."""
    return joblib.load(models_dir / "kmeans.pkl")


def interpret_clusters(profiles: pd.DataFrame, labels: np.ndarray) -> pd.DataFrame:
    """
    Compute cluster-level statistics for business interpretation.
    """
    df = profiles.copy()
    df["Cluster"] = labels

    agg = (
        df.groupby("Cluster")
        .agg(
            Count=("UserID", "count"),
            AvgSpending=("TotalSpending", "mean"),
            AvgEnrollments=("TotalCoursesEnrolled", "mean"),
            AvgDiversity=("DiversityScore", "mean"),
            AvgLearningDepth=("LearningDepthIndex", "mean"),
            AvgEnrollmentFreq=("EnrollmentFrequency", "mean"),
            TopCategory=("PreferredCategory", lambda x: x.mode().iloc[0] if len(x.mode()) else "Unknown"),
            TopLevel=("PreferredLevel", lambda x: x.mode().iloc[0] if len(x.mode()) else "Unknown"),
        )
        .reset_index()
    )
    return agg


def assign_segment_names(cluster_stats: pd.DataFrame) -> Dict[int, str]:
    """
    Automatically assign business-friendly segment names based on cluster behavior.

    Rules prioritize spending, depth, diversity, and enrollment patterns.
    """
    names = {}
    used = set()

    for _, row in cluster_stats.iterrows():
        cid = int(row["Cluster"])
        spending = row["AvgSpending"]
        enrollments = row["AvgEnrollments"]
        diversity = row["AvgDiversity"]
        depth = row["AvgLearningDepth"]

        if spending >= cluster_stats["AvgSpending"].quantile(0.75) and depth >= 1.0:
            candidate = "Career Focused Professionals"
        elif diversity >= cluster_stats["AvgDiversity"].quantile(0.75) and enrollments <= cluster_stats["AvgEnrollments"].median():
            candidate = "Casual Explorers"
        elif depth >= cluster_stats["AvgLearningDepth"].quantile(0.75):
            candidate = "Deep Specialists"
        elif enrollments >= cluster_stats["AvgEnrollments"].quantile(0.75):
            candidate = "Certification Hunters"
        elif spending <= cluster_stats["AvgSpending"].quantile(0.25):
            candidate = "Budget Learners"
        else:
            candidate = "Balanced Learners"

        # Ensure unique names
        base = candidate
        suffix = 1
        while candidate in used:
            candidate = f"{base} ({suffix})"
            suffix += 1
        used.add(candidate)
        names[cid] = candidate

    return names


def hierarchical_validation(
    X: np.ndarray,
    n_clusters: int,
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Run Agglomerative Clustering and return labels plus linkage matrix for dendrogram.
    """
    linkage_matrix = linkage(X, method="ward")
    agg = AgglomerativeClustering(n_clusters=n_clusters, linkage="ward")
    labels = agg.fit_predict(X)
    return labels, linkage_matrix


def compare_clusterings(
    kmeans_labels: np.ndarray,
    hierarchical_labels: np.ndarray,
) -> pd.DataFrame:
    """Compare KMeans vs hierarchical cluster assignments using cross-tabulation."""
    comparison = pd.crosstab(
        pd.Series(kmeans_labels, name="KMeans"),
        pd.Series(hierarchical_labels, name="Hierarchical"),
    )
    return comparison


def compute_clustering_metrics(X: np.ndarray, labels: np.ndarray) -> Dict[str, float]:
    """Calculate standard clustering evaluation metrics."""
    return {
        "silhouette": silhouette_score(X, labels),
        "davies_bouldin": davies_bouldin_score(X, labels),
        "calinski_harabasz": calinski_harabasz_score(X, labels),
    }
