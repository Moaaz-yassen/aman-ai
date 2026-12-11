"""تجربة سريعة من cmd من غير سيرفر:
   py -3.12 try_it.py "نص الرسالة"
   py -3.12 try_it.py --url "http://..."
"""
import argparse
import json
import sys

from analyzer import Analyzer

ap = argparse.ArgumentParser()
ap.add_argument("text", nargs="?")
ap.add_argument("--url")
a = ap.parse_args()
if not (a.text or a.url):
    sys.exit('اكتب رسالة:  py -3.12 try_it.py "نص الرسالة"   أو   --url "الرابط"')
res = Analyzer().analyze("url" if a.url else "text", a.url or a.text)
LV = {"low": "منخفض 🟢", "suspicious": "مشبوه 🟡", "high": "عالي 🔴"}
print(f"\nالخطورة: {LV[res['risk_level']]}   |   نوع النصب: {res['scam_type'] or '-'}   |   الثقة: {res['confidence']:.0%}")
print("الأسباب:")
for r in res["reasons"]:
    print("  -", r)
print("نصايح:")
for t in res["tips"]:
    print("  -", t)
if "--json" in sys.argv:
    print(json.dumps(res, ensure_ascii=False, indent=2))
