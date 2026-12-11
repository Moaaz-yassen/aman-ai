"""تدريب وتقييم الموديل ثنائي اللغة (عربي + إنجليزي) وحفظه.

الإعداد: تنضيف full + TF-IDF (char 2-5 + word 1-2) + Linear SVM (متعايَر بـ CalibratedClassifierCV).
الـ char n-grams بتخلّي نفس الموديل يتعامل مع العربي والإنجليزي من غير ما نفصلهم.

التقييم (بالترتيب من الأسهل للأصعب):
  1) group-CV على كل الداتا + لكل لغة لوحدها.
  2) مصدر مقابل مصدر:  بنشيل مصدر كامل من التدريب ونختبر عليه
        - uci_sms   : رسايل إنجليزي حقيقية
        - apg_synth : عربي من مؤلف تاني (مولّد مختلف)
  3) رسايل حقيقية مستقلة: real_test.csv (مصري) + real_test_hosam.csv (خليجي)
تشغيل:  py -3.12 train_bilingual.py
الناتج: model_text.joblib + model_type.joblib + results_bilingual.csv
"""
import os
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
RES = []


def make(calibrated=False):
    vec = FeatureUnion([
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True, max_features=400000)),
        ("word", TfidfVectorizer(analyzer="word", ngram_range=(1, 2), min_df=1, sublinear_tf=True, max_features=300000)),
    ])
    base = LinearSVC(C=1.0, class_weight="balanced")
    return Pipeline([("vec", vec), ("clf", CalibratedClassifierCV(base, cv=5, method="sigmoid") if calibrated else base)])


def metrics(y, p):
    tn, fp, fn, tp = confusion_matrix(y, p, labels=["safe", "scam"]).ravel()
    return {"n": len(y), "acc": accuracy_score(y, p), "macroF1": f1_score(y, p, average="macro"),
            "safe_flagged": fp / max(fp + tn, 1), "scam_missed": fn / max(fn + tp, 1)}


def report(name, m):
    RES.append({"test": name, **m})
    print(f"[{name:<34}] n={m['n']:<6} acc={m['acc']:.3f}  macroF1={m['macroF1']:.3f}  safe flagged={m['safe_flagged']:.3f}  scam missed={m['scam_missed']:.3f}")


def main():
    df = pd.read_csv(os.path.join(HERE, "aman_bilingual.csv")).dropna(subset=["text"])
    df["x"] = df.text.map(norm_full)
    print(f"data: {len(df)} rows | scam={(df.label == 'scam').sum()} safe={(df.label == 'safe').sum()} | "
          f"ar={(df.lang == 'ar').sum()} en={(df.lang == 'en').sum()} | sources={df.source.nunique()}")

    print("\n== 1) group-CV (templates unseen) ==")
    X, y, g = df.x.values, df.label.values, df.group_id.values
    pred = np.empty(len(df), dtype=object)
    for tr, te in GroupKFold(5).split(X, y, g):
        pred[te] = make().fit(X[tr], y[tr]).predict(X[te])
    report("all (group-CV)", metrics(y, pred))
    for lg in ("ar", "en"):
        m = (df.lang == lg).values
        report(f"{lg} only (group-CV)", metrics(y[m], pred[m]))

    print("\n== 2) source held out (never seen in training) ==")
    # UCI: 30% من الرسايل الحقيقية بره التدريب تمامًا (باقي الـ 70% جوه التدريب)
    uci = (df.source == "uci_sms").values
    import hashlib
    bucket = df.group_id.map(lambda s: int(hashlib.md5(str(s).encode()).hexdigest(), 16) % 10).values
    uci_te = uci & (bucket < 3)
    m = make().fit(X[~uci_te], y[~uci_te])
    report("UCI real English (30% unseen)", metrics(y[uci_te], m.predict(X[uci_te])))
    for src in ("uci_sms", "apg_synth"):
        te = (df.source == src).values
        m = make().fit(X[~te], y[~te])
        report(f"hold out {src}", metrics(y[te], m.predict(X[te])))
    only_mine = df.source.isin(["aman_v3", "aman_en_synth"]).values
    m = make().fit(X[only_mine], y[only_mine])
    for src in ("uci_sms", "apg_synth"):
        te = (df.source == src).values
        report(f"train only OUR data -> {src}", metrics(y[te], m.predict(X[te])))

    print("\n== 3) scam type (7 classes, group-CV on scam rows with a type) ==")
    sc = df[(df.label == "scam") & (df.scam_type.fillna("") != "")]
    Xs, ys, gs = sc.x.values, sc.scam_type.values, sc.group_id.values
    ps = np.empty(len(sc), dtype=object)
    for tr, te in GroupKFold(5).split(Xs, ys, gs):
        ps[te] = make().fit(Xs[tr], ys[tr]).predict(Xs[te])
    t = {"n": len(sc), "acc": accuracy_score(ys, ps), "macroF1": f1_score(ys, ps, average="macro"), "safe_flagged": np.nan, "scam_missed": np.nan}
    report("scam type (group-CV)", t)

    print("\n== training final models on ALL data ==")
    mb = make(calibrated=True).fit(X, y)
    mt = make(calibrated=True).fit(Xs, ys)
    joblib.dump(mb, os.path.join(HERE, "model_text.joblib"))
    joblib.dump(mt, os.path.join(HERE, "model_type.joblib"))
    print("saved model_text.joblib + model_type.joblib")

    print("\n== 4) real independent messages ==")
    for f, name in (("real_test.csv", "real Egyptian (own)"), ("real_test_hosam.csv", "real Gulf (Hosam)")):
        p = os.path.join(HERE, f)
        if os.path.exists(p):
            d = pd.read_csv(p).dropna(subset=["text", "label"])
            report(name, metrics(d.label.values, mb.predict(d.text.map(norm_full).values)))
    pd.DataFrame(RES).to_csv(os.path.join(HERE, "results_bilingual.csv"), index=False)


if __name__ == "__main__":
    main()
