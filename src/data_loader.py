"""
Data loading, cleaning, and validation for EduPro platform datasets.
"""

from pathlib import Path
from typing import Dict, Tuple

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
EXCEL_PATH = PROJECT_ROOT / "EduPro Online Platform.xlsx"

USERS_COLS = ["UserID", "Age", "Gender"]
COURSES_COLS = [
    "CourseID",
    "CourseCategory",
    "CourseType",
    "CourseLevel",
    "CourseRating",
]
TRANSACTIONS_COLS = ["UserID", "CourseID", "TransactionDate", "Amount"]


def load_raw_excel(excel_path: Path = EXCEL_PATH) -> Dict[str, pd.DataFrame]:
    """Load raw sheets from the EduPro Excel workbook."""
    users = pd.read_excel(excel_path, sheet_name="Users")[USERS_COLS]
    courses = pd.read_excel(excel_path, sheet_name="Courses")[COURSES_COLS]
    transactions = pd.read_excel(excel_path, sheet_name="Transactions")[
        TRANSACTIONS_COLS
    ]
    return {"users": users, "courses": courses, "transactions": transactions}


def analyze_missing_values(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Return missing-value counts and percentages per column."""
    missing = df.isnull().sum()
    pct = (missing / len(df) * 100).round(2)
    report = pd.DataFrame({"dataset": name, "missing_count": missing, "missing_pct": pct})
    return report[report["missing_count"] > 0]


def validate_dtypes(
    users: pd.DataFrame,
    courses: pd.DataFrame,
    transactions: pd.DataFrame,
) -> None:
    """Validate and coerce expected data types."""
    users["UserID"] = users["UserID"].astype(str)
    users["Age"] = pd.to_numeric(users["Age"], errors="coerce").astype("Int64")
    users["Gender"] = users["Gender"].astype(str)

    courses["CourseID"] = courses["CourseID"].astype(str)
    for col in ["CourseCategory", "CourseType", "CourseLevel"]:
        courses[col] = courses[col].astype(str)
    courses["CourseRating"] = pd.to_numeric(courses["CourseRating"], errors="coerce")

    transactions["UserID"] = transactions["UserID"].astype(str)
    transactions["CourseID"] = transactions["CourseID"].astype(str)
    transactions["TransactionDate"] = pd.to_datetime(
        transactions["TransactionDate"], errors="coerce"
    )
    transactions["Amount"] = pd.to_numeric(transactions["Amount"], errors="coerce")


def remove_duplicates(
    users: pd.DataFrame,
    courses: pd.DataFrame,
    transactions: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Remove duplicate rows; keep first occurrence."""
    users = users.drop_duplicates(subset=["UserID"], keep="first")
    courses = courses.drop_duplicates(subset=["CourseID"], keep="first")
    transactions = transactions.drop_duplicates(
        subset=["UserID", "CourseID", "TransactionDate", "Amount"], keep="first"
    )
    return users, courses, transactions


def generate_summary_statistics(
    users: pd.DataFrame,
    courses: pd.DataFrame,
    transactions: pd.DataFrame,
) -> Dict[str, pd.DataFrame]:
    """Generate descriptive statistics for all datasets."""
    return {
        "users_numeric": users.describe(include="number"),
        "users_categorical": users.describe(include="object"),
        "courses_numeric": courses.describe(include="number"),
        "courses_categorical": courses.describe(include="object"),
        "transactions_numeric": transactions.describe(include="number"),
        "transactions_categorical": transactions.describe(include="object"),
    }


def load_and_clean_data(
    excel_path: Path = EXCEL_PATH,
    save_csv: bool = True,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, Dict]:
    """
    Full data loading pipeline: load, validate, deduplicate, and optionally save CSVs.

    Returns
    -------
    users, courses, transactions, metadata dict with missing-value and summary reports.
    """
    raw = load_raw_excel(excel_path)
    users, courses, transactions = raw["users"], raw["courses"], raw["transactions"]

    missing_reports = pd.concat(
        [
            analyze_missing_values(users, "users"),
            analyze_missing_values(courses, "courses"),
            analyze_missing_values(transactions, "transactions"),
        ],
        ignore_index=True,
    )

    validate_dtypes(users, courses, transactions)

    # Drop rows with critical missing values
    users = users.dropna(subset=["UserID", "Age"])
    courses = courses.dropna(subset=["CourseID", "CourseCategory", "CourseLevel"])
    transactions = transactions.dropna(
        subset=["UserID", "CourseID", "TransactionDate"]
    )

    users, courses, transactions = remove_duplicates(users, courses, transactions)

    summaries = generate_summary_statistics(users, courses, transactions)

    if save_csv:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        users.to_csv(DATA_DIR / "users.csv", index=False)
        courses.to_csv(DATA_DIR / "courses.csv", index=False)
        transactions.to_csv(DATA_DIR / "transactions.csv", index=False)

    metadata = {
        "missing_reports": missing_reports,
        "summaries": summaries,
        "shapes": {
            "users": users.shape,
            "courses": courses.shape,
            "transactions": transactions.shape,
        },
    }
    return users, courses, transactions, metadata


def load_csv_data(data_dir: Path = DATA_DIR) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load preprocessed CSV files from the data directory."""
    users = pd.read_csv(data_dir / "users.csv", dtype={"UserID": str})
    courses = pd.read_csv(data_dir / "courses.csv", dtype={"CourseID": str})
    transactions = pd.read_csv(data_dir / "transactions.csv", dtype={"UserID": str, "CourseID": str})
    transactions["TransactionDate"] = pd.to_datetime(transactions["TransactionDate"])
    return users, courses, transactions
