"""مولّد داتا الرسايل - النسخة 3 (زيادة الداتا + تنوع مصري أكبر).

بيبني فوق gen_data_v2 وبيزوّد:
  - ادعاءات وإجراءات وافتتاحيات جديدة لكل نوع نصب (لهجة مصرية أكتر).
  - رسايل نصب من غير لينك (اتصال/واتساب/تحويل) وبصياغات مختلفة.
  - رسايل سليمة "صعبة" شكلها قريب من النصب (إشعارات رسمية حقيقية، عروض شركات، أكواد).
  - تشويش إملائي خفيف (حروف مكررة، همزات ناقصة، علامات) زي الرسايل الحقيقية.
تشغيل:  py -3.12 gen_data_v3.py   ->  aman_synthetic_v3.csv  (8,000 رسالة)

مهم: الداتا مولّدة (is_synthetic=1). التقييم الحقيقي لازم يبقى على رسايل حقيقية.
"""
import csv
import random
import sys

import gen_data_v2 as g

random.seed(33)

_orig_slots = g.slots


def _slots(extra_slug=None):
    d = _orig_slots(extra_slug)
    d["phone"] = random.choice(["01", "05", "010", "011", "012", "015"]) + g.rnd(random.choice([8, 9]))
    return d


g.slots = _slots

# ---------- توسيع أنواع النصب ----------
S = g.SCAM
S["سرقة بيانات بنكية"]["openers"] += ["تحذير هام:", "خدمة العملاء:", "🚨", "إشعار من البنك:"]
S["سرقة بيانات بنكية"]["claims"] += [
    "تم تقييد بطاقتك لحد ما تأكد بياناتك",
    "في خصم غريب على كارت {bank} بقيمة {amt} جنيه",
    "حسابك هيتقفل لو متحدّثتش الداتا النهاردة",
    "تم إرسال كود تحقق لرقمك غلطًا",
    "عميلنا العزيز بطاقتك انتهت وهنبعتلك واحدة جديدة",
    "تم رفض آخر عملية على حسابك ومحتاجين نراجعها معاك",
]
S["سرقة بيانات بنكية"]["actions"] += [
    "ابعتلنا الكود اللي وصلك على الرسايل",
    "كلم الرقم ده وادّينا بياناتك لتحديث الحساب",
    "افتح الرابط واكتب الرقم السري {url}",
    "رد علينا بآخر 4 أرقام والـ CVV",
]
S["سرقة بيانات بنكية"]["claims"] += [
    "تم حظر بطاقة الصراف الآلي الخاصة بك",
    "تم إغلاق بطاقة الصرف الخاصة بك ولم يتم تحديث بياناتك",
    "بطاقتك محظورة لعدم التحديث",
    "حسابك البنكي موقوف حتى إشعار آخر",
]
S["سرقة بيانات بنكية"]["actions"] += [
    "اتصل بهذا الرقم على الفور للتحديث {phone}",
    "للتحديث تواصل مع الرقم {phone}",
    "اتصل بنا الآن على {phone} لإعادة تفعيل البطاقة",
]
S["جوائز وهمية"]["openers"] += ["ألف مبروك", "يا مبروك", "خبر حلو!"]
S["جوائز وهمية"]["claims"] += [
    "مبروك كسبت ايفون 15 من {brand}",
    "تم اختيارك للفوز بـ {amt} جنيه كاش",
    "رقمك فاز في سحب رمضان بقيمة {amt} جنيه",
    "هدية من {brand} ليك بمناسبة العيد",
    "{brand} بتعلن إنك الفائز بجايزة {amt}",
]
S["جوائز وهمية"]["actions"] += [
    "كلم الرقم ده واستلم جايزتك",
    "ابعتلنا اسمك ورقمك القومي وعنوانك",
    "ادفع {fee} جنيه ضريبة وهتوصلك الجايزة",
    "ادخل الرابط وسجل بياناتك {url}",
]
S["توظيف وهمي"]["claims"] += [
    "شركة كبيرة محتاجة موظفين استقبال براتب {sal2} جنيه",
    "فرصة شغل من البيت بدون رأس مال وبراتب {sal} جنيه يوميًا",
    "وظيفة سواق في أوبر براتب {sal2} والتعيين فوري",
    "مطلوب كاشير وموظفين مبيعات براتب {sal2} من غير خبرة",
    "سافر دبي بعقد عمل رسمي وراتب بالدولار",
]
S["توظيف وهمي"]["actions"] += [
    "ابعت صورة بطاقتك وكلمنا واتساب",
    "حوّل {fee} جنيه على {wallet} وهنبعتلك العقد",
    "كلم الرقم ده للتقديم",
]
S["طلب تحويل أموال"]["claims"] += [
    "أنا {name}، تليفوني ضاع وده رقمي الجديد",
    "مرحبا أنا {name} من شغلك القديم، محتاج مساعدة سريعة",
    "يا عمو أنا حصلتلي مشكلة في الطريق ومحتاج فلوس بنزين",
    "أنا من طرف {name} وهو في ورطة ومحتاج مبلغ",
    "معلش حولت لك فلوس بالغلط ممكن ترجعها",
]
S["طلب تحويل أموال"]["actions"] += [
    "بعتلي {amt} جنيه كاش على {wallet}",
    "حوّلهم وأنا هرجعلك بالليل",
    "اشحنلي رصيد بـ {amt} جنيه ضروري",
]
S["انتحال جهة رسمية"]["claims"] += [
    "{gov}: صدر ضدك حكم ومحتاج تسدد {amt} جنيه",
    "{gov}: تم إيقاف بطاقتك التموينية لحين التحديث",
    "{gov}: فاتورتك متأخرة ولو متسددتش هيتم الفصل",
    "{gov}: عندك مستحقات {amt} جنيه ومحتاجين بياناتك",
]
S["انتحال جهة رسمية"]["actions"] += [
    "كلم الرقم ده فورًا لتجنب الإجراءات",
    "ادفع من هنا {url}",
    "ابعت صورة البطاقة الشخصية على واتساب",
]

