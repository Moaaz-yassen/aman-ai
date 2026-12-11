"""مستويات تنضيف النص العربي (preprocessing).

raw   : مفيش تنضيف غير تحويل لحروف صغيرة.
basic : الروابط والأرقام لرموز، شيل التشكيل، توحيد الألف والياء والتاء المربوطة، شيل الرموز.
full  : basic + أرقام عربية ← إنجليزية، شيل التكرار (مبروووك ← مبروك)،
        الإيموجي لرمز، تقليل المسافات. وبيحافظ على علامات مفيدة (urltoken, numtoken, emojitoken).
"""
import re

TASHKEEL = re.compile(r"[ً-ْـ]")
URL_RE = re.compile(
    r"(https?://\S+|www\.\S+|\b[\w-]+\.(?:com|net|top|xyz|info|online|site|live|co|ly|me)\b\S*)", re.I)
NUM_RE = re.compile(r"\d+")
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍]")
REPEAT_RE = re.compile(r"(.)\1{2,}")


def _unify_letters(t: str) -> str:
    t = re.sub("[إأآا]", "ا", t)
    t = t.replace("ى", "ي").replace("ة", "ه")
    # حروف فارسية/أردية بتظهر في رسايل منقولة (ی ک ھ) ← العربي
    return t.replace("ی", "ي").replace("ک", "ك").replace("ھ", "ه").replace("ہ", "ه")


def norm_raw(text: str) -> str:
    return str(text).lower().strip()


def norm_basic(text: str) -> str:
    t = str(text)
    t = URL_RE.sub(" urltoken ", t)
    t = TASHKEEL.sub("", t)
    t = _unify_letters(t)
    t = NUM_RE.sub(" numtoken ", t)
    t = re.sub(r"[^\w\s]", " ", t)
    return " ".join(t.lower().split())


def norm_full(text: str) -> str:
    t = str(text).translate(AR_DIGITS)
    t = URL_RE.sub(" urltoken ", t)
    t = EMOJI_RE.sub(" emojitoken ", t)
    t = TASHKEEL.sub("", t)
    t = REPEAT_RE.sub(r"\1\1", t)
    t = _unify_letters(t)
    t = NUM_RE.sub(" numtoken ", t)
    t = re.sub(r"[^\w\s]", " ", t)
    return " ".join(t.lower().split())


NORMALIZERS = {"raw": norm_raw, "basic": norm_basic, "full": norm_full}
