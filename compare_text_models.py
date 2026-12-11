"""مقارنة موديلات الرسايل + تأثير الـ preprocessing.

بيجرّب:
  - 3 مستويات تنضيف: raw / basic / full
  - 4 موديلات: Logistic Regression (الأساسي) / Linear SVM / Complement Naive Bayes / Random Forest
  - التقييم بتقسيم بالمجموعات (GroupKFold): ادعاءات الاختبار جديدة على الموديل.

تشغيل:
  py -3.12 compare_text_models.py
  py -3.12 compare_text_models.py --csv aman_synthetic_v2.csv --no-rf     (أسرع، من غير Random Forest)

بيحفظ الجداول في: results_text_binary.csv و results_text_type.csv
وبيستخدم real_test.csv (لو موجود) كاختبار على رسايل حقيقية.
"""
import argparse
import os
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from text_utils import NORMALIZERS

HERE = os.path.dirname(os.path.abspath(__file__))


def tfidf():
    return FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)),
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
    ])


def make_model(name):
    if name == "LogReg":
        clf = LogisticRegression(max_iter=2000, class_weight="balanced", C=3.0)
        return Pipeline([("tfidf", tfidf()), ("clf", clf)])
    if name == "LinearSVM":
        return Pipeline([("tfidf", tfidf()), ("clf", LinearSVC(class_weight="balanced", C=1.0))])
    if name == "NaiveBayes":
        return Pipeline([("tfidf", tfidf()), ("clf", ComplementNB(alpha=0.3))])
    if name == "RandomForest":
        vec = TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=15000)
        return Pipeline([("tfidf", vec),
                         ("clf", RandomForestClassifier(n_estimators=200, n_jobs=-1, class_weight="balanced",
                                                        random_state=0))])
    raise ValueError(name)


def evaluate_binary(y, pred):
    tn, fp, fn, tp = confusion_matrix(y, pred).ravel()
    return {
        "accuracy": accuracy_score(y, pred),
        "scam_precision": precision_score(y, pred),
        "scam_recall": recall_score(y, pred),
        "scam_F1": f1_score(y, pred),
        "macro_F1": f1_score(y, pred, average="macro"),
        "false_positive_rate": fp / (fp + tn),   # رسايل سليمة اتصنفت نصب
        "false_negative_rate": fn / (fn + tp),   # رسايل نصب فاتت
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="aman_synthetic_v2.csv")
    ap.add_argument("--no-rf", action="store_true")
    a = ap.parse_args()

    path = a.csv if os.path.isabs(a.csv) else os.path.join(HERE, a.csv)
    df = pd.read_csv(path)
    df["scam_type"] = df["scam_type"].fillna("")
    groups = df["group_id"] if "group_id" in df.columns else df["template_id"]
    y = (df["label"] == "scam").astype(int).values
    print(f"الداتا: {len(df)} رسالة | نصب: {y.sum()} | سليم: {len(y) - y.sum()} | مجموعات: {groups.nunique()}\n")

    models = ["LogReg", "LinearSVM", "NaiveBayes"] + ([] if a.no_rf else ["RandomForest"])
    cv = GroupKFold(n_splits=5)

    # ---------- 1) كشف النصب: كل تنضيف × كل موديل ----------
    rows = []
    for prep, fn in NORMALIZERS.items():
        X = df["text"].map(fn)
        for m in models:
            t0 = time.time()
            pred = cross_val_predict(make_model(m), X, y, groups=groups, cv=cv)
            r = {"preprocessing": prep, "model": m, **evaluate_binary(y, pred), "seconds": time.time() - t0}
            rows.append(r)
            print(f"[{prep:5s}] {m:13s} acc={r['accuracy']:.3f}  macroF1={r['macro_F1']:.3f}  "
                  f"FP={r['false_positive_rate']:.3f}  FN={r['false_negative_rate']:.3f}  ({r['seconds']:.0f}s)")
    res = pd.DataFrame(rows).round(4)
    res.to_csv(os.path.join(HERE, "results_text_binary.csv"), index=False, encoding="utf-8-sig")
    print("\n=== كشف النصب (safe / scam) ===")
    print(res.drop(columns=["seconds"]).to_string(index=False))

    best = res.sort_values("macro_F1", ascending=False).iloc[0]
    print(f"\nأفضل تركيبة: تنضيف={best.preprocessing} + موديل={best.model} (macro-F1={best.macro_F1})")

    # ---------- 2) نوع الاحتيال (على رسايل النصب بس) ----------
    s = df[df["label"] == "scam"].reset_index(drop=True)
    gs = groups[df["label"] == "scam"].reset_index(drop=True)
    Xs = s["text"].map(NORMALIZERS[best.preprocessing])
    rows = []
    for m in models:
        pred = cross_val_predict(make_model(m), Xs, s["scam_type"], groups=gs, cv=cv)
        rows.append({"model": m, "preprocessing": best.preprocessing,
                     "accuracy": accuracy_score(s["scam_type"], pred),
                     "macro_F1": f1_score(s["scam_type"], pred, average="macro")})
    rt = pd.DataFrame(rows).round(4)
    rt.to_csv(os.path.join(HERE, "results_text_type.csv"), index=False, encoding="utf-8-sig")
    print("\n=== تحديد نوع الاحتيال ===")
    print(rt.to_string(index=False))

    # ---------- 3) اختبار على رسايل حقيقية ----------
    real = os.path.join(HERE, "real_test.csv")
    if os.path.exists(real):
        rtest = pd.read_csv(real)
        yt = (rtest["label"] == "scam").astype(int).values
        print(f"\n=== اختبار على رسايلك الحقيقية ({len(rtest)} رسالة) ===")
        Xtr = df["text"].map(NORMALIZERS[best.preprocessing])
        Xte = rtest["text"].map(NORMALIZERS[best.preprocessing])
        for m in models:
            mdl = make_model(m).fit(Xtr, y)
            p = mdl.predict(Xte)
            print(f"{m:13s} الدقة على الرسايل الحقيقية: {accuracy_score(yt, p):.2f}  "
                  f"(صح {int((p == yt).sum())} من {len(yt)})")
        print("تحذير: العدد صغير. وكمان قوالب الرسايل السليمة في v2 اتبنت على أول رسايل حقيقية")
        print("(إشعار تحويل البنك وعرض فودافون)، فلو real_test.csv فيه نفس الرسايل دي،")
        print("النتيجة مش مستقلة. للتقييم الحقيقي استخدم رسايل جديدة عمرها ما اتحطت في الداتا.")
    else:
        print("\n(مفيش real_test.csv: ضيف رسايل حقيقية عشان الاختبار الحقيقي)")


if __name__ == "__main__":
    main()
