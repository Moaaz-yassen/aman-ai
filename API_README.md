# Aman AI Service - عقد الـ API (للـ Backend / ASP.NET Core)

## Endpoints
| Method | Path | الوصف |
|---|---|---|
| POST | `/analyze` | تحليل رسالة / رابط / إيميل (عربي أو إنجليزي) |
| POST | `/analyze/image` | (اختياري) صورة سكرين شوت multipart، حقل `file` ← OCR ← نفس الرد |
| GET | `/health` | فحص الحالة (من غير API Key) |
| GET | `/docs` | Swagger |

لو متغير البيئة `AMAN_API_KEY` متحدد على السيرفر، كل طلب `/analyze` لازم يبعت Header: `X-API-Key: <المفتاح>` (غير كده 401).

## الطلب
```json
{
  "content": "تم حظر بطاقة الصراف الآلي الخاصة بك. اتصل بهذا الرقم 01012345678 فورًا",
  "contentType": "Sms"
}
```
- `contentType`: `"Text"` | `"Sms"` | `"Url"` | `"Email"` (مش حساس لحالة الحروف؛ أي قيمة تانية ← 422).
- `Email`: بنشيل أي HTML tags. `Url`: بنحلل شكل الرابط من نصه ومبنفتحوش.
- بنحلل أول 5000 حرف. أكتر من 20000 حرف ← 413.

## الرد
```json
{
  "riskLevel": "High",
  "riskScore": 96,
  "scamType": "Bank Fraud",
  "summary": "تحذير: الرسالة عالية الخطورة (درجة الخطورة 96%)، والنوع المحتمل: احتيال بنكي. الأسباب: ..."
}
```
- `riskLevel`: `"Low"` | `"Suspicious"` | `"High"` فقط (< 30 ← Low، 30 إلى 70 ← Suspicious، > 70 ← High).
- `riskScore`: integer من 0 إلى 100 (احتمال النصب × 100).
- `scamType`: نص ≤ 100 حرف، و `null` لو `Low`. القيم: `Bank Fraud`, `Lottery`, `Job Scam`, `Money Request Scam`, `Impersonation`, `Phishing`, `Investment Scam`, `Malicious URL`.
- `summary`: ملخص عربي ≤ 2000 حرف فيه السبب والنصيحة.

## الأخطاء
| الكود | المعنى |
|---|---|
| 401 | `X-API-Key` غلط أو ناقص (لو المفتاح متفعّل) |
| 413 | المحتوى أطول من 20000 حرف (أو صورة > 8MB) |
| 422 | `contentType` غير مدعوم، أو `content` فاضي/قصير جدًا (أقل من 3 حروف) |
| 503 | الـ OCR مش متاح على السيرفر |
شكل الخطأ: `{"detail": "..."}`

## C# (ASP.NET Core) - مثال
```csharp
var http = new HttpClient { BaseAddress = new Uri("https://YOUR-APP-URL"), Timeout = TimeSpan.FromSeconds(30) };
http.DefaultRequestHeaders.Add("X-API-Key", apiKey);          // لو متفعّل
var res = await http.PostAsJsonAsync("/analyze", new { content = text, contentType = "Sms" });
res.EnsureSuccessStatusCode();
var r = await res.Content.ReadFromJsonAsync<AnalyzeResult>();
public record AnalyzeResult(string RiskLevel, int RiskScore, string? ScamType, string Summary);  // case-insensitive deserialize
```

## ملاحظات
- الخدمة بتحلل ومبتحظرش حاجة؛ القرار للمستخدم. النتيجة تقديرية.
- Timeout مقترح في الباك إند: 30 ثانية (الحساب نفسه ~10ms، وبعد خمول السيرفر المجاني أول طلب ممكن ياخد 30-60 ثانية لحد ما يصحى).
