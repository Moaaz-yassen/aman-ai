"""دمج كل مصادر الداتا (عربي + إنجليزي) في ملف واحد aman_bilingual.csv.

المصادر (كلها بتتسجّل في عمود source عشان نقيّم "مصدر مقابل مصدر"):
  aman_v3        داتا عربي مولّدة (مصري/فصحى)                - عندنا
  aman_en_synth  إنجليزي مولّد + نسخته المصرية (قوالب مزدوجة) - عندنا
  apg_synth      داتا عربي مولّدة بمولّد مؤلف تاني (MIT)       - APG-Arabic-Phishing-Guard
  apg_email      إيميلات تصيد/سليمة مترجمة للعربي              - APG (phishing-bilingual / legit-bilingual)
  uci_sms        SMS Spam Collection الإنجليزي الحقيقي (5.5 ألف) - UCI

مستبعد من التدريب عن قصد: رسايل Hosam (اختبار حقيقي مستقل) وملف Arabic_Spam.csv الجوّا APG
(نفس رسايل Hosam تقريبًا)، وتغريدات تويتر (مش نصب).

تشغيل:  py -3.12 build_bilingual.py --apg <فولدر APG> --uci <sms.tsv>
"""
import argparse
import glob
import hashlib
import os
import re

import pandas as pd

from text_utils import AR_DIGITS, URL_RE

HERE = os.path.dirname(os.path.abspath(__file__))
AR_TYPE = {"سرقة بيانات بنكية": "Bank Fraud", "جوائز وهمية": "Lottery", "توظيف وهمي": "Job Scam",
           "طلب تحويل أموال": "Money Request Scam", "انتحال جهة رسمية": "Impersonation"}
APG_TYPE = {"bank": "Bank Fraud", "otp": "Bank Fraud", "prize": "Lottery", "job": "Job Scam", "investment": "Investment Scam",
            "technical_support": "Impersonation", "delivery": "Phishing", "account_suspension": "Phishing", "payment": "Phishing"}
AR = re.compile(r"[؀-ۿ]")


def lang_of(t):
    a = len(AR.findall(t)); l = len(re.findall(r"[A-Za-z]", t))
    return "ar" if a >= l else "en"


def mask_group(t):
    t = URL_RE.sub("U", str(t).translate(AR_DIGITS).lower())
    t = re.sub(r"\d+", "0", t)
    return "m:" + hashlib.md5(" ".join(t.split()).encode()).hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apg", required=False, default=None)
    ap.add_argument("--uci", required=False, default=None)
    ap.add_argument("--tweets", default=None, help="Dataset of Arabic Spam and Ham Tweets.xlsx (بنستخدم الـ ham بس كأخبار/سوشيال سليمة)")
    ap.add_argument("--apg-cap", type=int, default=4000, help="أقصى عدد من apg_synth (عشان مولّد واحد ميطغاش)")
    ap.add_argument("--out", default=os.path.join(HERE, "aman_bilingual.csv"))
    a = ap.parse_args()
    parts = []

    v3 = pd.read_csv(os.path.join(HERE, "aman_synthetic_v3.csv"))
    parts.append(pd.DataFrame({"text": v3.text, "label": v3.label, "scam_type": v3.scam_type.map(AR_TYPE).fillna(""),
                               "source": "aman_v3", "group_id": "v3:" + v3.group_id.astype(str)}))
    en = pd.read_csv(os.path.join(HERE, "aman_en_synth.csv"))
    parts.append(pd.DataFrame({"text": en.text, "label": en.label, "scam_type": en.scam_type.fillna(""),
                               "source": "aman_en_synth", "group_id": en.group_id}))
    if a.apg:
        base = os.path.join(a.apg, "data", "raw", "synthetic_datasets")
        rows = []
        for f in sorted(glob.glob(os.path.join(base, "arabic_phishing_dataset_batch*.csv"))) + [os.path.join(base, "dataset2.csv")]:
            d = pd.read_csv(f, dtype=str).dropna(subset=["text", "label"])
            d = d[d.label.isin(["0", "1"])]
            for t, l, at in zip(d.text, d.label, d.attack_type):
                rows.append((t, "scam" if l == "1" else "safe", APG_TYPE.get(at, "") if l == "1" else ""))
        d = pd.DataFrame(rows, columns=["text", "label", "scam_type"]).drop_duplicates("text")
        d["source"] = "apg_synth"; d["group_id"] = d.text.map(mask_group)
        if a.apg_cap and len(d) > a.apg_cap:
            half = a.apg_cap // 2
            d = pd.concat([d[d.label == "scam"].sample(min(half, (d.label == "scam").sum()), random_state=0),
                           d[d.label == "safe"].sample(min(half, (d.label == "safe").sum()), random_state=0)])
        parts.append(d)
        core = pd.read_csv(os.path.join(base, "arabic_dataset_core_sms_email_balanced.csv"))
        core = core[core.source.isin(["phishing-bilingual.csv", "legit-bilingual.csv"])]
        d = pd.DataFrame({"text": core.text, "label": core.label.map({"phishing": "scam", "legit": "safe"}), "scam_type": "",
                          "source": "apg_email"})
        d["group_id"] = d.text.map(mask_group)
        parts.append(d)
    if a.uci:
        u = pd.read_csv(a.uci, sep="\t", header=None, names=["label", "text"]).dropna().drop_duplicates("text")
        d = pd.DataFrame({"text": u.text, "label": u.label.map({"spam": "scam", "ham": "safe"}), "scam_type": "", "source": "uci_sms"})
        d["group_id"] = d.text.map(mask_group)
        parts.append(d)

    if a.tweets:
        # الـ ham من التويتر = أخبار وكلام سوشيال حقيقي عربي (سليم من ناحية النصب)، وبنسيب الروابط فيه
        t = pd.read_excel(a.tweets)
        t = t[t["Label"].astype(str).str.lower().str.strip() == "ham"]
        txt = t["Tweet Text"].dropna().astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
        txt = txt[txt.map(lambda s: len(AR.findall(s)) >= 25)].drop_duplicates().sample(3000, random_state=0)
        d = pd.DataFrame({"text": txt, "label": "safe", "scam_type": "", "source": "tweets_ham"})
        d["group_id"] = d.text.map(mask_group)
        parts.append(d)
    df = pd.concat(parts, ignore_index=True)
    df["text"] = df.text.astype(str).str.replace(r"\s+", " ", regex=True).str.strip()
    df = df[df.text.str.len() >= 4].drop_duplicates("text")
    df["lang"] = df.text.map(lang_of)
    df = df[["text", "label", "scam_type", "lang", "source", "group_id"]]
    df.to_csv(a.out, index=False, encoding="utf-8-sig")
    print(f"wrote {len(df)} rows -> {a.out}")
    print(pd.crosstab(df.source, [df.lang, df.label]))
    print(df[df.label == "scam"].scam_type.value_counts().to_string())


if __name__ == "__main__":
    main()
