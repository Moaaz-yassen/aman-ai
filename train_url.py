"""موديل الروابط: بيصنّف الرابط phishing / سليم من غير ما يفتحه.

بيحسب الخصائص من نص الرابط نفسه بس (مش من الصفحة)،
وده اللي المفروض يحصل وقت الاستخدام الحقيقي.

تشغيل:
  py -3.12 train_url.py                              # تدريب وتقييم (بيدوّر على ملف PhiUSIIL في نفس الفولدر)
  py -3.12 train_url.py --csv اسم_الملف.csv
  py -3.12 train_url.py --predict-url "http://cib-egypt-verify.top/login"

ملحوظة عن الـ labels في PhiUSIIL: 1 = سليم، 0 = phishing (معكوسة).
إحنا هنا بنحوّلها: phishing = 1.
"""
import argparse
import glob
import math
import os
import re
import sys
from collections import Counter
from urllib.parse import urlsplit

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import GroupShuffleSplit

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(HERE, "model_url.joblib")

KEYWORDS = ["login", "signin", "verify", "secure", "update", "account", "bank", "pay",
            "wallet", "confirm", "password", "free", "gift", "claim", "bonus", "support"]
SHORTENERS = {"bit.ly", "cutt.ly", "tinyurl.com", "t.ly", "goo.gl", "ow.ly", "is.gd", "rebrand.ly"}
SUSPICIOUS_TLDS = {"top", "xyz", "info", "online", "site", "live", "click", "icu", "buzz", "club",
                   "work", "link", "shop", "vip", "cyou", "cfd", "sbs"}
IP_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")

FEATURES = [
    "url_len", "host_len", "path_len", "query_len", "n_dots", "n_hyphens", "n_digits", "digit_ratio",
    "n_special", "has_at", "is_ip", "n_subdomains", "is_https", "n_params", "host_entropy",
    "host_hyphens", "host_digits", "kw_count", "kw_in_host", "is_shortener", "susp_tld",
    "tld_len", "longest_token", "double_slash_in_path", "has_port", "n_slashes",
]


def entropy(s: str) -> float:
    if not s:
        return 0.0
    c = Counter(s)
    n = len(s)
    return -sum(v / n * math.log2(v / n) for v in c.values())


def host_of(url: str) -> str:
    u = str(url).strip()
    if "://" not in u:
        u = "http://" + u
    try:
        return (urlsplit(u).hostname or "").lower()
    except ValueError:
        return ""


def url_features(url: str) -> list:
    raw = str(url).strip()
    u = raw if "://" in raw else "http://" + raw
    try:
        p = urlsplit(u)
        host = (p.hostname or "").lower()
        port = p.port
    except ValueError:
        return [len(raw)] + [0] * (len(FEATURES) - 1)
    path, query = p.path or "", p.query or ""
    low = raw.lower()
    parts = host.split(".") if host else []
    tld = parts[-1] if parts else ""
    n_digits = sum(ch.isdigit() for ch in raw)
    tokens = re.split(r"[^a-zA-Z0-9]+", low)
    is_ip = int(bool(IP_RE.match(host)))
    return [
        len(raw), len(host), len(path), len(query), raw.count("."), raw.count("-"), n_digits,
        n_digits / max(len(raw), 1),
        sum(not ch.isalnum() for ch in raw), int("@" in raw), is_ip,
        max(len(parts) - 2, 0) if not is_ip else 0,
        int(p.scheme == "https"), query.count("&") + (1 if query else 0), entropy(host),
        host.count("-"), sum(ch.isdigit() for ch in host),
        sum(k in low for k in KEYWORDS), sum(k in host for k in KEYWORDS),
        int(host in SHORTENERS), int(tld in SUSPICIOUS_TLDS), len(tld),
        max((len(t) for t in tokens), default=0), int("//" in path), int(port is not None),
        raw.count("/"),
    ]


def build_matrix(urls):
    return np.array([url_features(u) for u in urls], dtype=float)


def find_csv(arg):
    if arg:
        return arg if os.path.isabs(arg) else os.path.join(HERE, arg)
    hits = glob.glob(os.path.join(HERE, "*hiUSIIL*.csv")) + glob.glob(os.path.join(HERE, "*phish*.csv"))
    if not hits:
        sys.exit("مش لاقي ملف الروابط في الفولدر. حطه هنا أو استخدم --csv اسم_الملف.csv")
    return hits[0]


