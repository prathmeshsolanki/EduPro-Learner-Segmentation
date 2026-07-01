"""
Reusable preprocessing pipeline with StandardScaler and OneHotEncoder.
"""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.feature_engineering import get_feature_columns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"


def build_preprocessor(
    numerical_cols: list = None,
    categorical_cols: list = None,
) -> ColumnTransformer:
    """Build a ColumnTransformer with scaling and one-hot encoding."""
    cols = get_feature_columns()
    numerical_cols = numerical_cols or cols["numerical"]
    categorical_cols = categorical_cols or cols["categorical"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), numerical_cols),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical_cols,
            ),
        ],
        remainder="drop",
    )
    return preprocessor


def fit_transform_profiles(profiles: pd.DataFrame) -> tuple:
    """
    Fit preprocessor on learner profiles and return transformed matrix.

    Returns
    -------
    X_transformed, preprocessor, feature_names
    """
    cols = get_feature_columns()
    preprocessor = build_preprocessor()
    X = profiles[cols["numerical"] + cols["categorical"]]
    X_transformed = preprocessor.fit_transform(X)

    num_names = cols["numerical"]
    cat_encoder = preprocessor.named_transformers_["cat"]
    cat_names = list(cat_encoder.get_feature_names_out(cols["categorical"]))
    feature_names = num_names + cat_names

    return X_transformed, preprocessor, feature_names


def save_preprocessor(preprocessor: ColumnTransformer, models_dir: Path = MODELS_DIR) -> None:
    """Save scaler, encoder, and full pipeline separately."""
    models_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(preprocessor, models_dir / "preprocessor.pkl")
    joblib.dump(
        preprocessor.named_transformers_["num"],
        models_dir / "scaler.pkl",
    )
    joblib.dump(
        preprocessor.named_transformers_["cat"],
        models_dir / "encoder.pkl",
    )


def load_preprocessor(models_dir: Path = MODELS_DIR) -> ColumnTransformer:
    """Load the saved preprocessing pipeline."""
    return joblib.load(models_dir / "preprocessor.pkl")


def transform_profiles(
    profiles: pd.DataFrame,
    preprocessor: ColumnTransformer = None,
) -> np.ndarray:
    """Transform profiles using a fitted preprocessor."""
    if preprocessor is None:
        preprocessor = load_preprocessor()
    cols = get_feature_columns()
    X = profiles[cols["numerical"] + cols["categorical"]]
    return preprocessor.transform(X)
