"""تجربة الـ API (محلي أو أونلاين) وقياس زمن الرد.   مفيش مكتبات خارجية.

  py -3.12 test_api.py                                  (بيجرّب http://localhost:8000)
  py -3.12 test_api.py https://<your-space>.hf.space [API_KEY]
"""
import json
import statistics
import sys
import time
import urllib.error
import urllib.request

base = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000").rstrip("/")
key = sys.argv[2] if len(sys.argv) > 2 else None
CASES = [
    ("Sms", "تم حظر بطاقة الصراف الآلي الخاصة بك. اتصل بهذا الرقم 01012345678 فورًا لتحديث بياناتك"),
    ("Sms", "Congratulations! You won £1000. Pay a processing fee of 50 to claim at http://claim-reward12.top/claim"),
    ("Sms", "كود التحقق الخاص بك 482913. لا تشاركه مع أي شخص."),
    ("Url", "http://cib-egypt-verify.top/login"),
    ("Email", "Dear customer, your payment failed. Verify now at https://billing-safe.live/sign"),
    ("Text", "هتيجي النهاردة ولا لأ؟"),
]


def call(ct, content):
    req = urllib.request.Request(base + "/analyze", data=json.dumps({"content": content, "contentType": ct}).encode("utf-8"),
                                 headers={"Content-Type": "application/json", **({"X-API-Key": key} if key else {})})
    t = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = json.loads(r.read().decode("utf-8")); code = r.status
    except urllib.error.HTTPError as e:
        body, code = e.read().decode("utf-8", "ignore"), e.code
    return code, body, (time.perf_counter() - t) * 1000


print("GET /health ->", urllib.request.urlopen(base + "/health", timeout=60).read().decode())
times = []
for ct, c in CASES:
    code, body, ms = call(ct, c)
    times.append(ms)
    print(f"\n[{ct}] {c[:60]}\n  HTTP {code}  {ms:.0f} ms\n  {json.dumps(body, ensure_ascii=False)[:300]}")
more = [call("Sms", CASES[0][1])[2] for _ in range(20)]
more.sort()
print(f"\nزمن الرد (20 طلب): median={statistics.median(more):.0f} ms  p95={more[int(len(more) * .95) - 1]:.0f} ms  max={more[-1]:.0f} ms")
