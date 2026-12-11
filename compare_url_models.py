"""مقارنة موديلات الروابط + تأثير الخصائص المتحيزة.

بيجرّب:
  - 3 موديلات: Random Forest (الأساسي) / Logistic Regression / HistGradientBoosting
  - مجموعتين خصائص:
      all     : كل الخصائص
      no_bias : من غير is_https و n_slashes و path_len (دول أكتر خصائص بتعتمد عليها الداتا بشكل متحيز)
  - التقسيم بالدومين: نفس الدومين مش في التدريب والاختبار.
  - تجربة على روابط مصرية سليمة ومقلدة (DEMO في train_url.py).

تشغيل:
  py -3.12 compare_url_models.py --csv "data set url\\PhiUSIIL_Phishing_URL_Dataset.csv"
  py -3.12 compare_url_models.py --csv "..." --sample 60000     (أسرع)

بيحفظ الجدول في results_url_models.csv
"""
import argparse
import os
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from train_url import DEMO, FEATURES, build_matrix, host_of

HERE = os.path.dirname(os.path.abspath(__file__))
BIAS = {"is_https", "n_slashes", "path_len"}


def make(name):
    if name == "RandomForest":
        return RandomForestClassifier(n_estimators=150, n_jobs=-1, class_weight="balanced",
                                      min_samples_leaf=2, random_state=0)
    if name == "LogReg":
        return make_pipeline(StandardScaler(),
                             LogisticRegression(max_iter=2000, class_weight="balanced", C=1.0))
    if name == "HistGradBoost":
        return HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=0)
    raise ValueError(name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--sample", type=int, default=0)
    a = ap.parse_args()
    path = a.csv if os.path.isabs(a.csv) else os.path.join(HERE, a.csv)

    df = pd.read_csv(path, usecols=lambda c: c in ("URL", "Domain", "label"))
    df = df.dropna(subset=["URL", "label"]).drop_duplicates(subset="URL")
    if "Domain" not in df.columns:
        df["Domain"] = df["URL"].map(host_of)
    if a.sample and a.sample < len(df):
        df = df.sample(a.sample, random_state=0)
    y = (df["label"] == 0).astype(int).values   # phishing = 1 (الـ label الأصلي معكوس)
    print(f"روابط: {len(df)} | phishing: {y.sum()} | سليم: {len(y) - y.sum()}")

    t0 = time.time()
    X = build_matrix(df["URL"].values)
    print(f"حسبت الخصائص في {time.time() - t0:.0f} ثانية")

    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=0)
                  .split(X, y, groups=df["Domain"].fillna("").values))

    demo_X = build_matrix([u for u, _ in DEMO])
    demo_legit = [i for i, (_, k) in enumerate(DEMO) if k == "سليم"]
    demo_bad = [i for i, (_, k) in enumerate(DEMO) if k != "سليم"]

    sets = {
        "all": list(range(len(FEATURES))),
        "no_bias": [i for i, f in enumerate(FEATURES) if f not in BIAS],
    }
    rows = []
    for sname, cols in sets.items():
        for m in ["RandomForest", "LogReg", "HistGradBoost"]:
            t0 = time.time()
            clf = make(m).fit(X[tr][:, cols], y[tr])
            pred = clf.predict(X[te][:, cols])
            tn, fp, fn, tp = confusion_matrix(y[te], pred).ravel()
            dp = clf.predict_proba(demo_X[:, cols])[:, 1] >= 0.5
            r = {
                "features": sname, "model": m,
                "accuracy": accuracy_score(y[te], pred), "F1_phishing": f1_score(y[te], pred),
                "false_positive_rate": fp / (fp + tn), "false_negative_rate": fn / (fn + tp),
                "egypt_legit_flagged": f"{int(dp[demo_legit].sum())}/{len(demo_legit)}",
                "egypt_phishing_caught": f"{int(dp[demo_bad].sum())}/{len(demo_bad)}",
                "seconds": round(time.time() - t0),
            }
            rows.append(r)
            print(f"[{sname:7s}] {m:13s} acc={r['accuracy']:.4f} FP={r['false_positive_rate']:.4f} "
                  f"FN={r['false_negative_rate']:.4f} | مصري: سليم اتصنف phishing {r['egypt_legit_flagged']}, "
                  f"phishing اتمسك {r['egypt_phishing_caught']}")
    res = pd.DataFrame(rows).round(4)
    res.to_csv(os.path.join(HERE, "results_url_models.csv"), index=False, encoding="utf-8-sig")
    print("\n=== مقارنة موديلات الروابط ===")
    print(res.drop(columns=["seconds"]).to_string(index=False))
    print("\nالمفروض تقارن: الدقة العالية مع all مقابل no_bias، وأداء الروابط المصرية.")


if __name__ == "__main__":
    main()
