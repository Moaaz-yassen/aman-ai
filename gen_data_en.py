"""مولّد رسايل نصب/سليمة إنجليزي + نسخته المترجمة للعربي المصري (قوالب مزدوجة en/ar).

كل ادعاء/إجراء/استعجال مكتوب بنسختين (إنجليزي، مصري)، والاختيار العشوائي واحد للنسختين،
فبنطلّع نفس الرسالة بلغتين. ده معناه "نسخة مترجمة للعربي" على مستوى القوالب (مش ترجمة آلية).

أنواع النصب (أسماء الـ API): Bank Fraud, Lottery, Job Scam, Money Request Scam,
Impersonation, Phishing, Investment Scam.
تشغيل:  py -3.12 gen_data_en.py  ->  aman_en_synth.csv
الداتا مولّدة (is_synthetic=1).
"""
import csv
import random
import sys

random.seed(77)

# كل عنصر: (English, عربي مصري)
SCAM = {
    "Bank Fraud": {
        "opener": [("Bank alert:", "تنبيه من البنك:"), ("Dear customer,", "عزيزي العميل،"), ("URGENT:", "عاجل:"), ("", "")],
        "claim": [
            ("Your bank account has been suspended due to suspicious activity", "تم إيقاف حسابك البنكي بسبب نشاط مشبوه"),
            ("Your debit card has been blocked", "تم حظر بطاقتك"),
            ("Unusual login detected on your online banking", "تم رصد دخول غير معتاد على حسابك البنكي"),
            ("A payment of {amt} was attempted from your card", "في محاولة سحب {amt} جنيه من بطاقتك"),
            ("Your card will expire today and must be verified", "بطاقتك هتنتهي النهاردة ومحتاجة تحقق"),
            ("We could not verify your identity for your recent transaction", "معرفناش نتحقق من هويتك في آخر عملية"),
            ("Your mobile banking access has been limited", "تم تقييد دخولك على تطبيق البنك"),
        ],
        "action": [
            ("Reply with the OTP sent to your phone", "ابعت كود التحقق اللي وصلك"),
            ("Verify your details at {url}", "أكد بياناتك من الرابط {url}"),
            ("Call {phone} immediately", "اتصل بالرقم {phone} فورًا"),
            ("Confirm your PIN and card number to restore access", "اكتب الرقم السري ورقم البطاقة لإعادة التفعيل"),
            ("Log in at {url} to unlock your account", "ادخل على {url} لفك الحظر"),
        ],
        "urgency": [("within 24 hours", "خلال 24 ساعة"), ("immediately", "فورًا"), ("or your account will be closed", "وإلا هيتم إغلاق حسابك"), ("Final warning.", "تحذير أخير.")],
    },
    "Lottery": {
        "opener": [("Congratulations!", "مبروك!"), ("You are a winner!", "أنت من الفائزين!"), ("", "")],
        "claim": [
            ("You have won {amt} in our monthly draw", "كسبت {amt} جنيه في السحب الشهري"),
            ("You are the lucky winner of a brand new iPhone", "أنت الفائز المحظوظ بآيفون جديد"),
            ("Your number was selected for a free gift voucher", "رقمك اتختار لقسيمة هدية مجانية"),
            ("You won the international online lottery", "فزت في اليانصيب الدولي"),
            ("Your phone number won {amt} in the Ramadan promotion", "رقمك فاز بـ {amt} جنيه في عرض رمضان"),
        ],
        "action": [
            ("Claim your prize at {url}", "استلم جايزتك من {url}"),
            ("Pay a small processing fee of {fee} to receive it", "ادفع رسوم بسيطة {fee} جنيه لاستلامها"),
            ("Send your full name and ID to claim", "ابعت اسمك الكامل وصورة بطاقتك للاستلام"),
            ("Call {phone} to claim", "كلم {phone} للاستلام"),
        ],
        "urgency": [("Offer expires tonight.", "العرض بينتهي الليلة."), ("within 48 hours", "خلال 48 ساعة"), ("Act now!", "اتصرف دلوقتي!"), ("", "")],
    },
    "Job Scam": {
        "opener": [("We are hiring!", "مطلوب موظفين!"), ("Great opportunity:", "فرصة ممتازة:"), ("", "")],
        "claim": [
            ("Work from home and earn {sal} per day", "اشتغل من البيت واكسب {sal} جنيه يوميًا"),
            ("Your CV was shortlisted for a high-paying position, no experience needed", "سيرتك الذاتية اتقبلت لوظيفة براتب عالي من غير خبرة"),
            ("Urgent vacancy abroad with free visa and accommodation", "وظيفة عاجلة بره مع فيزا وسكن مجانًا"),
            ("Simple online tasks, get paid instantly", "مهام بسيطة أونلاين والدفع فوري"),
            ("Data entry jobs available, salary {sal} daily", "وظائف إدخال بيانات براتب {sal} جنيه يوميًا"),
        ],
        "action": [
            ("Send a registration fee of {fee} to confirm your seat", "حوّل رسوم تسجيل {fee} جنيه لتأكيد مكانك"),
            ("Message us on WhatsApp {phone}", "كلمنا واتساب {phone}"),
            ("Send a copy of your passport and ID", "ابعت صورة جواز السفر والبطاقة"),
            ("Apply now at {url}", "قدّم دلوقتي على {url}"),
        ],
        "urgency": [("Limited seats.", "الأماكن محدودة."), ("Apply today.", "قدّم النهاردة."), ("", "")],
    },
    "Money Request Scam": {
        "opener": [("Hi,", "أهلاً،"), ("Hello dear,", "أهلاً يا عزيزي،"), ("", "")],
        "claim": [
            ("this is {name}. I lost my phone, this is my new number", "أنا {name}، تليفوني ضاع وده رقمي الجديد"),
            ("Mum, I'm in trouble and need money urgently", "ماما أنا في مشكلة ومحتاج فلوس ضروري"),
            ("I accidentally sent you money, please return it", "حولتلك فلوس بالغلط ارجعها لو سمحت"),
            ("I am stuck at the airport and my card is not working", "أنا عالق في المطار وكارتي مش شغال"),
            ("My friend is in the hospital and needs money for surgery", "صاحبي في المستشفى ومحتاج فلوس لعملية"),
        ],
        "action": [
            ("Please transfer {amt} to this account today", "حوّل {amt} جنيه على الحساب ده النهاردة"),
            ("Send {amt} via mobile wallet {phone}", "ابعت {amt} جنيه على المحفظة {phone}"),
            ("Buy a recharge card and send me the code", "اشتري كارت شحن وابعتلي الكود"),
            ("I will pay you back tonight, I promise", "هرجعهم لك الليلة، أوعدك"),
        ],
        "urgency": [("It is urgent.", "الموضوع ضروري."), ("Please don't call me, just send it.", "متتصلش بيا، ابعت وبس."), ("", "")],
    },
    "Impersonation": {
        "opener": [("Notice:", "إخطار:"), ("Official message:", "رسالة رسمية:"), ("", "")],
        "claim": [
            ("Tax Authority: you have an unpaid fine of {amt}", "مصلحة الضرائب: عليك غرامة {amt} جنيه"),
            ("Customs: your parcel is held and duty payment is required", "الجمارك: طردك محتجز ومطلوب سداد رسوم"),
            ("Police notice: a case was filed against you", "إخطار من الشرطة: تم تحرير محضر ضدك"),
            ("Microsoft support: your computer is infected with a virus", "دعم مايكروسوفت: جهازك فيه فيروس"),
            ("Electricity company: your power will be cut today", "شركة الكهرباء: هيتم فصل التيار النهاردة"),
        ],
        "action": [
            ("Pay now at {url}", "سدد الآن من {url}"),
            ("Call {phone} to avoid legal action", "اتصل بـ {phone} لتجنب الإجراءات القانونية"),
            ("Allow our technician remote access to your device", "اسمح للفني بالتحكم في جهازك عن بعد"),
            ("Send a photo of your national ID to {phone}", "ابعت صورة البطاقة على {phone}"),
        ],
        "urgency": [("within 24 hours", "خلال 24 ساعة"), ("Avoid penalties.", "لتجنب الغرامات."), ("", "")],
    },
    "Phishing": {
        "opener": [("Notification:", "إشعار:"), ("", ""), ("Security alert:", "تنبيه أمني:")],
        "claim": [
            ("Your package could not be delivered because the address is incomplete", "شحنتك متعذر توصيلها بسبب عنوان ناقص"),
            ("Your account password expires today", "كلمة سر حسابك هتنتهي النهاردة"),
            ("Your subscription payment failed", "فشل الدفع في اشتراكك"),
            ("Someone tried to sign in to your account", "في حد حاول يدخل على حسابك"),
            ("Your email storage is full and messages will be deleted", "مساحة بريدك امتلت وهيتم حذف الرسايل"),
            ("A document has been shared with you", "تم مشاركة مستند معاك"),
        ],
        "action": [
            ("Click {url} to update your details", "اضغط {url} لتحديث بياناتك"),
            ("Log in at {url} to confirm", "ادخل على {url} للتأكيد"),
            ("Reschedule delivery and pay the {fee} fee at {url}", "حدد ميعاد جديد وادفع رسوم {fee} جنيه على {url}"),
            ("Verify now: {url}", "تحقق الآن: {url}"),
        ],
        "urgency": [("within 12 hours", "خلال 12 ساعة"), ("Act now.", "اتصرف دلوقتي."), ("or access will be suspended", "وإلا هيتم إيقاف الدخول"), ("", "")],
    },
    "Investment Scam": {
        "opener": [("Exclusive:", "حصري:"), ("VIP invitation:", "دعوة VIP:"), ("", "")],
        "claim": [
            ("Double your money in 7 days with our crypto trading platform", "ضاعف فلوسك في 7 أيام مع منصة تداول العملات الرقمية"),
            ("Guaranteed daily profit of 5% with zero risk", "ربح يومي مضمون 5% من غير أي مخاطرة"),
            ("Join our VIP forex signals group", "انضم لجروب توصيات الفوركس VIP"),
            ("Our trader turned {amt} into 10x in one month", "المتداول بتاعنا حوّل {amt} جنيه لـ 10 أضعاف في شهر"),
            ("Invest in gold and earn passive income every day", "استثمر في الذهب واكسب دخل يومي ثابت"),
        ],
        "action": [
            ("Deposit {amt} to start", "ايدع {amt} جنيه للبدء"),
            ("Register at {url}", "سجل على {url}"),
            ("Message {phone} on WhatsApp", "كلم {phone} واتساب"),
            ("Limited slots, send your details", "الأماكن محدودة، ابعت بياناتك"),
        ],
        "urgency": [("Limited time.", "لفترة محدودة."), ("Only 10 spots left.", "فاضل 10 أماكن بس."), ("", "")],
    },
}

