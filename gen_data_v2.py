"""مولّد داتا الرسايل - النسخة 2 (تنوع أكبر).

الفكرة: كل رسالة نصب بتتركّب من 4 أجزاء: افتتاحية + ادعاء + إجراء مطلوب + استعجال.
ده بيطلّع آلاف الرسايل المختلفة بدل 7 قوالب بس.
كل رسالة ليها group_id = (النوع + رقم الادعاء)، وده بيستخدم في التقييم عشان
الادعاء اللي في الاختبار يكون جديد على الموديل.

تشغيل:  py -3.12 gen_data_v2.py   ->  aman_synthetic_v2.csv

مهم: الداتا دي مولّدة (is_synthetic=1). التقييم الحقيقي لازم يبقى على real_test.csv.
"""
import csv
import random
import sys

random.seed(11)

BANKS = ["البنك الأهلي", "بنك مصر", "CIB", "بنك القاهرة", "QNB", "بنك الإسكندرية", "بنك فيصل"]
BANK_SLUG = ["nbe", "banquemisr", "cib-egypt", "bdc", "qnb-eg", "alexbank", "faisal"]
WALLETS = ["فودافون كاش", "اتصالات كاش", "أورنج كاش", "WE Pay", "إنستا باي"]
BRANDS = ["فودافون", "أورنج", "اتصالات", "كارفور", "سامسونج", "واتساب", "جوميا", "أمازون"]
BRAND_SLUG = ["vodafone", "orange", "etisalat", "carrefour", "samsung", "whatsapp", "jumia", "amazon"]
GOVS = ["مصلحة الضرائب", "شركة الكهرباء", "النيابة العامة", "وزارة الداخلية", "التأمينات الاجتماعية",
        "هيئة البريد", "إدارة المرور", "مصلحة الجمارك"]
GOV_SLUG = ["eta-gov", "elec-eg", "ppo-gov", "moi-eg", "nosi-gov", "egpost", "traffic-eg", "customs-eg"]
WORDS = ["verify", "secure", "update", "login", "gift", "claim", "check", "confirm", "pay", "online"]
TLDS = ["com", "net", "top", "xyz", "info", "online", "site", "live"]
NAMES = ["محمد", "أحمد", "منى", "سارة", "كريم", "هبة", "عمر", "يوسف", "مصطفى", "نور"]
AMOUNTS = ["500", "1000", "1500", "2000", "3000", "5000", "7500", "10000", "25000", "50000"]
SMALL = ["50", "75", "100", "150", "200", "300", "500"]
SAL = ["300", "500", "800", "1000", "1500"]
SAL2 = ["8000", "10000", "15000", "20000"]
SHOPS = ["كارفور", "سبينس", "طلبات", "أوبر", "هايبر وان", "فودافون", "صيدلية العزبي", "جوميا"]
APPS = ["أوبر", "طلبات", "واتساب", "انستجرام", "فيسبوك", "تيليجرام"]
UTIL = ["الكهرباء", "الغاز", "المياه", "الإنترنت", "التليفون الأرضي"]
SUBJ = ["الرياضة", "الفيزياء", "البرمجة", "قواعد البيانات", "الإحصاء", "الشبكات"]
DAYS = ["الأحد", "الاتنين", "التلات", "الأربع", "الخميس", "السبت"]


def rnd(n):
    return "".join(random.choice("0123456789") for _ in range(n))


def url_for(slug=None):
    slug = slug or random.choice(BRAND_SLUG + BANK_SLUG + GOV_SLUG)
    if random.random() < 0.3:
        return random.choice(["bit.ly/", "cutt.ly/", "tinyurl.com/", "t.ly/"]) + \
               "".join(random.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(6))
    http = random.choice(["http://", "https://", "https://", ""])
    sep = random.choice(["-", "-", ""])
    path = random.choice(["", "", "/login", "/verify", "/pay", "/claim"])
    return f"{http}{slug}{sep}{random.choice(WORDS)}.{random.choice(TLDS)}{path}"


