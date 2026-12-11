"""اختبار جودة الـ OCR على صور بجودات مختلفة (جزء من تقييم الـ AI: "اختبار OCR بجودات مختلفة").

بيعمل صورة لرسالة نصب بـ 7 جودات (واضحة، صغيرة، blur، ضوضاء، JPEG مضغوط، مايلة، تباين ضعيف)،
بيقرأها بـ Tesseract، وبيحسب تشابه النص المقروء مع الأصلي + ثقة الـ OCR + حكم الخدمة.
ممكن كمان يختبر سكرين شوتس حقيقية:  py -3.12 test_ocr_quality.py --images مجلد_الصور

المتطلبات: Tesseract + لغة ara  و  pip install pytesseract pillow
الناتج: results_ocr_quality.csv
"""
import argparse
import difflib
import glob
import io
import os
import random
import re

import pandas as pd
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

from analyzer import Analyzer
from ocr import OCRUnavailable, extract_text

HERE = os.path.dirname(os.path.abspath(__file__))
MSG = ["تم حظر بطاقة الصراف الآلي الخاصة بك", "اتصل بهذا الرقم على الفور لتحديث بياناتك", "مبروك فزت بجائزة 50000 جنيه"]
FONTS = ["C:/Windows/Fonts/tahoma.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def font(size):
    for f in FONTS:
        if os.path.exists(f):
            try:
                return ImageFont.truetype(f, size, layout_engine=ImageFont.Layout.RAQM)
            except Exception:
                return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def render(lines, w=1200, size=44):
    img = Image.new("RGB", (w, 80 + 90 * len(lines)), "white")
    d = ImageDraw.Draw(img)
    f = font(size)
    for i, ln in enumerate(lines):
        d.text((w - 40, 40 + i * 90), ln, font=f, fill="black", anchor="ra", direction="rtl")
    return img


def variants(img):
    r = random.Random(0)
    w, h = img.size
    yield "clean", img
    yield "small (400px)", img.resize((400, int(h * 400 / w)))
    yield "blur", img.filter(ImageFilter.GaussianBlur(2.2))
    noisy = img.copy()
    px = noisy.load()
    for _ in range(int(w * h * 0.04)):
        px[r.randrange(w), r.randrange(h)] = (r.randrange(256),) * 3
    yield "noise", noisy
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=12); buf.seek(0)
    yield "jpeg q=12", Image.open(buf).convert("RGB")
    yield "rotated 4°", img.rotate(4, expand=True, fillcolor="white")
    yield "low contrast", ImageEnhance.Contrast(img).enhance(0.25)


def sim(a, b):
    n = lambda s: re.sub(r"[\s\W_]+", "", s)
    return difflib.SequenceMatcher(None, n(a), n(b)).ratio()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", help="مجلد فيه سكرين شوتس حقيقية (png/jpg)")
    a = ap.parse_args()
    an = Analyzer(os.environ.get("AMAN_MODEL_DIR"))
    rows = []
    items = []
    if a.images:
        for p in sorted(glob.glob(os.path.join(a.images, "*.*"))):
            if p.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                items.append((os.path.basename(p), None, open(p, "rb").read()))
    else:
        truth = " ".join(MSG)
        for name, im in variants(render(MSG)):
            buf = io.BytesIO(); im.save(buf, "PNG")
            items.append((name, truth, buf.getvalue()))
    for name, truth, raw in items:
        try:
            text, conf = extract_text(raw)
        except OCRUnavailable as e:
            raise SystemExit(f"OCR مش متاح: {e}. ثبّت Tesseract (مع لغة ara) و pytesseract.")
        row = {"image": name, "ocr_confidence": round(conf, 1), "chars": len(text)}
        if truth:
            row["text_similarity"] = round(sim(truth, text), 3)
        try:
            r = an.analyze_text(text, _ocr_conf=conf)
            row.update(risk_level=r["risk_level"], confidence=r["confidence"])
        except ValueError:
            row.update(risk_level="unreadable", confidence=0)
        row["extracted"] = text[:70]
        rows.append(row)
    df = pd.DataFrame(rows)
    pd.set_option("display.width", 220, "display.max_colwidth", 60)
    print(df.drop(columns=["extracted"]).to_string(index=False))
    df.to_csv(os.path.join(HERE, "results_ocr_quality.csv"), index=False, encoding="utf-8-sig")
    print("\nاتحفظ: results_ocr_quality.csv")


if __name__ == "__main__":
    main()
