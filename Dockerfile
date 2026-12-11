FROM python:3.12-slim

# Tesseract للـ OCR (اختياري - بيستخدمه /analyze/image بس)
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-ara tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

# موديل الروابط بيتدرّب وقت الـ build (عشان نسخة المكتبات تطابق). لو ملف الداتا مش موجود بنكمّل بالقواعد بس.
RUN if [ -f url_train.csv.gz ]; then python train_url_final.py --csv url_train.csv.gz --sample 120000; \
    else echo ">> url_train.csv.gz not found: URL model skipped (rule-based URL checks only)"; fi

ENV PORT=7860
EXPOSE 7860
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-7860}"]
