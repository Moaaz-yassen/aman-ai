"""قلب خدمة أمان: بيجمع موديل النص + موديل الروابط + الـ OCR + قواعد الأسباب في رد واحد.

الدالة الرئيسية:  Analyzer(model_dir).analyze(type, content)  ->  dict جاهز يتحوّل JSON.

الرد:
  risk_level   low | suspicious | high
  scam_type    واحد من 5 أنواع (أو None لو الرسالة آمنة)
  confidence   0..1  (ثقة الموديل في الحكم المذكور)
  score        احتمال النصب 0..1
  reasons      أسباب بالعربي (قواعد واضحة بتفسّر الحكم)
  tips         نصايح أمان
  urls         تفاصيل أي روابط لقيناها في الرسالة
  disclaimer   تنبيه إن النتيجة تقديرية

مهم: الأسباب مبنية على قواعد مستقلة عن الموديل (مش تفسير داخلي له). والقواعد القوية
(طلب كود/رقم سري/بطاقة، رابط مقلّد لجهة معروفة...) بترفع الدرجة لحد أدنى حتى لو الموديل مش متأكد.
"""
import os
import re
from urllib.parse import urlsplit

import joblib
import numpy as np

from text_utils import AR_DIGITS, TASHKEEL, URL_RE, norm_full
from train_url import FEATURES, SHORTENERS, SUSPICIOUS_TLDS, build_matrix, host_of

LOW, HIGH = 0.30, 0.70
DISCLAIMER = "النتيجة تقديرية من نموذج ذكاء اصطناعي وليست حكمًا نهائيًا. لو في شك، تواصل مع الجهة من القنوات الرسمية."

TIPS = {
    "Bank Fraud": [
        "البنك عمره ما يطلب منك كود التحقق أو الرقم السري أو الـ CVV برسالة أو مكالمة.",
        "متدخلش على أي رابط في الرسالة، وافتح تطبيق البنك الرسمي بنفسك.",
        "كلم خدمة العملاء من الرقم المطبوع على ظهر الكارت.",
    ],
    "Lottery": [
        "مفيش جايزة بتتسلّم بعد ما تدفع رسوم أو تدخل بيانات بطاقتك.",
        "لو مشاركتش في سحب، يبقى الفوز مش حقيقي.",
        "متشاركش الرسالة ولا الرابط مع حد.",
    ],
    "Job Scam": [
        "الشركات الحقيقية مبتاخدش فلوس مقابل التوظيف أو حجز مكان.",
        "راجع الشركة من موقعها الرسمي وصفحتها، وتجنب إرسال صورة البطاقة قبل التأكد.",
        "الراتب العالي من غير خبرة علامة تحذير.",
    ],
    "Money Request Scam": [
        "كلم الشخص على رقمه القديم أو بالصوت قبل ما تحوّل أي فلوس.",
        "اسأل سؤال شخصي ميعرفش إجابته غيره.",
        "متحولش فلوس تحت ضغط الاستعجال.",
    ],
    "Impersonation": [
        "الجهات الحكومية بتتواصل بالخطابات الرسمية والمواقع المعروفة، مش برابط في رسالة.",
        "ادفع أي غرامة أو فاتورة من الموقع أو التطبيق الرسمي فقط.",
        "متبعتش صورة بطاقتك ولا رقمك القومي لرقم مجهول.",
    ],
}
TIPS["Phishing"] = [
    "متضغطش على الروابط في رسايل مش متأكد منها، وافتح الموقع أو التطبيق الرسمي بنفسك.",
    "الشركات الحقيقية مبتطلبش كلمة السر أو بيانات الدفع في رسالة.",
    "راجع اسم الدومين كويس قبل ما تدخل أي بيانات.",
]
TIPS["Investment Scam"] = [
    "مفيش استثمار بربح مضمون وبدون مخاطرة. ده أول علامة نصب.",
    "متودعش فلوس في منصة مش مرخّصة من الجهات الرسمية (زي الهيئة العامة للرقابة المالية).",
    "متنضمش لجروبات توصيات بتطلب فلوس مقدم.",
]
TIPS["Malicious URL"] = [
    "متفتحش الرابط ده، وامسح الرسالة.",
    "لو محتاج الخدمة فعلًا، اكتب عنوان الموقع الرسمي بنفسك في المتصفح.",
    "متدخلش أي بيانات على موقع ملوش https أو اسمه شبه جهة معروفة.",
]
TYPE_AR = {"Bank Fraud": "احتيال بنكي", "Lottery": "جوائز وهمية", "Job Scam": "وظائف وهمية", "Money Request Scam": "طلب تحويل أموال",
           "Impersonation": "انتحال جهة رسمية", "Phishing": "تصيّد (سرقة بيانات)", "Investment Scam": "استثمار وهمي", "Malicious URL": "رابط ضار"}
