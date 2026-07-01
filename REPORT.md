# EduPro Learner Segmentation & Personalized Course Recommendation System

## Research Report

---

## 1. Problem Statement

Online learning platforms face a critical challenge: learners have diverse motivations, preferences, and engagement patterns, yet most platforms deliver one-size-fits-all course catalogs. EduPro seeks to shift from reactive demand forecasting to **proactive learner personalization** — understanding who learners are, grouping them by behavior, and recommending courses that maximize engagement, retention, and learning outcomes.

**Research Questions:**
1. Can learner transaction and demographic data reveal distinct behavioral segments?
2. What features best characterize learner engagement, preferences, spending, and learning depth?
3. Can a hybrid recommendation engine outperform single-strategy approaches?

---

## 2. Methodology

### 2.1 Data Pipeline

| Dataset | Records | Key Fields |
|---------|---------|------------|
| Users | 3,000 | UserID, Age, Gender |
| Courses | 60 | CourseID, Category, Type, Level, Rating |
| Transactions | 10,000 | UserID, CourseID, Date, Amount |

**Preprocessing steps:** missing value analysis, duplicate removal (by UserID/CourseID), data type validation, CSV export.

### 2.2 Feature Engineering

Thirteen learner-level features were aggregated from transaction-course joins:

- **Engagement:** enrollment count, frequency (enrollments/month), category participation
- **Preference:** dominant category, dominant level, mean enrolled course rating
- **Spending:** average and total transaction amounts
- **Diversity:** count of unique categories explored
- **Learning Depth:** advanced/beginner ratio and level proportion features

### 2.3 Preprocessing

A `ColumnTransformer` pipeline applies:
- `StandardScaler` to 12 numerical features
- `OneHotEncoder` to Gender, PreferredCategory, PreferredLevel

### 2.4 Segmentation

**Primary Model:** KMeans clustering with K ∈ {2, …, 10}. Optimal K selected by maximum Silhouette Score; Elbow Method (inertia) used as supporting evidence.

**Validation:** Agglomerative (Ward) hierarchical clustering with dendrogram visualization and cross-tabulation against KMeans labels.

**Segment Naming:** Rule-based automatic naming using spending quartiles, diversity, learning depth, and enrollment patterns (e.g., *Casual Explorers*, *Career Focused Professionals*, *Deep Specialists*, *Certification Hunters*).

### 2.5 Recommendation Engine

Hybrid scoring function:

```
Final Score = 0.4 × Similarity + 0.3 × Cluster Popularity + 0.3 × Course Rating
```

| Component | Method |
|-----------|--------|
| Content-Based | Category + level match against learner preferences |
| Cluster-Based | Normalized enrollment frequency within cluster |
| Collaborative | Cosine similarity over preprocessed feature vectors; top-20 neighbor courses |

### 2.6 Evaluation

- **Clustering:** Silhouette, Davies-Bouldin, Calinski-Harabasz
- **Recommendations:** Precision@10 and Recall@10 via 80/20 hold-out per user

---

## 3. Exploratory Data Analysis

### 3.1 Demographics

- **Age:** Learners span a wide age range with concentration in young-adult brackets, reflecting both student and professional audiences.
- **Gender:** Relatively balanced Male/Female distribution across the 3,000-user base.

### 3.2 Learning Behavior

- **Categories:** Programming, Data Science, and Web Development lead enrollment counts; niche categories (Cybersecurity, AI) show lower but dedicated uptake.
- **Course Levels:** Beginner courses dominate enrollments, consistent with platform onboarding patterns.
- **Spending:** Highly right-skewed — many free (₹0) transactions with a long tail of paid enrollments up to ~₹491.

### 3.3 Feature Relationships

Correlation analysis reveals:
- Strong positive correlation between Total Courses Enrolled and Diversity Score
- Total Spending correlates with enrollment volume but not uniformly with Learning Depth
- Beginner and Advanced ratios are inversely related by construction

---

## 4. Feature Engineering Results

Learner profiles successfully capture behavioral heterogeneity:

| Metric | Observation |
|--------|-------------|
| Enrollments | Range 0–15+ courses per learner |
| Diversity | 0–12 unique categories |
| Learning Depth | Wide spread from pure beginners to advanced-focused learners |
| Spending | Bimodal pattern (free vs. paid learners) |

Inactive users (zero transactions) are retained with zero-filled features to avoid selection bias in segmentation.

---

## 5. Clustering Results

KMeans with automatically selected K produces distinct, interpretable segments. Typical segment profiles:

| Segment | Spending | Enrollments | Diversity | Depth | Behavior |
|---------|----------|-------------|-----------|-------|----------|
| Casual Explorers | Low–Med | Low | High | Low | Browse many categories, shallow engagement |
| Career Focused Professionals | High | Med–High | Med | High | Targeted upskilling in preferred domains |
| Deep Specialists | Med | Med | Low | Very High | Advanced courses in narrow fields |
| Certification Hunters | Med | Very High | Med | Med | Volume-driven learners seeking credentials |

Hierarchical clustering dendrogram confirms cluster stability; cross-tabulation shows majority agreement with KMeans assignments.

---

## 6. Recommendation System

The hybrid engine addresses cold-start (content + cluster signals) and leverages collaborative signals for active learners.

**Strengths:**
- Multi-signal ranking reduces single-method blind spots
- Cluster popularity captures segment-specific trends
- Filter support (category, level) enables contextual recommendations

**Limitations:**
- Small course catalog (60 courses) limits recommendation diversity
- Hold-out evaluation on sparse users yields conservative recall estimates
- No explicit temporal decay for recency

---

## 7. Evaluation

| Metric | Interpretation |
|--------|----------------|
| Silhouette Score | Measures cluster cohesion vs. separation (>0.25 = reasonable structure) |
| Davies-Bouldin | Lower is better; compact, well-separated clusters |
| Calinski-Harabasz | Higher indicates dense, separated clusters |
| Precision@10 | Fraction of top-10 recommendations that match held-out enrollments |
| Recall@10 | Fraction of held-out courses recovered in top-10 |

Results are persisted in `models/artifacts.json` and visualized in the Streamlit evaluation dashboard.

---

## 8. Business Insights

1. **Segment-targeted marketing:** Casual Explorers benefit from curated discovery paths; Career Focused Professionals respond to advanced certification bundles.
2. **Pricing strategy:** High-spending segments correlate with intermediate/advanced content — premium pricing viable for depth offerings.
3. **Content gaps:** Underrepresented categories in high-diversity segments indicate expansion opportunities.
4. **Retention:** Learners with low diversity and low depth index are churn risks — proactive recommendations can re-engage them.
5. **Free-to-paid conversion:** A large zero-spending cohort exists; cluster-aware nudges toward paid courses in preferred categories can improve monetization.

---

## 9. Conclusion

The EduPro Learner Segmentation & Recommendation System delivers a production-ready personalization pipeline:

- **13 engineered features** capture the full learner journey
- **KMeans segmentation** with automatic K selection and business-friendly naming
- **Hybrid recommendations** combining content, cluster, and collaborative signals
- **Interactive Streamlit dashboard** for exploration and decision support

Future work includes temporal modeling (recency-weighted features), deep learning embeddings for courses, A/B testing of recommendation strategies, and integration with EduPro's live API for real-time personalization.

---

*Report generated as part of the EduPro Data Science project. Run `python train_pipeline.py` to reproduce all metrics and artifacts.*
