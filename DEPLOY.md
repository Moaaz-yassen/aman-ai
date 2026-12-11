# رفع خدمة أمان أونلاين (مجاني)

## قبل الرفع (مرة واحدة، على جهازك)
1. **ملف داتا الروابط** (عشان موديل الروابط يتدرّب وقت الـ build):
   ```
   py -3.12 make_url_train_file.py --csv "data set url\PhiUSIIL_Phishing_URL_Dataset.csv"
   ```
   هيطلع `url_train.csv.gz` (حوالي 5MB) في نفس الفولدر. من غيره الخدمة هتشتغل بقواعد الروابط بس (من غير موديل الروابط).
2. **جرّب محليًا:**
   ```
   py -3.12 -m pip install -r requirements.txt
   py -3.12 -m uvicorn main:app --port 8000
   ```
   وفي cmd تاني: `py -3.12 test_api.py`  (وافتح `http://localhost:8000/docs`).

## الطريقة 1: Hugging Face Spaces (الأسهل ومجاني، 16GB RAM)
1. اعمل حساب على huggingface.co ← New Space ← الاسم `aman-ai` ← **SDK: Docker** ← Blank ← Public أو Private.
2. ارفع كل ملفات الفولدر (Files ← Add file ← Upload files) بما فيهم `Dockerfile` و`README.md` و`url_train.csv.gz` وملفات `.joblib`.
   (الـ README.md فيه الإعدادات `sdk: docker` و`app_port: 7860`، متمسحوش.)
3. استنى الـ Build (5-10 دقايق). لما يقول Running، الرابط بيكون:
   `https://<username>-aman-ai.hf.space`  والـ Endpoint:  `https://<username>-aman-ai.hf.space/analyze`
4. (اختياري) API Key: Settings ← Variables and secrets ← New secret ← الاسم `AMAN_API_KEY` والقيمة أي نص طويل. وابعته للباك إند.
5. جرّب: `py -3.12 test_api.py https://<username>-aman-ai.hf.space [API_KEY]`

## الطريقة 2: Render (Docker)
1. ارفع الفولدر على GitHub (ملفات `.joblib` حجمهم ~26MB فمقبولة).
2. Render ← New ← Web Service ← اختار الريبو ← Runtime: Docker ← Free. (أو New ← Blueprint واستخدم `render.yaml`).
3. الرابط هيكون `https://aman-ai.onrender.com/analyze`.
4. تنبيه: النسخة المجانية 512MB RAM (الخدمة بتستهلك ~300MB) وبتنام بعد 15 دقيقة خمول، فأول طلب بعدها بطيء (30-60 ثانية).

## بعد الرفع: اللي تبعته للباك إند
Endpoint URL + API Key (لو فعّلته) + `API_README.md`.