GENERIC_TIPS = ["متضغطش على الروابط المجهولة.", "متشاركش أي كود أو رقم سري مع حد.", "لو مش متأكد، اسأل حد موثوق أو الجهة نفسها."]

# ---------------------------------------------------------------- قواعد النص
def prep(text: str) -> str:
    t = str(text).translate(AR_DIGITS)
    t = TASHKEEL.sub("", t)
    t = re.sub("[إأآا]", "ا", t).replace("ى", "ي").replace("ة", "ه")
    t = t.replace("ی", "ي").replace("ک", "ك").replace("ھ", "ه")
    return re.sub(r"\s+", " ", t.lower())


VERB = r"(?:ابعت|ارسل|اكتب|ادخل|سجل|اعطي|ادي|ادينا|رد|ورينا|قولي|بلغ)\w*"
SECRET = r"(?:كود|رمز|otp|cvv|cvc|الرقم السري|رقم سري|pin|رقم البطاقه|رقم الكارت|باسورد|كلمه المرور|كلمه السر)"
RULES = [
    # id, regex, reason, strong?
    ("asks_secret", rf"{VERB}.{{0,30}}{SECRET}|{SECRET}.{{0,25}}{VERB}",
     "الرسالة بتطلب منك كود تحقق أو رقم سري أو بيانات بطاقة، والبنوك الحقيقية مبتطلبهاش أبدًا.", True),
    ("asks_id", r"(?:صوره|صورة|نسخه).{0,25}(?:بطاقه|الرقم القومي|الكارت|الهويه)|(?:ابعت|ارسل|ادخل).{0,25}الرقم القومي",
     "بتطلب صورة بطاقتك أو رقمك القومي، وده بيُستخدم في انتحال الشخصية.", True),
    ("asks_money", r"(?:ادفع|دفع|حول|سدد|اشحن|ابعتلي|بعتلي|ابعت).{0,35}(?:رسوم|مقدم|عمولة|عموله|ضريبه|غرامه|رصيد|كارت فودافون|جنيه)|(?:حوّل|حول)\w*.{0,20}(?:wallet|كاش|فودافون كاش|انستا)",
     "بتطلب منك تدفع أو تحوّل فلوس (رسوم/مقدم/غرامة) مقابل حاجة، وده أسلوب نصب معروف.", True),
    ("threat", r"(?:حظر|محظور|ايقاف|اغلاق|تجميد|تعليق|هيتقفل|هيتم الغاء|الغاء|فصل الخدمه|هتتسحب|القبض|الحجز|الاجراءات القانونيه)",
     "فيها تهديد بإيقاف أو حظر أو غرامة عشان تتصرف بسرعة.", False),
    ("urgency", r"(?:فورا|حالا|فورًا|دلوقتي حالا|عاجل|خلال \d+ ساعه|النهارده|اخر فرصه|اخر مهله|لفتره محدوده|الوقت ضيق|قبل نهايه اليوم|في اسرع وقت)",
     "فيها استعجال وضغط على الوقت عشان متفكرش.", False),
    ("prize", r"(?:فزت|كسبت|الفائز|جايزه|هديه من|قرعه|سحب (?:رمضان|الشهري|السنوي|الجوائز|جوائز|علي)|تم اختيار رقمك|محظوظ)",
     "بتقولك إنك كسبت جايزة أو اتختارت في سحب، وده أسلوب جوائز وهمية شائع.", False),
    ("call_me", r"(?:اتصل|كلمنا|كلم|تواصل).{0,30}(?:هذا الرقم|بهذا الرقم|الرقم|واتساب|الواتس|الواتساب)|(?:كلمنا|ابعت).{0,10}(?:واتساب|واتس)",
     "بتطلب منك تتواصل على رقم مجهول أو واتساب بدل القنوات الرسمية.", False),
    ("family", r"(?:انا ابنك|رقمي الجديد|تليفوني (?:اتسرق|ضاع)|نمرتي اتغيرت|رقمي اتغير|معيش فلوس|ابوك عمل حادثه|زميلك.{0,20}سلفه)",
     "بتطلب فلوس بحجة إن رقم أو تليفون حد قريب منك اتغير أو في ظرف طارئ.", True),
    ("job_promise", r"(?:راتب|مرتب|اكسب).{0,25}(?:يوميا|يوميًا|من غير خبره|بدون خبره|من البيت|من الموبايل)|شغل من البيت|فرصه ذهبيه",
     "بتوعد براتب كبير أو شغل سهل من غير خبرة، وده شائع في التوظيف الوهمي.", False),
    ("impersonate", r"(?:مصلحه الضرائب|شركه الكهرباء|النيابه العامه|وزاره الداخليه|التامينات الاجتماعيه|هيئه البريد|اداره المرور|مصلحه الجمارك|خدمه العملاء|البنك المركزي|البنك الاهلي|بنك مصر|cib)",
     "بتذكر اسم جهة رسمية أو بنك، والنصابين بينتحلوا أسماء الجهات دي.", False),
    ("franco", r"\b(?:7awel|ksbt|mabrook|3ashan|ba2anat|delwa2ty|geneh|e3mel|sadded|ed5ol)\b",
     "مكتوبة بالفرانكو (عربي بحروف إنجليزي)، وده شائع في رسايل النصب المنتشرة.", False),
]
EN_VERB = r"(?:send|reply(?: with)?|enter|provide|give(?: us)?|confirm|verify|type|share your|tell us|submit|text back)"
EN_SECRET = r"(?:otp|one[- ]time (?:code|password)|pin|cvv|cvc|password|passcode|card number|security code|verification code|login details)"
EN_NEG = re.compile(r"(?:do not|don't|dont|never|won't|will not|not to)\s*$")
EN_RULES = [
    ("asks_secret", rf"{EN_VERB}\b.{{0,30}}\b{EN_SECRET}",
     "الرسالة بتطلب منك كود تحقق أو رقم سري أو بيانات بطاقة، والبنوك الحقيقية مبتطلبهاش أبدًا.", True),
    ("asks_id", r"(?:send|upload|provide|attach).{0,25}(?:passport|national id|id card|ssn|social security|driver'?s licen[cs]e)",
     "بتطلب صورة بطاقتك أو جواز سفرك أو رقمك القومي، وده بيُستخدم في انتحال الشخصية.", True),
    ("asks_money", r"(?:pay|send|transfer|deposit|wire|buy)\b.{0,35}(?:fee|deposit|charge|gift card|recharge card|processing|registration|duty|fine|\$|£|€|egp|usd)|(?:processing|registration|admin|customs) fee",
     "بتطلب منك تدفع أو تحوّل فلوس (رسوم/مقدم/غرامة) مقابل حاجة، وده أسلوب نصب معروف.", True),
    ("threat", r"(?:suspended|blocked|locked|deactivated|terminated|will be closed|will be deleted|legal action|arrest|warrant|penalt(?:y|ies)|unauthori[sz]ed|unusual activity|suspicious activity)",
     "فيها تهديد بإيقاف أو حظر أو إجراء قانوني عشان تتصرف بسرعة.", False),
    ("urgency", r"(?:immediately|urgent|right now|act now|within \d+ ?(?:hours|hrs|minutes|mins)|final (?:warning|notice)|expires? (?:today|tonight)|last chance|limited time|asap)",
     "فيها استعجال وضغط على الوقت عشان متفكرش.", False),
    ("prize", r"(?:congratulations|you(?:'ve| have)? won|winner|lucky (?:winner|draw)|claim your (?:prize|reward|gift)|free gift|you(?:'ve| have) been selected|lottery|jackpot|prize)",
     "بتقولك إنك كسبت جايزة أو اتختارت في سحب، وده أسلوب جوائز وهمية شائع.", False),
    ("call_me", r"(?:call|text|whatsapp|message|contact)\b.{0,25}(?:\+?\d[\d ]{7,}|whatsapp|immediately)",
     "بتطلب منك تتواصل على رقم مجهول أو واتساب بدل القنوات الرسمية.", False),
    ("family", r"(?:lost my phone|new number|this is my new|i(?:'m| am) (?:stuck|in trouble)|hospital.{0,30}money|accidentally sent you money|mum|mom).{0,80}(?:send|transfer|money|pay|return)",
     "بتطلب فلوس بحجة إن رقم أو تليفون حد قريب منك اتغير أو في ظرف طارئ.", True),
    ("job_promise", r"(?:work from home|earn \$?\d[\d,]* ?(?:per|a|/) ?(?:day|week|hour)|no experience (?:needed|required)|get paid instantly|high[- ]paying|free visa)",
     "بتوعد براتب كبير أو شغل سهل من غير خبرة، وده شائع في التوظيف الوهمي.", False),
    ("invest", r"(?:double your money|guaranteed (?:profit|returns?)|risk[- ]free|zero risk|crypto|forex|trading signals|passive income|10x|vip group)",
     "بتوعد بأرباح مضمونة أو بدون مخاطرة، وده أسلوب نصب استثمار معروف.", False),
    ("impersonate", r"(?:tax authority|customs|police|microsoft support|apple support|amazon|paypal|netflix|dhl|fedex|usps|royal mail|your bank|bank alert|hmrc|irs)",
     "بتذكر اسم جهة أو شركة معروفة، والنصابين بينتحلوا أسماء الجهات دي.", False),
    ("parcel", r"(?:package|parcel|shipment).{0,50}(?:could not be delivered|held|on hold|address (?:is )?incomplete|failed|reschedule)",
     "رسالة 'شحنة متعذر توصيلها' شكل معروف من التصيّد.", False),
]
SAFE_HINT = re.compile(r"do not share|never share|never ask|will never|لا تشارك|لن تطلب|متشاركش|لا تفصح|لا تعطي|لا تخبر|لن يطلب",re.I)
PHONE_RE = re.compile(r"(?<!\d)(?:\+?20)?0?1[0125]\d{8}(?!\d)")