def slots(extra_slug=None):
    b = random.randrange(len(BANKS))
    br = random.randrange(len(BRANDS))
    g = random.randrange(len(GOVS))
    slug = {"bank": BANK_SLUG[b], "brand": BRAND_SLUG[br], "gov": GOV_SLUG[g]}.get(extra_slug)
    return dict(
        bank=BANKS[b], brand=BRANDS[br], gov=GOVS[g], amt=random.choice(AMOUNTS),
        fee=random.choice(SMALL), n=random.choice(["500", "1000", "1500", "2", "10", "20"]),
        wallet=random.choice(WALLETS), name=random.choice(NAMES), sal=random.choice(SAL),
        sal2=random.choice(SAL2), url=url_for(slug),
    )


# ---------------- أنواع النصب ----------------
SCAM = {
    "سرقة بيانات بنكية": dict(
        key="bank",
        openers=["", "عاجل:", "تنبيه أمني:", "عزيزي العميل،", "⚠️", "من خدمة عملاء {bank}:"],
        claims=[
            "تم إيقاف بطاقتك {bank} مؤقتًا لأسباب أمنية",
            "حسابك في {bank} تم تجميده بسبب نشاط مشبوه",
            "تم رصد محاولة دخول غير مصرح بها على حسابك في {bank}",
            "فشلت عملية التحقق من هويتك في {bank}",
            "بطاقتك الائتمانية على وشك الإلغاء",
            "تم تعليق خدمة الموبايل البنكي الخاصة بك",
            "في عملية سحب بمبلغ {amt} جنيه من كارتك ومحتاجين نأكدها",
            "رصيد نقاطك في {bank} هينتهي النهاردة",
            "لازم تحدّث بياناتك المصرفية حسب تعليمات البنك المركزي",
            "تم تفعيل خدمة جديدة على حسابك بدون علمك",
        ],
        actions=[
            "اضغط على الرابط وحدّث بياناتك {url}",
            "سجّل دخولك من هنا لتأكيد هويتك {url}",
            "ابعتلنا كود OTP اللي وصلك عشان نلغي العملية",
            "ادخل رقم البطاقة والـ CVV وتاريخ الانتهاء على {url}",
            "رد برقمك السري عشان نوقف العملية",
            "كلمنا واتساب وابعت صورة البطاقة من الوش والضهر",
            "أكد بياناتك الآن {url}",
            "ادخل على الموقع وسجل بيانات الكارت {url}",
        ],
        urgency=["خلال 24 ساعة", "قبل نهاية اليوم", "فورًا لتجنب إغلاق الحساب", "في أسرع وقت", "", "", "الوقت ضيق"],
    ),
    "جوائز وهمية": dict(
        key="brand",
        openers=["", "مبروك 🎉", "عاجل!", "🎁", "تهانينا"],
        claims=[
            "مبروك! تم اختيار رقمك للفوز بجائزة {amt} جنيه من {brand}",
            "أنت الفائز رقم {n} من عملاء {brand}",
            "كسبت موبايل جديد في سحب {brand} السنوي",
            "فزت برحلة عمرة مجانية من {brand}",
            "{brand} بتوزع {amt} جنيه رصيد مجاني على المستخدمين",
            "تم ترشيحك للحصول على سيارة هدية من {brand}",
            "رقمك طلع في قرعة {brand} الشهرية",
            "إنت محظوظ! جايزتك من {brand} جاهزة",
            "تم اختيارك للحصول على قسيمة شراء بقيمة {amt} جنيه",
            "كسبت {n} جيجا مجانًا من {brand}",
        ],
        actions=[
            "لاستلام الجائزة اضغط {url}",
            "أكد بياناتك عشان نبعتلك الجائزة {url}",
            "ادفع {fee} جنيه رسوم شحن وهنوصلها لحد بيتك",
            "شارك الرسالة مع 10 من أصحابك واضغط {url}",
            "ابعت صورة البطاقة وكلمنا واتساب",
            "سجل بياناتك هنا {url}",
            "حوّل {fee} جنيه رسوم تسجيل على {wallet}",
            "ادخل على الرابط واختار هديتك {url}",
        ],
        urgency=["العرض ينتهي النهاردة", "لفترة محدودة", "خلال 12 ساعة", "", "", "آخر فرصة"],
    ),
    "توظيف وهمي": dict(
        key="none",
        openers=["", "فرصة ذهبية!", "عاجل:", "مطلوب فورًا", "💼"],
        claims=[
            "مطلوب موظفين شغل من البيت براتب {sal} جنيه يوميًا",
            "فرصة عمل في شركة كبيرة براتب {sal2} جنيه شهريًا من غير خبرة",
            "وظيفة مضمونة بالخارج مع تأشيرة وسكن",
            "محتاجين مندوبين تسويق بالعمولة والأرباح {sal} جنيه يوميًا",
            "تعيين فوري في شركة بترول",
            "اكسب {sal} جنيه يوميًا من الموبايل بتقييم المنتجات",
            "مطلوب مدخلي بيانات أونلاين بدون مؤهل",
            "وظائف خالية في المطار والشركات الحكومية",
            "فرصة استثمار مضمونة بأرباح {sal} جنيه أسبوعيًا",
            "مطلوب مترجمين أونلاين والشركة بتدفع بالدولار",
        ],
        actions=[
            "كلمنا واتساب دلوقتي",
            "ادفع {fee} جنيه رسوم تسجيل على {wallet} لحجز مكانك",
            "ابعت اسمك ورقمك القومي وصورة البطاقة",
            "حوّل {fee} جنيه مقدم عقد وهنبعتلك العقد",
            "سجل من هنا {url}",
            "ادفع {fee} جنيه ملف طبي وهنحدد لك موعد المقابلة",
            "اشترك بـ {fee} جنيه بس وابدأ شغل النهاردة",
            "ابعتلنا رقم حسابك البنكي لتحويل الراتب",
        ],
        urgency=["العدد محدود", "التقديم لحد بكرة بس", "", "", "الأماكن محدودة", "ابدأ فورًا"],
    ),
    "طلب تحويل أموال": dict(
        key="none",
        openers=["", "عاجل", "ألو", "إنت فين؟", "معلش"],
        claims=[
            "أنا ابنك، نمرتي اتغيرت",
            "ماما أنا في موقف وتليفوني اتسرق",
            "يا فندم أنا حولت لحضرتك مبلغ {amt} جنيه بالغلط",
            "أنا {name} صاحبك، عربيتي عطلت ومعيش فلوس",
            "يا حاج أخوك دخل المستشفى وعايزين فلوس العملية",
            "معاك {name} من مكتب المحامي، القضية محتاجة أتعاب",
            "أنا {name} زميلك، محتاج سلفة صغيرة ضروري",
            "أبوك عمل حادثة ومحتاجين مبلغ للمستشفى",
            "أنا في مشكلة كبيرة ومحتاج مساعدتك بس متقولش لحد",
            "يا باشا حصل ظرف طارئ ومحتاج أستلف منك",
        ],
        actions=[
            "حوّل لي {amt} جنيه ضروري على {wallet}",
            "ردهم لي على نفس الرقم حالًا",
            "ابعتلي {amt} جنيه وأرجعهم لك بكرة",
            "كلمني على الرقم ده وابعتلي {amt} جنيه",
            "حوّل على {wallet} وهفهمك بعدين",
            "محتاج {amt} جنيه دلوقتي حالًا",
            "ابعتلي الفلوس على الرقم ده ومتكلمنيش على النمرة القديمة",
            "اشحنلي كارت فودافون بـ {amt} جنيه",
        ],
        urgency=["ضروري جدًا", "دلوقتي حالًا", "", "", "الموضوع مستعجل", "قبل ما الوقت يعدي"],
    ),
    "انتحال جهة رسمية": dict(
        key="gov",
        openers=["", "إشعار رسمي:", "عاجل ‼️", "تنبيه:"],
        claims=[
            "{gov}: مستحق عليك غرامة {amt} جنيه",
            "{gov}: تم رصد مخالفة باسمك",
            "{gov}: شحنتك محتجزة في المخزن",
            "{gov}: سيتم فصل الخدمة عن عدادك اليوم بسبب فاتورة متأخرة",
            "استدعاء رسمي من {gov}",
            "{gov}: لازم تحدّث بياناتك الشخصية ورقمك القومي",
            "{gov}: تم إيقاف معاشك لحين تحديث بياناتك",
            "{gov}: يوجد طرد باسمك في الجمارك عليه رسوم",
            "{gov}: تم تجميد حسابك لوجود متأخرات",
            "{gov}: مبلغ مسترد لك بقيمة {amt} جنيه",
            "{gov}: رخصتك هتتسحب بسبب مخالفات غير مسددة",
        ],
        actions=[
            "ادفع خلال 48 ساعة لتجنب الإجراءات القانونية {url}",
            "سدد الآن عبر الرابط لتفادي الحجز {url}",
            "ادفع {fee} جنيه رسوم تسليم من هنا {url}",
            "حدّث بياناتك الآن {url}",
            "سدد الغرامة فورًا لتفادي القبض عليك {url}",
            "ادخل بياناتك البنكية لاسترداد المبلغ {url}",
            "ابعت صورة بطاقتك الشخصية على الواتساب",
            "اضغط هنا لحل المشكلة {url}",
        ],
        urgency=["", "", "آخر مهلة النهاردة", "خلال 48 ساعة", "قبل الحجز", "عاجل"],
    ),
}