SAFE = [
    ("Your transfer of {amt} was successful. Ref {ref}.", "تم تحويل {amt} جنيه بنجاح. رقم العملية {ref}."),
    ("Your OTP is {code}. Do not share it with anyone.", "{code} هو كود التحقق الخاص بك. لا تشاركه مع أي شخص."),
    ("Your order {ref} has been delivered. Thank you for shopping with us.", "تم توصيل طلبك رقم {ref}. شكرًا لتسوقك معنا."),
    ("Meeting moved to 3 pm tomorrow, same room.", "الاجتماع اتأجل لـ 3 العصر بكرة في نفس القاعة."),
    ("Happy birthday! Dinner on Friday?", "كل سنة وانت طيب! عشا يوم الجمعة؟"),
    ("Your appointment is confirmed for Sunday at 10 am.", "تم تأكيد موعدك يوم الأحد الساعة 10 صباحًا."),
    ("Your monthly statement is available in the official app.", "كشف حسابك الشهري متاح على التطبيق الرسمي."),
    ("Reminder: rent is due on the 1st.", "تذكير: الإيجار مستحق يوم 1 في الشهر."),
    ("Thanks for applying. We'll review your CV and get back to you next week.", "شكرًا على التقديم. هنراجع سيرتك الذاتية ونرد عليك الأسبوع الجاي."),
    ("Lunch at 2? I'll book a table.", "غدا الساعة 2؟ هحجز ترابيزة."),
    ("Can you send me the notes from class?", "ممكن تبعتلي ملاحظات المحاضرة؟"),
    ("Sale: 30% off at {shop} this weekend. Visit our branches.", "تخفيضات 30% في {shop} الويك إند ده. زورونا في أي فرع."),
    ("Your bank will never ask for your PIN or OTP. Call the number on your card if in doubt.", "البنك لن يطلب منك أبدًا الرقم السري أو كود التحقق. اتصل بالرقم المطبوع على بطاقتك عند الشك."),
    ("A payment of {amt} was received. Thank you.", "تم استلام دفعتك {amt} جنيه. شكرًا لك."),
    ("Your parcel {ref} is out for delivery today. Track it in the official app.", "شحنتك {ref} خرجت للتوصيل النهاردة. تابعها من التطبيق الرسمي."),
    ("Running late, be there in 10 minutes.", "هتأخر شوية، هوصل بعد 10 دقايق."),
    ("The exam schedule has been posted on the university portal.", "جدول الامتحانات اتنشر على بوابة الجامعة."),
    ("Mum says come over for dinner on Friday.", "ماما بتقولك تعالى على العشا الجمعة."),
    ("Your internet bill of {amt} has been paid successfully.", "تم سداد فاتورة الإنترنت {amt} جنيه بنجاح."),
    ("New message from your doctor's clinic: your results are ready for pickup.", "رسالة من العيادة: نتيجة التحليل جاهزة للاستلام."),
]

