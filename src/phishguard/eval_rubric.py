import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline

SEED = 42
np.random.seed(SEED)


def fpr_score(y_true, y_pred):
    fp = np.sum((y_true == 0) & (y_pred == 1))
    tn = np.sum((y_true == 0) & (y_pred == 0))
    return float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0


def subgroup_recall_gap(df_eval, y_true, y_pred, col):
    if col not in df_eval.columns:
        return None
    recalls = {}
    for val, grp in df_eval.groupby(col):
        idx_pos = df_eval.index.get_indexer(grp.index)
        yt = np.asarray(y_true)[idx_pos]
        yp = np.asarray(y_pred)[idx_pos]
        pos = yt == 1
        if np.sum(pos) > 0:
            recalls[str(val)] = float(recall_score(yt[pos], yp[pos], zero_division=0))
    if len(recalls) < 2:
        return {"by_group": recalls, "gap_pp": None}
    gap_pp = (max(recalls.values()) - min(recalls.values())) * 100.0
    return {"by_group": recalls, "gap_pp": round(gap_pp, 2)}


def load_table(path: Path) -> pd.DataFrame:
    suffix = "".join(path.suffixes).lower()
    if suffix.endswith(".jsonl.gz") or path.suffix.lower() == ".jsonl":
        return pd.read_json(path, lines=True, compression="infer")
    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


def find_text_and_label_cols(df: pd.DataFrame):
    text_candidates = ["text", "body", "content", "email_text", "message", "subject_body"]
    label_candidates = ["label", "target", "is_phishing", "y", "class"]
    text_col = next((c for c in text_candidates if c in df.columns), None)
    label_col = next((c for c in label_candidates if c in df.columns), None)
    if not text_col or not label_col:
        raise ValueError(f"Columnas encontradas: {list(df.columns)}. Indica cuales son texto y etiqueta.")
    return text_col, label_col


def main():
    out_dir = Path("experiments")
    out_dir.mkdir(exist_ok=True)
    dedup_path = Path("data/processed/emails_dedup.jsonl.gz")

    if not dedup_path.exists():
        raise FileNotFoundError(f"No se encontro {dedup_path}")

    df = load_table(dedup_path)
    text_col, label_col = find_text_and_label_cols(df)

    if "split" in df.columns:
        train_df = df[df["split"].astype(str).str.lower().isin(["train", "entrenamiento"])].copy()
        test_df = df[df["split"].astype(str).str.lower().isin(["test", "prueba"])].copy()
    else:
        train_df, temp_df = train_test_split(
            df, test_size=0.30, stratify=df[label_col], random_state=SEED
        )
        _, test_df = train_test_split(
            temp_df, test_size=0.50, stratify=temp_df[label_col], random_state=SEED
        )

    for d in (train_df, test_df):
        if "has_url" not in d.columns:
            d["has_url"] = d[text_col].astype(str).str.contains(
                r"https?://|www\.", case=False, regex=True
            ).map({True: "con_url", False: "sin_url"})

    X_tr = train_df[text_col].fillna("").astype(str)
    y_tr = train_df[label_col].astype(int).to_numpy()
    X_te = test_df[text_col].fillna("").astype(str)
    y_te = test_df[label_col].astype(int).to_numpy()

    models = {
        "B1_tfidf_logreg": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=15000, ngram_range=(1, 2))),
            ("clf", LogisticRegression(max_iter=1000, random_state=SEED)),
        ]),
        "RandomForest": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=8000, ngram_range=(1, 2))),
            ("clf", RandomForestClassifier(n_estimators=150, n_jobs=-1, random_state=SEED)),
        ]),
        "GradientBoosting": Pipeline([
            ("tfidf", TfidfVectorizer(max_features=5000, ngram_range=(1, 1))),
            ("clf", GradientBoostingClassifier(random_state=SEED)),
        ]),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    rows = []
    extra_metrics = {}

    for name, pipe in models.items():
        cv_f1 = cross_val_score(pipe, X_tr, y_tr, cv=cv, scoring="f1", n_jobs=-1)
        pipe.fit(X_tr, y_tr)

        t0 = time.perf_counter()
        probs_te = pipe.predict_proba(X_te)[:, 1]
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        ms_per_email = elapsed_ms / max(len(X_te), 1)

        preds_te = (probs_te >= 0.5).astype(int)
        auc_te = float(roc_auc_score(y_te, probs_te))

        rows.append({
            "model": name,
            "cv5_f1_mean": round(float(cv_f1.mean()), 4),
            "cv5_f1_std": round(float(cv_f1.std()), 4),
            "test_recall": round(float(recall_score(y_te, preds_te, zero_division=0)), 4),
            "test_precision": round(float(precision_score(y_te, preds_te, zero_division=0)), 4),
            "test_fpr": round(fpr_score(y_te, preds_te), 4),
            "test_f1": round(float(f1_score(y_te, preds_te, zero_division=0)), 4),
            "test_auc": round(auc_te, 4),
            "ms_per_email_M7": round(ms_per_email, 3),
        })

        extra_metrics[name] = {
            "M6_source_gap": subgroup_recall_gap(test_df, y_te, preds_te, "source"),
            "M6_url_gap": subgroup_recall_gap(test_df, y_te, preds_te, "has_url"),
            "M7_ms_per_email": round(ms_per_email, 3),
        }

    df_res = pd.DataFrame(rows)
    df_res.to_csv(out_dir / "rubric_comparison_test.csv", index=False)
    with open(out_dir / "rubric_m6_m7.json", "w", encoding="utf-8") as f:
        json.dump(extra_metrics, f, indent=2, ensure_ascii=False)

    print(df_res.to_string(index=False))
    print("\nM6 y M7 guardados en experiments/rubric_m6_m7.json")


if __name__ == "__main__":
    main()