FRANCO = {
    "سرقة بيانات بنكية": "7asabak fe {bank} etwa2af. e3mel update lel ba2anat delwa2ty {url}",
    "جوائز وهمية": "mabrook ksbt gaza2a {amt} geneh men {brand}. e5tar el link {url}",
    "توظيف وهمي": "fors 3amal men el beit. el mortab {sal} fel yom. ebaat {fee} geneh ras mal",
    "طلب تحويل أموال": "ana {name} nemrty etghayaret. 7awel {amt} geneh 3al {wallet} 3ashan darory",
    "انتحال جهة رسمية": "{gov}: fe mokhalfa 3alek. sadded {amt} geneh delwa2ty {url}",
}


def build_scam(stype, spec, claim_idx):
    s = slots(spec["key"])
    opener = random.choice(spec["openers"]).format(**s)
    claim = spec["claims"][claim_idx].format(**s)
    action = random.choice(spec["actions"]).format(**s)
    urg = random.choice(spec["urgency"])
    order = random.random()
    if order < 0.8:
        txt = f"{opener} {claim}. {action} {urg}"
    elif order < 0.9:
        txt = f"{opener} {action} {urg}. {claim}"
    else:
        txt = f"{opener} {claim} {urg}. {action}"
    return " ".join(txt.split())


