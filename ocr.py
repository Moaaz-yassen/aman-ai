"""OCR للصور (سكرين شوت رسالة): بيحوّل الصورة لنص عربي/إنجليزي بـ Tesseract.

المتطلبات على السيرفر:  Tesseract مثبّت + لغة العربي (ara)،  و  pip install pytesseract pillow
بيرجّع النص + متوسط ثقة الـ OCR (0-100) عشان الخدمة تنزّل ثقتها لو الصورة وحشة.
"""
import io

from PIL import Image, ImageFilter, ImageOps


class OCRUnavailable(RuntimeError):
    pass


def _prep(img: Image.Image) -> Image.Image:
    img = ImageOps.exif_transpose(img).convert("L")
    w, h = img.size
    if max(w, h) < 1400:  # الصور الصغيرة بتتكبّر عشان الحروف تبان
        k = 1400 / max(w, h)
        img = img.resize((int(w * k), int(h * k)), Image.LANCZOS)
    img = ImageOps.autocontrast(img, cutoff=1)
    img = img.filter(ImageFilter.MedianFilter(3))
    return img


def extract_text(image_bytes: bytes, lang: str = "ara+eng"):
    """بيرجّع (text, mean_confidence)."""
    try:
        import pytesseract
    except ImportError as e:  # pragma: no cover
        raise OCRUnavailable("pytesseract مش متثبّت") from e
    try:
        img = _prep(Image.open(io.BytesIO(image_bytes)))
    except Exception as e:
        raise ValueError("الملف مش صورة صالحة") from e
    try:
        data = pytesseract.image_to_data(img, lang=lang, config="--psm 6", output_type=pytesseract.Output.DICT)
    except pytesseract.TesseractNotFoundError as e:
        raise OCRUnavailable("Tesseract مش متثبّت على السيرفر") from e
    words, confs = [], []
    for t, c in zip(data["text"], data["conf"]):
        t = (t or "").strip()
        try:
            c = float(c)
        except (TypeError, ValueError):
            c = -1
        if t and c >= 0:
            words.append(t); confs.append(c)
    text = " ".join(words)
    return text, (sum(confs) / len(confs) if confs else 0.0)
