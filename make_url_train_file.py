"""بيطلّع ملف صغير (url_train.csv.gz ≈ 5MB) من داتا PhiUSIIL الكبيرة، عشان نرفعه مع المشروع ونتدرّب عليه وقت الـ deploy.

تشغيل (مرة واحدة على جهازك):
  py -3.12 make_url_train_file.py --csv "data set url\\PhiUSIIL_Phishing_URL_Dataset.csv"
"""
import argparse

import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--csv", required=True)
ap.add_argument("--out", default="url_train.csv.gz")
a = ap.parse_args()
d = pd.read_csv(a.csv, usecols=["URL", "Domain", "label"]).dropna(subset=["URL", "label"]).drop_duplicates("URL")
d.to_csv(a.out, index=False, compression="gzip")
print(f"wrote {len(d)} rows -> {a.out}")