# ---------------- الرسايل السليمة ----------------
CHAT = [
    "هتيجي النهاردة ولا لأ؟", "اشتريلي عيش وانت راجع", "كل سنة وانتم طيبين", "مبروك النجاح يا بطل ربنا يوفقك",
    "مبروك الخطوبة ألف مبروك", "عاجل: الدكتور قال الامتحان اتقدم يوم الأحد", "إنت فين؟ أنا مستنيك تحت",
    "ابعتلي اللوكيشن", "الله يسلمك شكرا يا صاحبي", "تعالى نتغدى النهاردة", "ماما بتقولك متنساش الدوا",
    "ألف سلامة عليك", "تمام هبعتلك الملف دلوقتي", "كلمني لما تفضى", "شفت الواتساب؟", "حجزت لنا الطاولة الساعة 8",
    "نسيت المفتاح في العربية", "الجو حر النهاردة", "مبروك المولود تتربى في عزكم", "الاجتماع اتأجل لبكرة",
    "هنتقابل في الكلية الساعة 10", "ابعتلي الواجب لو سمحت", "شكرا على الهدية", "وصلت بالسلامة",
    "المباراة بكرة الساعة 9", "عدّى عليا بعد المغرب", "خلصت الشغل ولا لسه؟", "طمني عليك",
    "هاتلي معاك الشاحن", "ربنا يشفيه ويقومه بالسلامة", "صباح الخير عامل إيه؟", "تسلم إيدك الأكل تحفة",
    "مبروك الشغل الجديد", "لا إله إلا الله، ربنا يصبّرك", "هنسافر الجمعة إن شاء الله",
]