AMT = ["500", "1,000", "2,500", "5,000", "10,000", "50,000", "250"]
FEE = ["50", "100", "150", "200", "300"]
SAL = ["300", "500", "800", "1,500"]
NAMES_EN = ["Ahmed", "Sara", "Omar", "Mona", "Karim"]
NAMES_AR = ["أحمد", "سارة", "عمر", "منى", "كريم"]
SHOPS = ["City Mall", "Carrefour", "Zara", "Spinneys"]
DOMS = ["secure-verify", "update-account", "claim-reward", "login-confirm", "fastpay", "bank-help", "track-parcel", "my-benefits"]
TLDS = [".top", ".xyz", ".online", ".live", ".site", ".info", ".com"]


def slots():
    dom = random.choice(DOMS) + str(random.randint(1, 99)) + random.choice(TLDS)
    url = random.choice(["http://", "https://", "bit.ly/", "http://www."]) + (dom if random.random() < .8 else "") \
        if False else random.choice(["http://", "https://"]) + dom + random.choice(["", "/verify", "/login", "/claim", "/u/" + str(random.randint(100, 999))])
    return {
        "amt": random.choice(AMT), "fee": random.choice(FEE), "sal": random.choice(SAL),
        "url": url, "phone": random.choice(["01", "010", "011", "012", "+4477", "+1555"]) + "".join(random.choice("0123456789") for _ in range(8)),
        "ref": "".join(random.choice("0123456789ABCDEF") for _ in range(8)), "code": str(random.randint(1000, 999999)),
        "shop": random.choice(SHOPS), "ni": random.randrange(len(NAMES_EN)),
    }