# أمثلة مصرية للتجربة (مش للتدريب): مواقع سليمة وروابط مقلدة
DEMO = [
    ("https://www.cibeg.com/ar/personal", "سليم"),
    ("https://www.nbe.com.eg", "سليم"),
    ("https://www.banquemisr.com", "سليم"),
    ("https://vodafone.com.eg/ar", "سليم"),
    ("https://www.google.com/search?q=cib", "سليم"),
    ("http://cib-egypt-verify.top/login", "مقلد"),
    ("http://nbe-secure-update.xyz/verify", "مقلد"),
    ("https://vodafone-gift-claim.online", "مقلد"),
    ("http://192.168.44.12/bank/login.php", "مقلد"),
    ("bit.ly/3xYzAb", "مقلد/مختصر"),
]


def train(csv_path):
    print(f"بقرا: {os.path.basename(csv_path)}")
    df = pd.read_csv(csv_path, usecols=lambda c: c in ("URL", "Domain", "label"))
    df = df.dropna(subset=["URL", "label"]).drop_duplicates(subset="URL")
    if "Domain" not in df.columns:
        df["Domain"] = df["URL"].map(host_of)
    y = (df["label"] == 0).astype(int).values  # phishing = 1 (الـ label الأصلي معكوس)
    print(f"عدد الروابط بعد إزالة التكرار: {len(df)}  |  phishing: {y.sum()}  |  سليم: {len(y) - y.sum()}")

    print("بحسب الخصائص من نص الرابط... (ممكن تاخد دقيقة أو اتنين)")
    X = build_matrix(df["URL"].values)

    # تقسيم بالدومين: نفس الدومين ميبقاش في التدريب والاختبار (بيمنع التسريب)
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=0)
    tr, te = next(gss.split(X, y, groups=df["Domain"].fillna("").values))

    clf = RandomForestClassifier(n_estimators=200, n_jobs=-1, class_weight="balanced",
                                 min_samples_leaf=2, random_state=0)
    clf.fit(X[tr], y[tr])
    pred = clf.predict(X[te])
    print("\n=== التقييم على دومينات الموديل ماشافهاش ===")
    print(classification_report(y[te], pred, target_names=["سليم", "phishing"], digits=3))
    tn, fp, fn, tp = confusion_matrix(y[te], pred).ravel()
    print(f"روابط سليمة اتصنفت phishing (false positive): {fp} من {fp + tn}  = {fp / (fp + tn):.3%}")
    print(f"روابط phishing فاتت (false negative): {fn} من {fn + tp}  = {fn / (fn + tp):.3%}")

    print("\nأهم الخصائص:")
    for i in np.argsort(clf.feature_importances_)[::-1][:8]:
        print(f"  {FEATURES[i]:<22} {clf.feature_importances_[i]:.3f}")

    clf.fit(X, y)
    joblib.dump(clf, MODEL_PATH)
    print(f"\nاتحفظ: {os.path.basename(MODEL_PATH)}")

    print("\n=== تجربة على روابط مصرية (مش في التدريب) ===")
    for u, kind in DEMO:
        p = clf.predict_proba(build_matrix([u]))[0, 1]
        print(f"{p:5.2f}  [{kind}]  {u}")
    print("\nلو الموديل غلط في الروابط السليمة المصرية فده متوقع (الداتا مش مصرية).")
    print("اكتب ده في التقرير كحد من حدود الموديل، وحل: نضيف دومينات مصرية سليمة للتدريب.")


def predict(url):
    if not os.path.exists(MODEL_PATH):
        sys.exit("شغّل التدريب الأول: py -3.12 train_url.py")
    clf = joblib.load(MODEL_PATH)
    p = float(clf.predict_proba(build_matrix([url]))[0, 1])
    level = "low" if p < 0.3 else ("suspicious" if p < 0.7 else "high")
    print({"url": url, "phishing_probability": round(p, 3), "risk_level": level})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv")
    ap.add_argument("--predict-url")
    a = ap.parse_args()
    predict(a.predict_url) if a.predict_url else train(find_csv(a.csv))