def _level(p: float) -> str:
    return "low" if p < LOW else ("suspicious" if p <= HIGH else "high")


# ---------------------------------------------------------------- قواعد الروابط
OFFICIAL = {
    "cibeg.com", "nbe.com.eg", "banquemisr.com", "alexbank.com", "qnbalahli.com", "hsbc.com.eg", "bdc.com.eg",
    "faisalbank.com.eg", "cbe.org.eg", "vodafone.com.eg", "orange.eg", "te.eg", "telecomegypt.com.eg", "etisalat.eg",
    "we.com.eg", "tax.gov.eg", "moi.gov.eg", "egypt.gov.eg", "fawry.com", "instapay.eg", "jumia.com.eg", "noon.com",
    "amazon.eg", "amazon.com", "google.com", "facebook.com", "whatsapp.com", "youtube.com", "wikipedia.org",
    "egyptair.com", "carrefouregypt.com", "talabat.com", "uber.com",
}
BRAND_TOKENS = {"cib", "cibeg", "nbe", "banquemisr", "misr", "vodafone", "orange", "etisalat", "fawry", "instapay", "qnb",
                "alexbank", "paypal", "amazon", "google", "facebook", "whatsapp", "netflix", "apple", "microsoft",
                "jumia", "carrefour", "samsung", "binance", "telecomegypt"}


