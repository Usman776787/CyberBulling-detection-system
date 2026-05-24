"""
CyberShield AI — Model Trainer v1.0
=====================================
Trains 3 classifiers: Logistic Regression, Naive Bayes, Random Forest
Saves metrics to MySQL database.

Dataset CSV format required:
  Column 'text'  — the message text
  Column 'label' — 1 = cyberbullying, 0 = safe
              (or 'bully'/'cyberbullying' = 1, 'safe'/'not_cyberbullying' = 0)

Public datasets to use:
  - Kaggle: "Cyberbullying Classification" (dataset.csv)
  - Kaggle: "Twitter Cyberbullying Dataset"
  - HuggingFace: cardiffnlp/tweet_eval (hate detection)

Run:  python train_model.py
"""
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report
import joblib, os, sys
import pymysql
import pymysql.cursors
from datetime import datetime

DATASET_FILE = "dataset.csv"
TEXT_COL  = "text"       # Column name for message text in your CSV
LABEL_COL = "label"      # Column name for label in your CSV
# Mapping: adjust if your labels differ
LABEL_MAP = {
    "1": 1, "0": 0,
    "bully": 1, "cyberbullying": 1, "toxic": 1, "hate": 1,
    "safe": 0, "not_cyberbullying": 0, "non_toxic": 0, "not_hate": 0,
    "true": 1, "false": 0,
}

# ── MySQL config (must match backend.py) ──────────────────────────────────────
DB_CONFIG = {
    "host":        "localhost",
    "port":        3306,
    "user":        "cs_user",
    "password":    "your_password",
    "database":    "cybershield",
    "charset":     "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

def save_metrics(name, acc, prec, rec, f1):
    try:
        conn = pymysql.connect(**DB_CONFIG)
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO classifier_metrics
                        (name, accuracy, precision_score, recall, f1_score, trained_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON DUPLICATE KEY UPDATE
                        accuracy        = VALUES(accuracy),
                        precision_score = VALUES(precision_score),
                        recall          = VALUES(recall),
                        f1_score        = VALUES(f1_score),
                        trained_at      = VALUES(trained_at)
                """, (name, round(acc*100, 2), round(prec*100, 2),
                      round(rec*100, 2), round(f1*100, 2), datetime.now().isoformat()))
            conn.commit()
            print(f"  ✅ Metrics saved to MySQL for {name}")
        finally:
            conn.close()
    except Exception as e:
        print(f"  ⚠️  Could not save metrics to MySQL: {e}")

def show(name, y_test, y_pred):
    acc  = accuracy_score(y_test, y_pred)
    prec = precision_score(y_test, y_pred, zero_division=0)
    rec  = recall_score(y_test, y_pred, zero_division=0)
    f1   = f1_score(y_test, y_pred, zero_division=0)
    print(f"\n{'─'*55}\n  {name}\n{'─'*55}")
    print(f"  Accuracy:{acc*100:.2f}%  Precision:{prec*100:.2f}%  Recall:{rec*100:.2f}%  F1:{f1*100:.2f}%")
    print(classification_report(y_test, y_pred, target_names=["SAFE", "CYBERBULLYING"]))
    save_metrics(name, acc, prec, rec, f1)
    return acc, prec, rec, f1

def main():
    if not os.path.exists(DATASET_FILE):
        print(f"❌ {DATASET_FILE} not found.")
        print(f"\n  📥 Download a dataset:")
        print(f"     https://www.kaggle.com/datasets/andrewmvd/cyberbullying-classification")
        print(f"     Rename your CSV to '{DATASET_FILE}' and adjust TEXT_COL / LABEL_COL above.")
        sys.exit(1)

    print(f"📂 Loading {DATASET_FILE}...")
    df = pd.read_csv(DATASET_FILE)
    print(f"  Columns found: {list(df.columns)}")

    # Try to find text and label columns
    if TEXT_COL not in df.columns:
        # Try common alternatives
        for alt in ["tweet_text", "message", "content", "comment", "text_"]:
            if alt in df.columns:
                print(f"  ⚠️  '{TEXT_COL}' not found, using '{alt}' instead")
                df = df.rename(columns={alt: TEXT_COL})
                break
    if LABEL_COL not in df.columns:
        for alt in ["cyberbullying_type", "toxic", "is_bully", "class", "target"]:
            if alt in df.columns:
                print(f"  ⚠️  '{LABEL_COL}' not found, using '{alt}' instead")
                df = df.rename(columns={alt: LABEL_COL})
                break

    df = df[[TEXT_COL, LABEL_COL]].dropna()
    df["lm"] = df[LABEL_COL].astype(str).str.strip().str.lower().map(LABEL_MAP)

    # If not mapped, try numeric conversion
    df["lm"] = df["lm"].fillna(df[LABEL_COL].apply(lambda x: 1 if float(x) > 0 else 0 if str(x).replace('.','').isdigit() else None))
    df = df.dropna(subset=["lm"])
    df["lm"] = df["lm"].astype(int)

    print(f"  Rows:{len(df):,}  CYBERBULLYING:{df['lm'].sum():,}  SAFE:{(df['lm']==0).sum():,}")
    if len(df) < 100:
        print("⚠️  Very small dataset. Consider using a larger public dataset.")

    X_train, X_test, y_train, y_test = train_test_split(
        df[TEXT_COL], df["lm"], test_size=0.2, random_state=42, stratify=df["lm"])
    print(f"  Train:{len(X_train):,}  Test:{len(X_test):,}")

    print("\n🔢 Vectorising with TF-IDF...")
    vec = TfidfVectorizer(
        max_features=20000,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=2,
        strip_accents="unicode"
    )
    Xtr = vec.fit_transform(X_train)
    Xte = vec.transform(X_test)

    results = {}
    for name, clf in [
        ("Logistic Regression", LogisticRegression(max_iter=1000, C=1.0, solver="lbfgs")),
        ("Naive Bayes",         MultinomialNB(alpha=0.1)),
        ("Random Forest",       RandomForestClassifier(n_estimators=150, random_state=42, n_jobs=-1, max_depth=25)),
    ]:
        print(f"\n🤖 Training {name}...")
        clf.fit(Xtr, y_train)
        r = show(name, y_test, clf.predict(Xte))
        results[name] = r
        fname = f"model_{'lr' if 'Logistic' in name else 'nb' if 'Bayes' in name else 'rf'}.pkl"
        joblib.dump(clf, fname)
        print(f"  ✅ Saved {fname}")

    joblib.dump(vec, "vectorizer.pkl")
    print("\n  ✅ Saved vectorizer.pkl")

    print(f"\n{'═'*55}\n  COMPARISON\n{'═'*55}")
    best = max(results, key=lambda k: results[k][0])
    for n, (acc, prec, rec, f1) in results.items():
        print(f"  {'⭐' if n==best else '  '} {n:<22} Acc:{acc*100:.1f}% F1:{f1*100:.1f}%")
    print(f"\n✅ Best model: {best}")
    print("▶ uvicorn backend:app --reload --port 5000\n")

if __name__ == "__main__":
    main()
