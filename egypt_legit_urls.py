"""روابط مصرية سليمة (دومينات معروفة + مسارات حقيقية الشكل) بتتضاف لتدريب موديل الروابط.

السبب: داتا PhiUSIIL معظم الروابط السليمة فيها أجنبية، فالموديل كان بيغلّط روابط
مواقع مصرية سليمة. الدومينات هنا مختلفة عن دومينات DEMO في train_url.py
(DEMO بنسيبه اختبار حقيقي مستقل).
"""
import random

DOMAINS = [
    "www.ahram.org.eg", "www.youm7.com", "www.masrawy.com", "www.elwatannews.com", "www.shorouknews.com",
    "www.almasryalyoum.com", "www.egyptair.com", "www.telecomegypt.com.eg", "www.te.eg", "www.jumia.com.eg",
    "www.fawry.com", "bosta.co", "www.cu.edu.eg", "www.asu.edu.eg", "www.alexu.edu.eg", "www.tax.gov.eg",
    "www.moi.gov.eg", "www.egypt.gov.eg", "www.sis.gov.eg", "www.hsbc.com.eg", "www.alexbank.com",
    "www.qnbalahli.com", "www.bdc.com.eg", "www.faisalbank.com.eg", "instapay.eg", "www.orange.eg",
    "www.noon.com", "www.talabat.com", "www.elmenus.com", "www.olx.com.eg", "www.dubizzle.com.eg",
    "www.mans.edu.eg", "www.aucegypt.edu", "www.cbe.org.eg", "www.fra.gov.eg", "www.nilesat.com.eg",
    "www.egyptpost.org", "www.mohp.gov.eg", "www.mof.gov.eg", "www.moe.gov.eg", "www.elcinema.com",
    "www.yallakora.com", "www.filgoal.com", "eg.tripadvisor.com", "www.souq.com",
]
PATHS = ["", "/", "/ar", "/en", "/ar/news", "/news/2024/05/12/article-381920", "/services", "/ar/services/payment",
         "/contact-us", "/about", "/careers", "/products/category/mobiles", "/ar/personal/cards", "/offers",
         "/login", "/account/orders", "/help/faq", "/ar/branches", "/search?q=%D8%A7%D9%84%D9%83%D9%87%D8%B1%D8%A8%D8%A7%D8%A1",
         "/Story/2024/3/21/4812345", "/ar/news/details/123456", "/tracking?id=EG4829105", "/e-services/home"]


def egypt_legit_urls(seed=5, n=1500):
    r = random.Random(seed)
    out = []
    for _ in range(n):
        d = r.choice(DOMAINS)
        scheme = r.choice(["https://", "https://", "https://", "http://", ""])
        out.append((scheme + d + r.choice(PATHS), d))
    return out
