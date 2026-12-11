"""أمان - خدمة الذكاء الاصطناعي (FastAPI).  POST /analyze  حسب مواصفات الـ Backend (ASP.NET Core).

الطلب:   {"content": "النص/الرسالة/الرابط (عربي أو إنجليزي)", "contentType": "Sms"}
          contentType = "Text" | "Sms" | "Url" | "Email"
الرد:    {"riskLevel": "High", "riskScore": 92, "scamType": "Phishing", "summary": "..."}
          riskLevel   = "Low" | "Suspicious" | "High"          (مفيش Medium)
          riskScore   = integer 0..100
          scamType    = نص ≤ 100 حرف، و null لو riskLevel = Low
          summary     = ملخص عربي ≤ 2000 حرف

تشغيل محلي:   uvicorn main:app --host 0.0.0.0 --port 8000      (Swagger على /docs)
متغيرات بيئة اختيارية:
  AMAN_API_KEY    لو اتحدد، لازم كل طلب /analyze يبعت Header:  X-API-Key: <القيمة>
  AMAN_MODEL_DIR  مكان ملفات الموديلات (الافتراضي نفس فولدر الكود)
  AMAN_CORS       الدومينات المسموحة (الافتراضي *)
"""
import hmac
import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

from analyzer import CONTENT_TYPES, MAX_CHARS, Analyzer, to_contract

MAX_REQUEST_CHARS = 20000   # أطول من كده 413؛ والموديل بيحلل أول 5000 حرف
MAX_IMAGE_BYTES = 8 * 1024 * 1024
_analyzer: Optional[Analyzer] = None


def get_analyzer() -> Analyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = Analyzer(os.getenv("AMAN_MODEL_DIR"))
    return _analyzer


@asynccontextmanager
async def lifespan(_: FastAPI):
    get_analyzer().analyze_contract("Text", "warm up message")  # تحميل الموديلات وتسخين أول طلب
    yield


app = FastAPI(title="Aman AI Service", version="2.0.0", lifespan=lifespan,
              description="كشف النصب والاحتيال في الرسائل/الروابط/الإيميلات (عربي + إنجليزي).")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("AMAN_CORS", "*").split(","),
                   allow_methods=["*"], allow_headers=["*"])


def check_key(x_api_key: Optional[str] = Header(default=None)):
    key = os.getenv("AMAN_API_KEY")
    if key and not (x_api_key and hmac.compare_digest(x_api_key, key)):
        raise HTTPException(status_code=401, detail="Invalid or missing X-API-Key")


class AnalyzeRequest(BaseModel):
    content: str = Field(..., min_length=1, description="النص أو الرسالة أو الرابط المراد فحصه (عربي أو إنجليزي)")
    contentType: str = Field(..., description='"Text" | "Sms" | "Url" | "Email"')

    @field_validator("contentType")
    @classmethod
    def _ct(cls, v: str) -> str:
        if v.strip().lower() not in CONTENT_TYPES:
            raise ValueError('contentType must be one of: "Text", "Sms", "Url", "Email"')
        return {"text": "Text", "sms": "Sms", "email": "Email", "url": "Url"}[v.strip().lower()]


class AnalyzeResponse(BaseModel):
    riskLevel: str = Field(..., pattern="^(Low|Suspicious|High)$")
    riskScore: int = Field(..., ge=0, le=100)
    scamType: Optional[str] = Field(None, max_length=100)
    summary: str = Field(..., max_length=2000)


def _run(fn, *args):
    try:
        return fn(*args)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except RuntimeError as e:  # الـ OCR مش متاح
        raise HTTPException(status_code=503, detail=str(e))


@app.get("/health")
def health():
    a = get_analyzer()
    return {"status": "ok", "urlModelLoaded": a.url_model_loaded, "version": app.version}


@app.post("/analyze", response_model=AnalyzeResponse, dependencies=[Depends(check_key)])
def analyze(req: AnalyzeRequest):
    if len(req.content) > MAX_REQUEST_CHARS:
        raise HTTPException(status_code=413, detail=f"content is longer than {MAX_REQUEST_CHARS} characters")
    return _run(get_analyzer().analyze_contract, req.contentType, req.content)


@app.post("/analyze/image", response_model=AnalyzeResponse, dependencies=[Depends(check_key)])
async def analyze_image(file: UploadFile = File(...)):
    """اختياري (للمرحلة الجاية): صورة سكرين شوت ← OCR ← نفس التحليل. نفس شكل الرد."""
    raw = await file.read()
    if len(raw) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="image larger than 8MB")
    res = _run(get_analyzer().analyze, "image", raw)
    return to_contract(res)
