"""
Learner-level feature engineering for EduPro segmentation and recommendations.
"""

import numpy as np
import pandas as pd


LEVEL_ORDER = {"Beginner": 0, "Intermediate": 1, "Advanced": 2}


def _months_active(dates: pd.Series) -> float:
    """Compute span in months for enrollment frequency calculation."""
    if dates.empty:
        return 1.0
    span_days = (dates.max() - dates.min()).days
    return max(span_days / 30.44, 1.0)


def build_learner_profiles(
    users: pd.DataFrame,
    courses: pd.DataFrame,
    transactions: pd.DataFrame,
) -> pd.DataFrame:
    """
    Aggregate transaction and course data into learner-level feature profiles.

    Returns a DataFrame indexed by UserID with 13 engineered features plus demographics.
    """
    merged = transactions.merge(courses, on="CourseID", how="left")
    merged = merged.merge(users, on="UserID", how="left")

    profiles = []

    for user_id, group in merged.groupby("UserID"):
        total_enrolled = group["CourseID"].nunique()
        months = _months_active(group["TransactionDate"])
        enrollment_frequency = total_enrolled / months

        category_counts = group["CourseCategory"].value_counts()
        avg_courses_per_category = (
            category_counts.mean() if len(category_counts) > 0 else 0.0
        )
        preferred_category = (
            category_counts.index[0] if len(category_counts) > 0 else "Unknown"
        )

        level_counts = group["CourseLevel"].value_counts()
        preferred_level = (
            level_counts.index[0] if len(level_counts) > 0 else "Unknown"
        )

        avg_rating = group["CourseRating"].mean()
        avg_spending = group["Amount"].mean()
        total_spending = group["Amount"].sum()
        diversity_score = group["CourseCategory"].nunique()

        beginner = level_counts.get("Beginner", 0)
        intermediate = level_counts.get("Intermediate", 0)
        advanced = level_counts.get("Advanced", 0)
        total_levels = beginner + intermediate + advanced

        learning_depth_index = advanced / max(beginner, 1)
        beginner_ratio = beginner / max(total_levels, 1)
        intermediate_ratio = intermediate / max(total_levels, 1)
        advanced_ratio = advanced / max(total_levels, 1)

        user_row = users[users["UserID"] == user_id].iloc[0]

        profiles.append(
            {
                "UserID": user_id,
                "Age": user_row["Age"],
                "Gender": user_row["Gender"],
                "TotalCoursesEnrolled": total_enrolled,
                "EnrollmentFrequency": round(enrollment_frequency, 4),
                "AvgCoursesPerCategory": round(avg_courses_per_category, 4),
                "PreferredCategory": preferred_category,
                "PreferredLevel": preferred_level,
                "AvgCourseRatingEnrolled": round(avg_rating, 4) if pd.notna(avg_rating) else 0.0,
                "AvgSpending": round(avg_spending, 4),
                "TotalSpending": round(total_spending, 4),
                "DiversityScore": diversity_score,
                "LearningDepthIndex": round(learning_depth_index, 4),
                "BeginnerRatio": round(beginner_ratio, 4),
                "IntermediateRatio": round(intermediate_ratio, 4),
                "AdvancedRatio": round(advanced_ratio, 4),
            }
        )

    profiles_df = pd.DataFrame(profiles)

    # Include users with no transactions (zero-filled features)
    inactive = users[~users["UserID"].isin(profiles_df["UserID"])].copy()
    if not inactive.empty:
        inactive_rows = inactive.assign(
            TotalCoursesEnrolled=0,
            EnrollmentFrequency=0.0,
            AvgCoursesPerCategory=0.0,
            PreferredCategory="Unknown",
            PreferredLevel="Unknown",
            AvgCourseRatingEnrolled=0.0,
            AvgSpending=0.0,
            TotalSpending=0.0,
            DiversityScore=0,
            LearningDepthIndex=0.0,
            BeginnerRatio=0.0,
            IntermediateRatio=0.0,
            AdvancedRatio=0.0,
        )
        profiles_df = pd.concat([profiles_df, inactive_rows], ignore_index=True)

    return profiles_df


def get_feature_columns() -> dict:
    """Return numerical and categorical feature column names for modeling."""
    numerical = [
        "Age",
        "TotalCoursesEnrolled",
        "EnrollmentFrequency",
        "AvgCoursesPerCategory",
        "AvgCourseRatingEnrolled",
        "AvgSpending",
        "TotalSpending",
        "DiversityScore",
        "LearningDepthIndex",
        "BeginnerRatio",
        "IntermediateRatio",
        "AdvancedRatio",
    ]
    categorical = ["Gender", "PreferredCategory", "PreferredLevel"]
    return {"numerical": numerical, "categorical": categorical}