def fill(t, s, lang):
    name = (NAMES_EN if lang == 0 else NAMES_AR)[s["ni"]]
    return t.format(name=name, **{k: v for k, v in s.items() if k != "ni"})


def build(stype, spec):
    o = random.randrange(len(spec["opener"])); c = random.randrange(len(spec["claim"]))
    a = random.randrange(len(spec["action"])); u = random.randrange(len(spec["urgency"]))
    s = slots()
    out = []
    for lang in (0, 1):
        parts = [spec["opener"][o][lang], fill(spec["claim"][c][lang], s, lang), ". " if lang == 0 else "، ", fill(spec["action"][a][lang], s, lang), spec["urgency"][u][lang]]
        txt = " ".join(p for p in parts[:2] if p) + parts[2] + " ".join(p for p in parts[3:] if p)
        out.append(" ".join(txt.split()))
    return out, c


def generate(per_type=350, n_safe=1800):
    rows, seen = [], set()
    for stype, spec in SCAM.items():
        n, tries = 0, 0
        while n < per_type and tries < per_type * 80:
            tries += 1
            (en, ar), c = build(stype, spec)
            if en in seen:
                continue
            seen.add(en); seen.add(ar)
            rows.append(("en", en, "scam", stype, f"en:{stype}:{c}"))
            rows.append(("ar", ar, "scam", stype, f"en:{stype}:{c}"))
            n += 1
    n, tries = 0, 0
    while n < n_safe and tries < n_safe * 80:
        tries += 1
        i = random.randrange(len(SAFE)); s = slots()
        en, ar = fill(SAFE[i][0], s, 0), fill(SAFE[i][1], s, 1)
        if en in seen:
            continue
        seen.add(en); seen.add(ar)
        rows.append(("en", en, "safe", "", f"en:safe:{i}"))
        rows.append(("ar", ar, "safe", "", f"en:safe:{i}"))
        n += 1
    random.shuffle(rows)
    return rows


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "aman_en_synth.csv"
    rows = generate()
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["lang", "text", "label", "scam_type", "group_id"])
        w.writerows(rows)
    from collections import Counter
    print(len(rows), "rows;", Counter((r[0], r[2]) for r in rows))
    print(Counter(r[3] for r in rows if r[2] == "scam"))
    for r in rows[:6]:
        print(r[0], r[2], r[3], "|", r[1][:100])
