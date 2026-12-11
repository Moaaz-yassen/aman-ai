"""تدريب الموديلات النهائية للنصوص وحفظها.

الإعداد المختار من المقارنة: تنضيف full + TF-IDF (char 2-5 + word 1-2) + Linear SVM.
الـ SVM بيتغلّف بـ CalibratedClassifierCV عشان نطلّع احتمال (confidence) حقيقي.

تشغيل:  py -3.12 train_final.py            (بيستخدم aman_synthetic_v3.csv)
الناتج: model_text.joblib (نصب/سليم)  +  model_type.joblib (نوع النصب)
بيقيّم كمان على real_test.csv و real_test_hosam.csv (رسايل حقيقية مستقلة) لو موجودين.
"""
import argparse
import os
import sys
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from text_utils import norm_full

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))


def vec():
    return FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)),
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
    ])


def make(calibrated=False):
    base = LinearSVC(C=1.0, class_weight="balanced")
    clf = CalibratedClassifierCV(base, cv=5, method="sigmoid") if calibrated else base
    return Pipeline([("vec", vec()), ("clf", clf)])


def cv_eval(X, y, groups, name):
    accs, f1s, fps, fns = [], [], [], []
    for tr, te in GroupKFold(5).split(X, y, groups):
        m = make().fit(X[tr], y[tr])
        p = m.predict(X[te])
        accs.append(accuracy_score(y[te], p)); f1s.append(f1_score(y[te], p, average="macro"))
        if set(np.unique(y)) == {"safe", "scam"}:
            tn, fp, fn, tp = confusion_matrix(y[te], p, labels=["safe", "scam"]).ravel()
            fps.append(fp / max(fp + tn, 1)); fns.append(fn / max(fn + tp, 1))
    msg = f"[{name}] group-CV  acc={np.mean(accs):.3f}  macroF1={np.mean(f1s):.3f}"
    if fps:
        msg += f"  FP(safe flagged)={np.mean(fps):.3f}  FN(scam missed)={np.mean(fns):.3f}"
    print(msg)


def real_eval(model, path, label):
    if not os.path.exists(path):
        print(f"(skip {label}: {os.path.basename(path)} not found)"); return
    d = pd.read_csv(path).dropna(subset=["text", "label"])
    X = d["text"].map(norm_full).values; y = d["label"].values
    p = model.predict(X)
    tn, fp, fn, tp = confusion_matrix(y, p, labels=["safe", "scam"]).ravel()
    print(f"[{label}] n={len(d)}  acc={accuracy_score(y, p):.3f}  safe flagged={fp}/{fp + tn}  scam missed={fn}/{fn + tp}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=os.path.join(HERE, "aman_synthetic_v3.csv"))
    a = ap.parse_args()
    df = pd.read_csv(a.csv)
    X = df["text"].map(norm_full).values
    y = df["label"].values; groups = df["group_id"].values
    print(f"data: {len(df)} rows ({(y == 'scam').sum()} scam / {(y == 'safe').sum()} safe), {len(set(groups))} groups")

    print("\n== evaluation (GroupKFold by template group: test templates are unseen) ==")
    cv_eval(X, y, groups, "binary")
    sc = df[df["label"] == "scam"]
    Xs = sc["text"].map(norm_full).values
    cv_eval(Xs, sc["scam_type"].values, sc["group_id"].values, "scam type")

    print("\n== training final models on all data ==")
    m_bin = make(calibrated=True).fit(X, y)
    m_type = make(calibrated=True).fit(Xs, sc["scam_type"].values)
    joblib.dump(m_bin, os.path.join(HERE, "model_text.joblib"))
    joblib.dump(m_type, os.path.join(HERE, "model_type.joblib"))
    print("saved model_text.joblib + model_type.joblib")

    print("\n== real independent messages (not used in training) ==")
    real_eval(m_bin, os.path.join(HERE, "real_test.csv"), "real Egyptian")
    real_eval(m_bin, os.path.join(HERE, "real_test_hosam.csv"), "real Gulf (Hosam)")


if __name__ == "__main__":
    main()