def _official(host: str) -> bool:
    return host.endswith(".gov.eg") or host.endswith(".edu.eg") or any(host == d or host.endswith("." + d) for d in OFFICIAL)


class Analyzer:
    def __init__(self, model_dir: str = None):
        d = model_dir or os.path.dirname(os.path.abspath(__file__))
        self.m_text = joblib.load(os.path.join(d, "model_text.joblib"))
        self.m_type = joblib.load(os.path.join(d, "model_type.joblib"))
        up = os.path.join(d, "model_url.joblib")
        self.m_url, self.url_use = None, list(range(len(FEATURES)))
        if os.path.exists(up):
            obj = joblib.load(up)
            self.m_url, self.url_use = (obj["model"], obj["use"]) if isinstance(obj, dict) else (obj, self.url_use)
        self.i_scam = list(self.m_text.classes_).index("scam")

    @property
    def url_model_loaded(self) -> bool:
        return self.m_url is not None

    # ------------------------------------------------------------ روابط
    def analyze_url(self, url: str) -> dict:
        url = str(url).strip()
        host = host_of(url)
        reasons, strong = [], 0
        if not host:
            return {"url": url, "score": 0.5, "risk_level": "suspicious", "reasons": ["الرابط شكله غير صالح."]}
        if self.m_url is not None:
            p = float(self.m_url.predict_proba(build_matrix([url])[:, self.url_use])[0, 1])
        else:
            p = 0.15  # من غير موديل: بنعتمد على القواعد بس
        official = _official(host)
        parts = host.split(".")
        tokens = set(re.split(r"[.\-_0-9]+", host)) - {""}
        if official:
            p = min(p, 0.08)
            reasons.append("الدومين من الدومينات الرسمية المعروفة.")
        else:
            if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", host):
                reasons.append("الرابط بعنوان IP بدل اسم موقع، وده نادر في المواقع الحقيقية."); p = max(p, 0.75); strong += 1
            if host in SHORTENERS:
                reasons.append("رابط مختصر بيخبّي الوجهة الحقيقية."); p = max(p, 0.55)
            if parts[-1] in SUSPICIOUS_TLDS:
                reasons.append(f"امتداد الدومين (.{parts[-1]}) كتير بيُستخدم في المواقع المشبوهة."); p = max(p, 0.5)
            hit = sorted(tokens & BRAND_TOKENS)
            if hit:
                reasons.append(f"اسم جهة معروفة ({hit[0]}) جوه دومين مش رسمي، وده أسلوب تقليد مواقع."); p = max(p, 0.8); strong += 1
            if "xn--" in host:
                reasons.append("الدومين بيستخدم حروف مموّهة (punycode)."); p = max(p, 0.6)
            if host.count("-") >= 3:
                reasons.append("الدومين فيه شرطات كتير."); p = max(p, 0.45)
            if "@" in url:
                reasons.append("الرابط فيه علامة @ وده بيخدع في الوجهة الحقيقية."); p = max(p, 0.7)
            if url.lower().startswith("http://"):
                reasons.append("الرابط من غير تشفير (http مش https).")
            if re.search(r"login|verify|update|secure|confirm|claim|gift", url.lower()):
                reasons.append("الرابط فيه كلمات زي login/verify/claim بتتكرر في روابط النصب.")
        return {"url": url, "host": host, "score": round(p, 3), "risk_level": _level(p), "reasons": reasons}

    # ------------------------------------------------------------ نص
    def analyze_text(self, text: str, _ocr_conf: float = None) -> dict:
        raw = str(text or "").strip()
        if len(raw) < 3:
            raise ValueError("النص قصير جدًا للتحليل")
        p = float(self.m_text.predict_proba([norm_full(raw)])[0, self.i_scam])
        t = prep(raw)
        reasons, strong = [], 0
        for _id, rx, why, is_strong in RULES:
            if re.search(rx, t):
                reasons.append(why)
                strong += is_strong
        hit_ids = {i for i, rx, _, _ in RULES if re.search(rx, t)}
        for _id, rx, why, is_strong in EN_RULES:
            m = None
            for cand in re.finditer(rx, t):
                if _id == "asks_secret" and EN_NEG.search(t[max(0, cand.start() - 14):cand.start()]):
                    continue  # "do not share your OTP" = تحذير سليم مش طلب
                m = cand
                break
            if m and why not in reasons:
                reasons.append(why); hit_ids.add(_id)
                strong += is_strong
        if SAFE_HINT.search(t) and "asks_secret" not in hit_ids:
            strong = 0  # رسالة تحذيرية سليمة ("لا تشارك الكود" / "do not share")
        # الروابط والأرقام جوه الرسالة
        urls = []
        for m in list(URL_RE.finditer(raw))[:3]:
            u = m.group(0).rstrip(".,،)")
            r = self.analyze_url(u)
            urls.append(r)
            if r["risk_level"] != "low":
                reasons.append(f"الرابط {u[:40]} مشبوه: " + (r["reasons"][0] if r["reasons"] else "درجة خطورته عالية."))
                p = max(p, 0.85 * r["score"])
                strong += r["risk_level"] == "high"
            elif urls and not r["reasons"]:
                pass
        if not urls and re.search(r"https?://|www\.", raw):
            pass
        if PHONE_RE.search(raw) and any(re.search(rx, t) for i, rx, _, _ in RULES if i in ("call_me", "threat")):
            reasons.append("فيها رقم تليفون بتطلب منك تتصل بيه، وده شائع في نصب البنوك والجوائز.")
        # رفع الدرجة بالقواعد القوية (حد أدنى)
        if strong >= 2:
            p = max(p, 0.75)
        elif strong == 1:
            p = max(p, 0.5)
        if _ocr_conf is not None and _ocr_conf < 60:
            reasons.append(f"جودة الصورة ضعيفة (ثقة قراءة النص {_ocr_conf:.0f}%)، فالنتيجة أقل دقة.")
        level = _level(p)
        if level != "low" and not reasons:
            reasons = ["صياغة الرسالة وأسلوبها قريبين من رسايل نصب معروفة (حكم النموذج، من غير مؤشر محدد)."]
        stype, tips = None, GENERIC_TIPS
        if level != "low":
            pt = self.m_type.predict_proba([norm_full(raw)])[0]
            stype = str(self.m_type.classes_[int(np.argmax(pt))])
            tips = TIPS.get(stype, GENERIC_TIPS)
        if level == "low":  # إشارات ضعيفة لوحدها مش بتبرر تحذير، فمنعرضهاش كأسباب
            reasons = ["مفيش مؤشرات نصب واضحة في الرسالة."]
            urls = [u for u in urls]
        conf = p if level != "low" else 1 - p
        if _ocr_conf is not None:
            conf *= min(1.0, 0.6 + _ocr_conf / 250)
        return {
            "risk_level": level, "scam_type": stype, "confidence": round(float(conf), 3), "score": round(p, 3),
            "reasons": reasons, "tips": tips, "urls": urls, "disclaimer": DISCLAIMER,
        }

    # ------------------------------------------------------------ واجهة موحّدة
    def analyze(self, kind: str, content, ) -> dict:
        kind = (kind or "").lower()
        if kind == "text":
            return {"input_type": "text", **self.analyze_text(content)}
        if kind == "url":
            r = self.analyze_url(content)
            p = r["score"]
            level = r["risk_level"]
            stype = None
            if level != "low":
                stype = "Phishing" if any("جهة معروفة" in x for x in r["reasons"]) else "Malicious URL"
            tips = TIPS.get(stype, GENERIC_TIPS) if level != "low" else GENERIC_TIPS
            return {"input_type": "url", "risk_level": level, "scam_type": stype,
                    "confidence": round(p if level != "low" else 1 - p, 3), "score": p,
                    "reasons": r["reasons"] or ["مفيش مؤشرات واضحة في شكل الرابط."], "tips": tips,
                    "urls": [r], "disclaimer": DISCLAIMER}
        if kind == "image":
            from ocr import extract_text
            text, conf = extract_text(content)
            if len(text.strip()) < 8:
                raise ValueError("معرفناش نقرا نص كفاية من الصورة. جرّب صورة أوضح.")
            out = self.analyze_text(text, _ocr_conf=conf)
            return {"input_type": "image", "extracted_text": text, "ocr_confidence": round(conf, 1), **out}
        raise ValueError("type لازم يكون text أو url أو image")


