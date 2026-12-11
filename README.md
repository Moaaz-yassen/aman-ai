---
title: Aman AI Service
emoji: 🛡️
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# Aman – AI Service (Arabic + English scam detection)

FastAPI service for the Aman graduation project. Detects scam / phishing / smishing in Arabic (Egyptian + MSA),
English and mixed messages, emails and URLs. See `API_README.md` for the exact request/response contract
and `DEPLOY.md` for deployment steps.

`POST /analyze`  `{"content": "...", "contentType": "Sms"}`  →  `{"riskLevel","riskScore","scamType","summary"}`
