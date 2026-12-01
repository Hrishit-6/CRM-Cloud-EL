"""
ML Training Pipeline for CRM Lead Conversion Prediction.

Workflow:
1. Load dataset (generates if missing).
2. Data cleaning (remove duplicates, enforce numeric bounds, drop rows missing target).
3. Split into train/test sets BEFORE preprocessing to prevent data leakage.
4. Build Scikit-learn Pipeline:
   - Imputation + Scaling + OneHotEncoding inside ColumnTransformer
   - Feature selection (SelectFromModel using L1/RandomForest importance)
   - Train Logistic Regression and Random Forest Classifier
5. Evaluate both models (Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix).
6. Select best model by ROC-AUC and persist via Joblib + JSON metrics report.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble._forest import RandomForestClassifier
from sklearn.feature_selection import SelectFromModel
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from generate_dataset import generate_dataset

CATEGORICAL_FEATURES = [
    "lead_source",
    "customer_type",
    "previous_campaign_response",
]
NUMERIC_FEATURES = [
    "engagement_score",
    "previous_interactions",
    "expected_deal_value",
    "days_since_creation",
    "days_since_last_contact",
]
ALL_FEATURES = CATEGORICAL_FEATURES + NUMERIC_FEATURES
TARGET_COLUMN = "converted"


def load_and_clean_data(csv_path: Path) -> tuple[pd.DataFrame, dict]:
    if not csv_path.exists():
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        df_gen = generate_dataset()
        df_gen.to_csv(csv_path, index=False)

    raw_df = pd.read_csv(csv_path)
    raw_rows = len(raw_df)
    missing_before = {col: int(raw_df[col].isna().sum()) for col in ALL_FEATURES}

    # Clean: drop exact duplicates and rows with missing target
    df = raw_df.drop_duplicates().dropna(subset=[TARGET_COLUMN]).copy()
    df[TARGET_COLUMN] = df[TARGET_COLUMN].astype(int)

    # Clamp numeric bounds without fitting any statistics on test data
    df["engagement_score"] = df["engagement_score"].clip(lower=0, upper=100)
    df["previous_interactions"] = df["previous_interactions"].clip(lower=0)
    df["expected_deal_value"] = df["expected_deal_value"].clip(lower=0)
    df["days_since_creation"] = df["days_since_creation"].clip(lower=0)
    df["days_since_last_contact"] = df["days_since_last_contact"].clip(lower=0)

    cleaning_summary = {
        "raw_rows": raw_rows,
        "cleaned_rows": len(df),
        "duplicates_removed": raw_rows - len(df),
        "missing_values_handled_in_pipeline": missing_before,
        "positive_rate": round(float(df[TARGET_COLUMN].mean()), 4),
    }
    return df, cleaning_summary


def build_preprocessor() -> ColumnTransformer:
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ]
    )


def evaluate_model(model: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> dict:
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]
    cm = confusion_matrix(y_test, y_pred)
    return {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "confusion_matrix": {
            "tn": int(cm[0, 0]),
            "fp": int(cm[0, 1]),
            "fn": int(cm[1, 0]),
            "tp": int(cm[1, 1]),
        },
    }


def extract_selected_features(pipeline: Pipeline) -> list[dict]:
    preprocessor = pipeline.named_steps["preprocessor"]
    selector = pipeline.named_steps["feature_selector"]
    feature_names = preprocessor.get_feature_names_out()
    support = selector.get_support()
    classifier = pipeline.named_steps["classifier"]

    selected_names = feature_names[support]
    if hasattr(classifier, "feature_importances_"):
        importances = classifier.feature_importances_
    elif hasattr(classifier, "coef_"):
        importances = np.abs(classifier.coef_[0])
    else:
        importances = np.zeros(len(selected_names))

    features = [
        {"feature": str(name), "importance": round(float(imp), 4)}
        for name, imp in zip(selected_names, importances)
    ]
    features.sort(key=lambda x: x["importance"], reverse=True)
    return features[:12]


def train_and_select_model() -> dict:
    base_dir = Path(__file__).resolve().parent
    csv_path = base_dir / "data" / "crm_leads_dataset.csv"
    artifacts_dir = base_dir / "artifacts"
    artifacts_dir.mkdir(parents=True, exist_ok=True)

    df, cleaning_summary = load_and_clean_data(csv_path)
    X = df[ALL_FEATURES]
    y = df[TARGET_COLUMN]

    # Strict train/test split before any fitting -> zero data leakage
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, stratify=y, random_state=42
    )

    candidates = {
        "LogisticRegression": Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                (
                    "feature_selector",
                    SelectFromModel(
                        LogisticRegression(
                            penalty="l1",
                            solver="liblinear",
                            C=0.5,
                            random_state=42,
                        ),
                        threshold="median",
                    ),
                ),
                (
                    "classifier",
                    LogisticRegression(
                        max_iter=1000,
                        class_weight="balanced",
                        random_state=42,
                    ),
                ),
            ]
        ),
        "RandomForestClassifier": Pipeline(
            steps=[
                ("preprocessor", build_preprocessor()),
                (
                    "feature_selector",
                    SelectFromModel(
                        RandomForestClassifier(
                            n_estimators=100,
                            max_depth=8,
                            random_state=42,
                        ),
                        threshold="0.5*mean",
                    ),
                ),
                (
                    "classifier",
                    RandomForestClassifier(
                        n_estimators=220,
                        max_depth=10,
                        min_samples_leaf=4,
                        class_weight="balanced",
                        random_state=42,
                    ),
                ),
            ]
        ),
    }

    evaluation_results = {}
    trained_pipelines = {}

    for name, pipeline in candidates.items():
        pipeline.fit(X_train, y_train)
        metrics = evaluate_model(pipeline, X_test, y_test)
        metrics["top_features"] = extract_selected_features(pipeline)
        evaluation_results[name] = metrics
        trained_pipelines[name] = pipeline

    # Select best model primarily by ROC-AUC, tie-break by F1-score
    best_model_name = max(
        evaluation_results.keys(),
        key=lambda m: (
            evaluation_results[m]["roc_auc"],
            evaluation_results[m]["f1_score"],
        ),
    )
    best_pipeline = trained_pipelines[best_model_name]

    model_version = "1.0.0"
    model_bundle = {
        "pipeline": best_pipeline,
        "model_name": best_model_name,
        "model_version": model_version,
        "features": ALL_FEATURES,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }

    model_path = artifacts_dir / "lead_conversion_model.joblib"
    joblib.dump(model_bundle, model_path)

    report = {
        "selected_model": best_model_name,
        "model_version": model_version,
        "trained_at": model_bundle["trained_at"],
        "dataset": {
            "source": "Synthetic CRM Lead Conversion Dataset (ml/data/crm_leads_dataset.csv)",
            "proxy_note": (
                "Aligned directly with CRM pipeline features. If substituting UCI Bank Marketing "
                "dataset, note that its target represents term-deposit subscription (a marketing proxy), "
                "not direct B2B/B2C CRM deal conversion."
            ),
            "train_rows": len(X_train),
            "test_rows": len(X_test),
            **cleaning_summary,
        },
        "models": evaluation_results,
        "priority_thresholds": {
            "high_min": 75,
            "medium_min": 40,
            "note": "Configurable demonstration thresholds, not guaranteed business outcomes.",
        },
    }

    metrics_path = artifacts_dir / "model_metrics.json"
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Best model selected: {best_model_name}")
    for m_name, m_metrics in evaluation_results.items():
        print(
            f"  {m_name}: Accuracy={m_metrics['accuracy']}, "
            f"Precision={m_metrics['precision']}, Recall={m_metrics['recall']}, "
            f"F1={m_metrics['f1_score']}, ROC-AUC={m_metrics['roc_auc']}"
        )
    print(f"Saved model -> {model_path}")
    print(f"Saved metrics -> {metrics_path}")
    return report


if __name__ == "__main__":
    train_and_select_model()
