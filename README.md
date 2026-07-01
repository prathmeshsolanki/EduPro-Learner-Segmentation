# EduPro Learner Segmentation & Personalized Course Recommendation System

A complete end-to-end Data Science project for learner behavior analysis, segmentation, and personalized course recommendations on the EduPro online learning platform.

## Project Overview

This system moves beyond demand forecasting to deliver **learner-centric personalization**:

- Understand learner behavior through engineered profiles
- Segment learners into meaningful groups using KMeans clustering
- Generate hybrid personalized course recommendations
- Visualize insights through an interactive Streamlit dashboard

## Project Structure

```
├── data/
│   ├── users.csv
│   ├── courses.csv
│   ├── transactions.csv
│   └── learner_profiles.csv
├── notebooks/
│   └── EDA.ipynb
├── models/
│   ├── kmeans.pkl
│   ├── scaler.pkl
│   ├── encoder.pkl
│   ├── preprocessor.pkl
│   └── artifacts.json
├── src/
│   ├── data_loader.py
│   ├── feature_engineering.py
│   ├── preprocessing.py
│   ├── clustering.py
│   ├── recommendation.py
│   └── evaluation.py
├── app.py
├── train_pipeline.py
├── requirements.txt
├── README.md
└── REPORT.md
```

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Place Dataset

Ensure `EduPro Online Platform.xlsx` is in the project root directory.

### 3. Train Models

```bash
python train_pipeline.py
```

This will:
- Load and clean data from Excel
- Export CSVs to `data/`
- Engineer 13 learner-level features
- Find optimal K via elbow + silhouette
- Train KMeans and save models to `models/`
- Evaluate the recommendation engine

### 4. Launch Streamlit Dashboard

```bash
streamlit run app.py
```

## Features Engineered

| Category | Feature | Description |
|----------|---------|-------------|
| Engagement | Total Courses Enrolled | Count of courses per learner |
| Engagement | Enrollment Frequency | Enrollments per month |
| Engagement | Avg Courses Per Category | Average category participation |
| Preference | Preferred Category | Most enrolled category |
| Preference | Preferred Level | Most frequent course level |
| Preference | Avg Course Rating | Mean rating of enrolled courses |
| Spending | Avg Spending | Mean transaction amount |
| Spending | Total Spending | Sum of all transactions |
| Diversity | Diversity Score | Unique categories explored |
| Depth | Learning Depth Index | Advanced / Beginner ratio |
| Depth | Beginner/Intermediate/Advanced Ratios | Level distribution |

## Recommendation Engine

Hybrid scoring combines three signals:

```
Score = 0.4 × Similar Learner Similarity
      + 0.3 × Cluster Popularity
      + 0.3 × Course Rating
```

## Dashboard Pages

1. **Dashboard Home** — Platform KPIs and demographic/behavior charts
2. **Learner Profile Explorer** — Individual learner deep-dive
3. **Cluster Visualization** — PCA plot, dendrogram, segment summaries
4. **Personalized Recommendations** — Top-10 courses with score breakdown
5. **Segment Comparison** — Side-by-side cluster analysis

## Evaluation Metrics

**Clustering:** Silhouette Score, Davies-Bouldin Index, Calinski-Harabasz Index

**Recommendations:** Precision@10, Recall@10 (hold-out evaluation)

## Tech Stack

Python · Pandas · NumPy · Scikit-Learn · SciPy · Plotly · Streamlit · Joblib · Matplotlib · Seaborn

## License

MIT License — for educational and research purposes.