# ---------------------------------------------------------------- العقد مع الـ Backend (ASP.NET)
LEVEL_OUT = {"low": "Low", "suspicious": "Suspicious", "high": "High"}
CONTENT_TYPES = {"text": "text", "sms": "text", "email": "text", "url": "url"}
MAX_CHARS = 5000
_TAG_RE = re.compile(r"<[^>]+>")
_ONLY_URL = re.compile(r"^\s*(?:https?://|www\.)\S+\s*$|^\s*[\w.-]+\.[a-z]{2,}(?:/\S*)?\s*$", re.I)


def build_summary(res: dict) -> str:
    """ملخص عربي واضح للمستخدم (حد أقصى 2000 حرف)."""
    lvl, score = res["risk_level"], int(round(res["score"] * 100))
    stype = res.get("scam_type")
    reasons = [r for r in res["reasons"] if not r.startswith("مفيش مؤشرات")][:3]
    noun = "الرابط" if res.get("input_type") == "url" else "الرسالة"
    if lvl == "low":
        out = f"{noun} تبدو آمنة على الأغلب، ومفيش فيها مؤشرات نصب واضحة." if noun == "الرسالة" else "الرابط يبدو آمنًا على الأغلب، ومفيش فيه مؤشرات نصب واضحة."
        if res.get("urls") and noun == "الرسالة":
            out += " الروابط الموجودة فيها مفيهاش علامات خطورة واضحة."
        out += " ومع كده، متشاركش أي كود تحقق أو بيانات بنكية مع حد."
        return out
    head = f"تحذير: {noun} عالي الخطورة" if noun == "الرابط" and lvl == "high" else (
        "تحذير: الرسالة عالية الخطورة" if lvl == "high" else (f"انتبه: {noun} مشبوه" if noun == "الرابط" else "انتبه: الرسالة مشبوهة"))
    out = f"{head} (درجة الخطورة {score}%)"
    if stype:
        out += f"، والنوع المحتمل: {TYPE_AR.get(stype, stype)}"
    out += "."
    if reasons:
        out += " الأسباب: " + " ".join(f"({i}) {r}" for i, r in enumerate(reasons, 1))
    tips = res.get("tips") or []
    if tips:
        out += " النصيحة: " + tips[0]
    return out[:2000]


def to_contract(res: dict) -> dict:
    """بيحوّل رد الـ analyzer للشكل المطلوب بالظبط (riskLevel/riskScore/scamType/summary)."""
    lvl = LEVEL_OUT[res["risk_level"]]
    return {
        "riskLevel": lvl,
        "riskScore": max(0, min(100, int(round(res["score"] * 100)))),
        "scamType": None if lvl == "Low" else (res.get("scam_type") or "Phishing")[:100],
        "summary": build_summary(res),
    }


def analyze_contract(self, content_type: str, content: str) -> dict:
    kind = CONTENT_TYPES.get(str(content_type).strip().lower())
    if kind is None:
        raise ValueError('contentType لازم يكون واحد من: "Text" أو "Sms" أو "Url" أو "Email"')
    content = str(content or "").strip()
    if str(content_type).strip().lower() == "email":
        content = re.sub(r"\s+", " ", _TAG_RE.sub(" ", content)).strip()
    content = content[:MAX_CHARS]
    if kind == "text" and _ONLY_URL.match(content):
        kind = "url"  # رسالة كلها لينك واحد
    return to_contract(self.analyze(kind, content))


Analyzer.analyze_contract = analyze_contract