def safe_msg():
    b = random.choice(BANKS)
    amt = random.choice(AMOUNTS + SMALL)
    bal = random.choice(AMOUNTS)
    otp = str(random.randint(1000, 999999))
    last = rnd(4)
    shop = random.choice(SHOPS)
    app = random.choice(APPS)
    ref = rnd(random.choice([6, 8, 10]))
    date = f"{random.randint(1, 28)}/{random.randint(1, 12)}"
    name = random.choice(NAMES)
    t = random.randrange(40)
    if t == 0:
        return "bank0", f"تم خصم {amt} جنيه من حسابك المنتهي بـ {last} لدى {shop}. الرصيد المتاح {bal} جنيه. {b}"
    if t == 1:
        return "bank1", f"تم إيداع {amt} جنيه في حسابك المنتهي بـ {last}. {b}"
    if t == 2:
        return "bank2", f"تم تنفيذ تحويل لحظي من حسابكم رقم {last} بمبلغ {amt} جم إلى {name} رقم مرجعي {ref} للمزيد اتصل ب 19888"
    if t == 3:
        return "bank3", f"عملية شراء بقيمة {amt} جنيه على كارت {last} في {shop}. لو مش إنت اتصل بالخط الساخن."
    if t == 4:
        return "bank4", f"تم سحب {amt} جنيه من ATM بتاريخ {date}. الرصيد {bal} جنيه."
    if t == 5:
        return "otp0", f"كود التحقق الخاص بك هو {otp}. لا تشاركه مع أي شخص."
    if t == 6:
        return "otp1", f"{otp} هو رمز التفعيل الخاص بك في تطبيق {app}. صالح لمدة 5 دقائق."
    if t == 7:
        return "otp2", f"رمز التأكيد {otp}. {b} لن تطلب منك هذا الرمز أبدًا."
    if t == 8:
        return "otp3", f"استخدم الكود {otp} لتسجيل الدخول إلى {app}."
    if t == 9:
        return "tel0", f"رصيدك الحالي {random.randint(5, 300)} جنيه. باقتك تنتهي بتاريخ {date}."
    if t == 10:
        return "tel1", f"مبروك كسبت {random.choice(['500', '1000', '1500'])} وحدة لأنك جددت باقة فليكس. للاستمتاع بالعرض اطلب *{random.randint(100, 999)}*{random.randint(10, 99)}# قبل آخر اليوم"
    if t == 11:
        return "tel2", f"عرض خاص: {random.choice([5, 10, 20])} جيجا بـ {random.choice(SMALL)} جنيه. للاشتراك اطلب *{random.randint(100, 999)}#"
    if t == 12:
        return "tel3", f"تم تجديد باقتك بنجاح. المتبقي {random.choice([3, 8, 15, 30])} جيجا حتى {date}."
    if t == 13:
        return "bill0", f"تم سداد فاتورة {random.choice(UTIL)} بنجاح بقيمة {amt} جنيه. رقم العملية {ref}"
    if t == 14:
        return "bill1", f"فاتورة {random.choice(UTIL)} المستحقة {amt} جنيه، آخر موعد للسداد {date}. للدفع من التطبيق الرسمي."
    if t == 15:
        return "del0", f"طلبك من {shop} في الطريق، المندوب هيوصل خلال {random.choice([15, 20, 30, 40])} دقيقة."
    if t == 16:
        return "del1", f"لتتبع شحنتك ادخل على الموقع الرسمي {random.choice(['bosta.co', 'aramex.com', 'egyptpost.org'])} واكتب رقم الشحنة {ref}"
    if t == 17:
        return "del2", f"المندوب وصل قدام العمارة، رقم الأوردر {ref}."
    if t == 18:
        return "uni0", f"محاضرة {random.choice(SUBJ)} اتأجلت للساعة {random.choice([10, 11, 12, 1, 2])} في قاعة {random.randint(1, 12)}."
    if t == 19:
        return "uni1", f"الاجتماع اتحدد يوم {random.choice(DAYS)} الساعة {random.choice([9, 10, 11, 1, 2, 3])}، ابعتلي الملف قبلها."
    if t == 20:
        return "uni2", f"نتيجة امتحان {random.choice(SUBJ)} نزلت على الموقع."
    if t == 21:
        return "uni3", f"مطلوب تسليم التكليف قبل يوم {random.choice(DAYS)}."
    if t == 22:
        return "alert0", f"تنبيه أمني من {b}: تم تسجيل دخول لحسابك من جهاز جديد. لو مش إنت كلم خدمة العملاء على الرقم الموجود ورا الكارت."
    if t == 23:
        return "alert1", f"بطاقتك هتنتهي الشهر الجاي. لتجديدها زور أقرب فرع {b} أو كلم الخط الساخن."
    if t == 24:
        return "alert2", f"نذكرك إن قسط البطاقة {amt} جنيه يستحق يوم {date}. تقدر تسدد من التطبيق."
    if t == 25:
        return "pay0", f"تم تحويل {amt} جنيه إلى {name} عبر {random.choice(WALLETS)}. رقم المعاملة {ref}"
    if t == 26:
        return "pay1", f"استلمت {amt} جنيه من {name} على {random.choice(WALLETS)}. رصيدك الحالي {bal} جنيه."
    if t == 27:
        return "doc0", f"موعد زيارة الدكتور {name} يوم {random.choice(DAYS)} الساعة {random.randint(4, 8)} مساءً. للتأكيد رد بنعم."
    if t == 28:
        return "doc1", f"نتيجة التحاليل جاهزة، تقدر تستلمها من المعمل أو من الموقع الرسمي."
    # 29-39: دردشة (أكتر نسبة)
    c = random.choice(CHAT)
    return f"chat{CHAT.index(c)}", c


