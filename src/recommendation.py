"""
Hybrid personalized course recommendation engine for EduPro learners.
"""

from typing import List, Optional

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity


class HybridRecommender:
    """
    Combines content-based, cluster-based, and collaborative filtering signals.

    Final score = 0.4 * similarity + 0.3 * cluster_popularity + 0.3 * rating
    """

    WEIGHT_SIMILARITY = 0.4
    WEIGHT_CLUSTER = 0.3
    WEIGHT_RATING = 0.3

    def __init__(
        self,
        profiles: pd.DataFrame,
        courses: pd.DataFrame,
        transactions: pd.DataFrame,
        feature_matrix: np.ndarray,
        cluster_labels: np.ndarray,
    ):
        self.profiles = profiles.reset_index(drop=True)
        self.courses = courses.copy()
        self.transactions = transactions.copy()
        self.feature_matrix = feature_matrix
        self.cluster_labels = cluster_labels

        self._user_index = {uid: i for i, uid in enumerate(self.profiles["UserID"])}
        self._similarity_matrix = cosine_similarity(feature_matrix)
        np.fill_diagonal(self._similarity_matrix, 0)
        self._build_enrollment_matrix()
        self._build_cluster_popularity()

    def _build_enrollment_matrix(self) -> None:
        """Build user-course enrollment lookup."""
        self.user_courses = (
            self.transactions.groupby("UserID")["CourseID"]
            .apply(set)
            .to_dict()
        )

    def _build_cluster_popularity(self) -> None:
        """Compute course popularity within each cluster."""
        df = self.transactions.merge(
            pd.DataFrame({"UserID": self.profiles["UserID"], "Cluster": self.cluster_labels}),
            on="UserID",
        )
        counts = (
            df.groupby(["Cluster", "CourseID"])
            .size()
            .reset_index(name="enroll_count")
        )
        max_counts = counts.groupby("Cluster")["enroll_count"].transform("max")
        counts["cluster_popularity"] = counts["enroll_count"] / max_counts.replace(0, 1)
        self.cluster_popularity = counts
        self._cluster_pop_lookup = {
            (int(r.Cluster), r.CourseID): float(r.cluster_popularity)
            for r in counts.itertuples()
        }

    def _content_score(self, user_row: pd.Series, course_row: pd.Series) -> float:
        """Score based on preferred category and level match."""
        cat_match = 1.0 if course_row["CourseCategory"] == user_row["PreferredCategory"] else 0.3
        level_match = 1.0 if course_row["CourseLevel"] == user_row["PreferredLevel"] else 0.5
        return (cat_match + level_match) / 2.0

    def _similarity_score(self, user_idx: int, course_id: str) -> float:
        """Find similar learners and score course by their enrollment overlap."""
        sims = self._similarity_matrix[user_idx]
        top_k = np.argsort(sims)[::-1][:20]
        score = 0.0
        for idx in top_k:
            similar_uid = self.profiles.iloc[idx]["UserID"]
            enrolled = self.user_courses.get(similar_uid, set())
            if course_id in enrolled:
                score = max(score, sims[idx])
        return score

    def _cluster_score(self, cluster_id: int, course_id: str) -> float:
        """Popularity of course within the learner's cluster."""
        return self._cluster_pop_lookup.get((cluster_id, course_id), 0.0)

    def recommend(
        self,
        user_id: str,
        top_k: int = 10,
        category_filter: Optional[str] = None,
        level_filter: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Generate top-K personalized course recommendations for a user.

        Parameters
        ----------
        user_id : str
            Target learner UserID.
        top_k : int
            Number of recommendations to return.
        category_filter, level_filter : optional str
            Optional filters to narrow candidate courses.

        Returns
        -------
        DataFrame with CourseID, course details, component scores, and final score.
        """
        if user_id not in self._user_index:
            return pd.DataFrame()

        user_idx = self._user_index[user_id]
        user_row = self.profiles.iloc[user_idx]
        cluster_id = int(self.cluster_labels[user_idx])
        enrolled = self.user_courses.get(user_id, set())

        candidates = self.courses[~self.courses["CourseID"].isin(enrolled)].copy()
        if category_filter and category_filter != "All":
            candidates = candidates[candidates["CourseCategory"] == category_filter]
        if level_filter and level_filter != "All":
            candidates = candidates[candidates["CourseLevel"] == level_filter]

        if candidates.empty:
            return pd.DataFrame()

        ratings = candidates["CourseRating"].max()
        ratings = ratings if ratings > 0 else 1.0

        results = []
        sims = self._similarity_matrix[user_idx]
        top_neighbors = np.argsort(sims)[::-1][:20]
        neighbor_courses = set()
        for idx in top_neighbors:
            neighbor_courses |= self.user_courses.get(
                self.profiles.iloc[idx]["UserID"], set()
            )

        for _, course in candidates.iterrows():
            cid = course["CourseID"]
            content = self._content_score(user_row, course)
            similarity = max((sims[idx] for idx in top_neighbors if cid in self.user_courses.get(self.profiles.iloc[idx]["UserID"], set())), default=0.0)
            cluster_pop = self._cluster_score(cluster_id, cid)
            rating_norm = course["CourseRating"] / ratings
            blended_sim = 0.7 * similarity + 0.3 * content

            final_score = (
                self.WEIGHT_SIMILARITY * blended_sim
                + self.WEIGHT_CLUSTER * cluster_pop
                + self.WEIGHT_RATING * rating_norm
            )

            results.append(
                {
                    "CourseID": course["CourseID"],
                    "CourseCategory": course["CourseCategory"],
                    "CourseType": course["CourseType"],
                    "CourseLevel": course["CourseLevel"],
                    "CourseRating": course["CourseRating"],
                    "ContentScore": round(content, 4),
                    "SimilarityScore": round(similarity, 4),
                    "ClusterPopularity": round(cluster_pop, 4),
                    "RatingScore": round(rating_norm, 4),
                    "RecommendationScore": round(final_score, 4),
                }
            )

        recs = pd.DataFrame(results).sort_values(
            "RecommendationScore", ascending=False
        ).head(top_k)
        return recs.reset_index(drop=True)


def build_recommender(
    profiles: pd.DataFrame,
    courses: pd.DataFrame,
    transactions: pd.DataFrame,
    feature_matrix: np.ndarray,
    cluster_labels: np.ndarray,
) -> HybridRecommender:
    """Factory function to create a HybridRecommender instance."""
    return HybridRecommender(
        profiles, courses, transactions, feature_matrix, cluster_labels
    )
