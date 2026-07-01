"""
End-to-end training pipeline for EduPro learner segmentation and recommendations.

Run: python train_pipeline.py
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.clustering import (
    assign_segment_names,
    compare_clusterings,
    compute_clustering_metrics,
    find_optimal_k,
    hierarchical_validation,
    interpret_clusters,
    save_kmeans,
    train_kmeans,
)
from src.data_loader import load_and_clean_data
from src.evaluation import evaluate_recommendations
from src.feature_engineering import build_learner_profiles, get_feature_columns
from src.preprocessing import fit_transform_profiles, save_preprocessor
from src.recommendation import build_recommender

MODELS_DIR = PROJECT_ROOT / "models"


def main():
    print("=" * 60)
    print("EduPro Training Pipeline")
    print("=" * 60)

    # Step 1: Load and clean data
    print("\n[1/6] Loading and cleaning data...")
    users, courses, transactions, metadata = load_and_clean_data(save_csv=True)
    print(f"  Users: {metadata['shapes']['users']}")
    print(f"  Courses: {metadata['shapes']['courses']}")
    print(f"  Transactions: {metadata['shapes']['transactions']}")

    # Step 2: Feature engineering
    print("\n[2/6] Engineering learner features...")
    profiles = build_learner_profiles(users, courses, transactions)
    profiles.to_csv(PROJECT_ROOT / "data" / "learner_profiles.csv", index=False)
    print(f"  Learner profiles: {profiles.shape}")

    # Step 3: Preprocessing
    print("\n[3/6] Preprocessing features...")
    X, preprocessor, feature_names = fit_transform_profiles(profiles)
    save_preprocessor(preprocessor)
    print(f"  Transformed matrix: {X.shape}")

    # Step 4: Clustering
    print("\n[4/6] Finding optimal K and training KMeans...")
    optimal_k, k_metrics = find_optimal_k(X, range(2, 11))
    print(f"  Optimal K: {optimal_k}")
    kmeans = train_kmeans(X, optimal_k)
    labels = kmeans.labels_
    save_kmeans(kmeans)

    cluster_stats = interpret_clusters(profiles, labels)
    segment_names = assign_segment_names(cluster_stats)
    profiles["Cluster"] = labels
    profiles["SegmentName"] = profiles["Cluster"].map(segment_names)
    profiles.to_csv(PROJECT_ROOT / "data" / "learner_profiles.csv", index=False)

    # Hierarchical validation
    hier_labels, linkage_matrix = hierarchical_validation(X, optimal_k)
    comparison = compare_clusterings(labels, hier_labels)
    joblib.dump(linkage_matrix, MODELS_DIR / "linkage_matrix.pkl")

    clustering_eval = compute_clustering_metrics(X, labels)
    print(f"  Clustering metrics: {clustering_eval}")

    # Step 5: Recommendation engine
    print("\n[5/6] Building recommendation engine...")
    recommender = build_recommender(profiles, courses, transactions, X, labels)
    rec_eval = evaluate_recommendations(recommender, transactions, k=10)
    print(f"  Recommendation metrics: {rec_eval}")

    # Save artifacts
    artifacts = {
        "optimal_k": optimal_k,
        "segment_names": {str(k): v for k, v in segment_names.items()},
        "cluster_stats": cluster_stats.to_dict(orient="records"),
        "k_metrics": k_metrics.to_dict(orient="records"),
        "clustering_metrics": clustering_eval,
        "recommendation_metrics": rec_eval,
        "feature_names": feature_names,
    }
    with open(MODELS_DIR / "artifacts.json", "w") as f:
        json.dump(artifacts, f, indent=2)

    k_metrics.to_csv(MODELS_DIR / "k_selection_metrics.csv", index=False)
    comparison.to_csv(MODELS_DIR / "cluster_comparison.csv")

    print("\n[6/6] Pipeline complete!")
    print(f"  Models saved to: {MODELS_DIR}")
    print(f"  Segment mapping: {segment_names}")
    print("=" * 60)


if __name__ == "__main__":
    main()
