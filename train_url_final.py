"""تدريب موديل الروابط النهائي (HistGradBoost بدون ميزات الاختصار) + روابط مصرية سليمة.

تشغيل:
  py -3.12 train_url_final.py --csv "data set url\\PhiUSIIL_Phishing_URL_Dataset.csv"
  py -3.12 train_url_final.py --csv "..." --sample 80000     (أسرع)

الناتج: model_url.joblib  (dict: model + indices الميزات المستخدمة)
بيطبع كمان تجربة على روابط DEMO المصرية (مش داخلة في التدريب).
"""
import argparse
import os

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import GroupShuffleSplit

from egypt_legit_urls import egypt_legit_urls
from train_url import DEMO, FEATURES, build_matrix, host_of

HERE = os.path.dirname(os.path.abspath(__file__))
BIAS = {"is_https", "n_slashes", "path_len"}
USE = [i for i, f in enumerate(FEATURES) if f not in BIAS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--sample", type=int, default=0)
    ap.add_argument("--no-egypt", action="store_true", help="من غير الروابط المصرية (للمقارنة)")
    a = ap.parse_args()

    df = pd.read_csv(a.csv, usecols=lambda c: c in ("URL", "Domain", "label"))
    df = df.dropna(subset=["URL", "label"]).drop_duplicates(subset="URL")
    if "Domain" not in df.columns:
        df["Domain"] = df["URL"].map(host_of)
    if a.sample and a.sample < len(df):
        df = df.sample(a.sample, random_state=0)
    urls = df["URL"].tolist(); dom = df["Domain"].fillna("").tolist()
    y = (df["label"] == 0).astype(int).tolist()  # phishing = 1 (الأصلي معكوس)
    n_base = len(urls)
    if not a.no_egypt:
        for u, d in egypt_legit_urls():
            urls.append(u); dom.append(d); y.append(0)
    y = np.array(y); print(f"روابط: {len(urls)} (منها {len(urls) - n_base} مصرية سليمة) | phishing: {y.sum()}")

    X = build_matrix(urls)[:, USE]
    tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=0).split(X, y, groups=dom))
    clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.1, random_state=0).fit(X[tr], y[tr])
    p = clf.predict(X[te])
    tn, fp, fn, tp = confusion_matrix(y[te], p).ravel()
    print(f"accuracy={(p == y[te]).mean():.4f}  سليم اتصنّف phishing={fp / (fp + tn):.4f}  phishing فات={fn / (fn + tp):.4f}")

    clf.fit(X, y)
    joblib.dump({"model": clf, "use": USE}, os.path.join(HERE, "model_url.joblib"))
    print("اتحفظ: model_url.joblib")

    print("\n=== روابط DEMO المصرية (مش في التدريب) ===")
    bad = 0
    for u, kind in DEMO:
        pr = clf.predict_proba(build_matrix([u])[:, USE])[0, 1]
        wrong = (kind == "سليم" and pr >= 0.5) or (kind != "سليم" and pr < 0.5)
        bad += wrong
        print(f"{pr:5.2f}  [{kind}]  {'❌' if wrong else 'ok'}  {u}")
    print(f"أخطاء في DEMO: {bad}/{len(DEMO)}")


if __name__ == "__main__":
    main()