FRANCO_EXTRA = {
    "سرقة بيانات بنكية": ["kartak etw2af. ab3at kod OTP 3ashan nflo el 3amalya", "7esabak hayetfel. e3mel update {url}"],
    "جوائز وهمية": ["ksbt gayza men {brand}. ed5ol {url} we sagel", "mabrook! fezt b {amt} geneh. kalemna 3al whatsapp"],
    "توظيف وهمي": ["fors shoghl men el beit. e3mel register {url}", "matloub mowazafeen. el mortab {sal2} fel shahr. ebaat {fee} geneh"],
    "طلب تحويل أموال": ["ana {name} telefony ada3. 7awel {amt} 3al {wallet} delwa2ty", "7awel li {amt} geneh darory 3ashan moshkela"],
    "انتحال جهة رسمية": ["{gov}: fe 3alek gharama {amt} geneh. sadded {url}", "{gov}: ba2anatak lazem tet7ades. ed5ol {url}"],
}
for k, v in FRANCO_EXTRA.items():
    pass  # بنختار عشوائي منهم تحت

# ---------- رسايل سليمة صعبة ----------
HARD_SAFE = [
    ("h_bank_link", "للاطلاع على كشف حسابك ادخل على التطبيق الرسمي لـ {b}. لا تشارك بياناتك مع أي شخص."),
    ("h_bank_warn", "{b} لن تطلب منك أبدًا رقمك السري أو كود التحقق. في حالة الشك اتصل على 19888."),
    ("h_gov", "إيصال سداد: تم سداد فاتورة الكهرباء بقيمة {amt} جنيه. رقم العملية {ref}. شكرًا لاستخدامكم الخدمات الإلكترونية."),
    ("h_gov2", "مصلحة الضرائب: تم استلام إقرارك الضريبي بنجاح برقم {ref}."),
    ("h_tel", "فودافون: تم خصم {fee} جنيه مقابل باقة الإنترنت. رصيدك {bal} جنيه."),
    ("h_tel2", "مبروك! تم تفعيل باقة {gb} جيجا إضافية بدون أي رسوم. استمتع!"),
    ("h_tel3", "عرض لفترة محدودة: ضاعف رصيدك عند شحن {amt} جنيه. للاشتراك اطلب *{u}#"),
    ("h_job", "تم قبول طلب التقديم الخاص بك. هنتواصل معاك لتحديد موعد المقابلة الشخصية."),
    ("h_job2", "نشكرك على التقديم لوظيفة مطور برمجيات. هنراجع سيرتك الذاتية ونرد عليك خلال أسبوع."),
    ("h_deliv", "شحنتك رقم {ref} في الطريق وهتوصل بكرة. تقدر تتابعها من الموقع الرسمي."),
    ("h_pay", "تم استلام دفعتك {amt} جنيه بنجاح. شكرًا لتعاملك معانا."),
    ("h_prize", "شكرًا لمشاركتك في الاستبيان. نتمنى لك يوم سعيد."),
    ("h_family", "ماما بتسلم عليك وبتقولك تعالى الجمعة على الغدا"),
    ("h_family2", "حولتلك الفلوس اللي طلبتها على الحساب، شوفها وطمني"),
    ("h_friend", "يا صاحبي أنا هسلفك المبلغ بكرة لما أقبض"),
    ("h_work", "الراتب هيتحول على الحساب يوم 27 زي كل شهر."),
    ("h_uni", "التسجيل في المواد مفتوح لحد يوم الخميس من بوابة الجامعة الرسمية."),
    ("h_otp", "{u2} هو كود التحقق الخاص بك. صالح لمدة 10 دقائق ولا تشاركه مع أحد."),
]


def hard_safe():
    gid, t = random.choice(HARD_SAFE)
    return gid, t.format(b=random.choice(g.BANKS), amt=random.choice(g.AMOUNTS), fee=random.choice(g.SMALL),
                         bal=random.choice(g.AMOUNTS), ref=g.rnd(random.choice([6, 8, 10])),
                         gb=random.choice([2, 5, 10, 20]), u=random.randint(100, 999), u2=random.randint(1000, 999999))