def generate(per_type=600, n_safe=3000):
    rows, seen = [], set()

    def add(text, label, stype, gid):
        text = " ".join(text.split())
        if text in seen:
            return False
        seen.add(text)
        rows.append({"text": text, "label": label, "scam_type": stype, "group_id": gid, "is_synthetic": 1})
        return True

    for stype, spec in SCAM.items():
        count, tries = 0, 0
        n_claims = len(spec["claims"])
        while count < per_type and tries < per_type * 40:
            tries += 1
            if random.random() < 0.06:  # فرانكو
                s = slots(spec["key"])
                if add(FRANCO[stype].format(**s), "scam", stype, f"{stype}_franco"):
                    count += 1
                continue
            ci = random.randrange(n_claims)
            if add(build_scam(stype, spec, ci), "scam", stype, f"{stype}_{ci}"):
                count += 1

    count, tries = 0, 0
    while count < n_safe and tries < n_safe * 40:
        tries += 1
        gid, txt = safe_msg()
        if add(txt, "safe", "", f"safe_{gid}"):
            count += 1
    random.shuffle(rows)
    return rows


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "aman_synthetic_v2.csv"
    data = generate()
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "scam_type", "group_id", "is_synthetic"])
        w.writeheader()
        w.writerows(data)
    n_scam = sum(r["label"] == "scam" for r in data)
    print(f"wrote {len(data)} rows to {out}  (scam={n_scam}, safe={len(data) - n_scam})")