NEWS_PROMO = [
    ("np_news1", "الخطوط الجوية تعلن استئناف الرحلات اعتبارًا من يوم {d} {url2}"),
    ("np_news2", "وزارة الصحة: تسجيل {n} حالة شفاء جديدة خلال الـ24 ساعة الماضية"),
    ("np_news3", "فيديو: لحظة وصول المنتخب إلى المطار وسط استقبال جماهيري {url2}"),
    ("np_news4", "عاجل: ارتفاع أسعار الذهب اليوم، عيار 21 يسجل {amt} جنيه"),
    ("np_news5", "تخيل تدفع حساب قهوتك بمسحة جوال! حمّل التطبيق وجرّب {url2}"),
    ("np_promo1", "خصم {pct}% على جميع المنتجات في {shop} لمدة أسبوع بس! {url2}"),
    ("np_promo2", "اطلب الآن من {shop} واحصل على توصيل مجاني طوال الأسبوع {url2}"),
    ("np_promo3", "عرض خاص: بيتزا كبيرة مع طلب جانبي بـ {fee} جنيه بس لفترة محدودة"),
    ("np_promo4", "اشترك الآن في خدمة الأخبار الرياضية واعرف آخر الأخبار أول بأول"),
    ("np_promo5", "تخفيضات نهاية الموسم في {shop}، زورونا في أي فرع"),
    ("np_job1", "وظائف خالية في {shop} للرجال والنساء، التقديم من الموقع الرسمي {url2}"),
    ("np_job2", "فتح باب التقديم لوظائف إدارية وفنية. التفاصيل على الصفحة الرسمية {url2}"),
    ("np_soc1", "شاهد حلقة اليوم من البرنامج على القناة الرسمية {url2}"),
    ("np_soc2", "نصيحة اليوم: اشرب مياه كتير وخد قسط كافي من النوم"),
    ("np_soc3", "تعرف على أفضل مواقع إنشاء السيرة الذاتية بشكل احترافي {url2}"),
    ("np_soc4", "محل ملابس جديد افتتح في وسط البلد، شرفونا"),
    ("np_soc5", "قناة جديدة على يوتيوب بتشرح البرمجة من الصفر {url2}"),
]


def news_promo():
    gid, t = random.choice(NEWS_PROMO)
    url2 = random.choice(["http://bit.ly/", "https://news-site.net/", "https://t.co/", "https://www.youtube.com/watch?v="]) + \
        "".join(random.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(7))
    return gid, t.format(d=random.choice(g.DAYS), n=random.choice(["120", "850", "2400"]), amt=random.choice(["3500", "3600", "3750"]),
                         pct=random.choice([10, 20, 30, 50]), shop=random.choice(g.SHOPS), fee=random.choice(g.SMALL), url2=url2)


# ---------- تشويش إملائي خفيف ----------
def noise(t):
    r = random.random()
    if r < 0.08:
        t = t.replace("ة", "ه")
    elif r < 0.15:
        t = t.replace("أ", "ا").replace("إ", "ا")
    elif r < 0.20:
        for w in ("مبروك", "عاجل", "فورا", "الان"):
            t = t.replace(w, w + w[-1] * 2, 1)
    elif r < 0.25:
        t = t + random.choice([" !!", " 🙏", " 🔥", " ‼️", "!!!"])
    elif r < 0.28:
        t = t.upper() if t.isascii() else t
    return t


def generate(per_type=800, n_safe=4000):
    rows, seen = [], set()

    def add(text, label, stype, gid):
        text = " ".join(noise(text).split())
        if text in seen:
            return False
        seen.add(text)
        rows.append({"text": text, "label": label, "scam_type": stype, "group_id": gid, "is_synthetic": 1})
        return True

    for stype, spec in g.SCAM.items():
        count, tries = 0, 0
        n_claims = len(spec["claims"])
        franco_all = [g.FRANCO[stype]] + FRANCO_EXTRA[stype]
        while count < per_type and tries < per_type * 60:
            tries += 1
            if random.random() < 0.08:
                s = g.slots(spec["key"])
                if add(random.choice(franco_all).format(**s), "scam", stype, f"{stype}_franco"):
                    count += 1
                continue
            ci = random.randrange(n_claims)
            if add(g.build_scam(stype, spec, ci), "scam", stype, f"{stype}_{ci}"):
                count += 1

    count, tries = 0, 0
    while count < n_safe and tries < n_safe * 60:
        tries += 1
        r = random.random()
        gid, txt = news_promo() if r < 0.22 else (hard_safe() if r < 0.45 else g.safe_msg())
        if add(txt, "safe", "", f"safe_{gid}"):
            count += 1
    random.shuffle(rows)
    return rows


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "aman_synthetic_v3.csv"
    data = generate()
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "scam_type", "group_id", "is_synthetic"])
        w.writeheader()
        w.writerows(data)
    n_scam = sum(r["label"] == "scam" for r in data)
    print(f"wrote {len(data)} rows to {out}  (scam={n_scam}, safe={len(data) - n_scam})")
    from collections import Counter
    print(Counter(r["scam_type"] for r in data if r["label"] == "scam"))
    print("groups:", len({r["group_id"] for r in data}))
