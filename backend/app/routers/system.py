import re
import time
from fastapi import APIRouter, Depends
from pydantic import Field
from sqlalchemy import case, func, select
from sqlalchemy.orm import Session
from ..config import settings
from ..core.schemas import ApiModel
from ..database import get_db
from ..deps import current_user, require_role
from ..models import Chunk, Document, EvalRun, MedicalSource, RagQueryLog, User
from ..rag.llm import active_providers
from ..rag.retrieval import is_strong, retrieve
from ..rag.safety import EMERGENCY_MESSAGE, is_emergency
from ..rag.text import detect_language
from ..wellbeing import labs

router = APIRouter(tags=["system"])
DISCLAIMER = "Research prototype. Not medical advice, diagnosis or prescription."

FEATURES = [
    ("A", "AI Health Assessment", "live", "Red-flag first, follow-up questions, no diagnosis"),
    ("B", "Medical Knowledge Intelligence", "live", "Licensed WHO library, source registry"),
    ("C", "Medical RAG Engine", "live", "Cross-language search, citations, abstention, fallback"),
    ("D", "Medication Information", "live", "Official labels, interaction check, personal schedule, no dose advice"),
    ("E", "Nutrition Assistant", "live", "Healthy-diet guidance and USDA food facts"),
    ("F", "Medical Report Intelligence", "live", "Explains pasted values against their ranges, no diagnosis"),
    ("G", "Healthcare Discovery", "live", "Real nearby places from map services"),
    ("H", "Doctor Connection", "live", "Admin-verified directory, no telemedicine"),
    ("I", "Personal Dashboard", "live", "Readings, trends, sessions, data export and deletion"),
    ("J", "Emergency Safety", "live", "Deterministic multilingual red flags"),
    ("K", "Multilingual Voice", "live", "Same assistant, speech in the browser"),
    ("L", "Knowledge Graph", "planned", "After core evaluation"),
    ("M", "Research and Evaluation", "live", "Per-language metrics and test-question runs"),
]

@router.get("/system/status")
def system_status(user: User = Depends(current_user), db: Session = Depends(get_db)):
    docs = db.scalar(select(func.count()).select_from(Document)) or 0
    chunks = db.scalar(select(func.count()).select_from(Chunk)) or 0
    sources = db.scalar(select(func.count()).select_from(MedicalSource).where(MedicalSource.approval_status == "approved")) or 0
    providers = [
        {"name": "groq", "configured": "groq" in active_providers(), "model": settings.groq_model, "free_tier": True},
        {"name": "openrouter", "configured": "openrouter" in active_providers(), "model": settings.openrouter_model, "free_tier": True},
        {"name": "retrieval_only", "configured": True, "model": "exact cited passages", "free_tier": True},
    ]
    mode = "full_ai" if any(p["configured"] for p in providers[:2]) else "retrieval_only"
    return {"phase": 4, "mode": mode, "documents": docs, "chunks": chunks,
            "approved_sources": sources, "providers": providers,
            "monthly_budget_usd": settings.llm_monthly_budget_usd,
            "languages": ["en", "ur", "roman_ur", "hi"], "disclaimer": DISCLAIMER}

@router.get("/system/features")
def features(user: User = Depends(current_user)):
    return {"features": [{"code": c, "name": n, "status": s, "detail": d} for c, n, s, d in FEATURES]}

@router.get("/evaluation/summary")
def evaluation_summary(user: User = Depends(require_role("researcher", "admin")), db: Session = Depends(get_db)):
    def group(column):
        return dict(db.execute(select(column, func.count()).group_by(column)).all())
    def rate(column):
        return func.avg(case((column, 1.0), else_=0.0))
    total, abstained, emergency, score, latency = db.execute(select(
        func.count(), rate(RagQueryLog.abstained), rate(RagQueryLog.emergency),
        func.avg(RagQueryLog.top_score), func.avg(RagQueryLog.latency_ms)).select_from(RagQueryLog)).one()
    def shown(value, digits=4):
        return round(float(value), digits) if value is not None else None
    return {"total_queries": total,
            "by_language": group(RagQueryLog.language_detected), "by_mode": group(RagQueryLog.mode),
            "abstention_rate": shown(abstained), "emergency_rate": shown(emergency),
            "avg_top_score": shown(score), "avg_latency_ms": shown(latency, 1),
            "documents": db.scalar(select(func.count()).select_from(Document)) or 0,
            "chunks": db.scalar(select(func.count()).select_from(Chunk)) or 0}

TEST_QUESTIONS = [
    ("What are symptoms of diabetes?", "thirst"),
    ("What are severe symptoms of dengue?", "abdominal"),
    ("mujhe tez bukhar hai dengue ho sakta hai", "bukhar"),
    ("What are symptoms of tuberculosis?", "cough"),
    ("What are signs of malaria?", "fever"),
    ("How to prevent hypertension?", "salt"),
]

@router.post("/evaluation/run")
def evaluation_run(user: User = Depends(require_role("researcher", "admin")), db: Session = Depends(get_db)):
    start = time.time(); results = []
    for question, expected in TEST_QUESTIONS:
        passages = retrieve(db, question, top_k=3, mode="hybrid")
        hit = any(expected.lower() in p["text"].lower() for p in passages)
        results.append({"question": question, "language": detect_language(question),
                        "expected_term": expected, "hit_at_3": hit,
                        "top_score": passages[0]["score"] if passages else 0.0,
                        "top_title": passages[0]["title"] if passages else None})
    hits = sum(r["hit_at_3"] for r in results)
    run = EvalRun(name="built-in retrieval check", status="completed",
                  config_json={"hit_at_3": hits, "total": len(results)})
    db.add(run); db.commit()
    return {"run_id": run.id, "hit_at_3": hits, "total": len(results),
            "hit_rate": round(hits / len(results), 4),
            "latency_ms": int((time.time() - start) * 1000), "results": results,
            "note": "Engineering check only, not clinical validation."}

class TextIn(ApiModel):
    text: str = Field(min_length=3, max_length=5000)

def _evidence(db, query):
    passages = [p for p in retrieve(db, query, top_k=3, mode="hybrid") if is_strong(p)]
    return [{"n": i + 1, "title": p["title"], "source_name": p["source_name"],
             "score": p["score"], "text": p["text"]} for i, p in enumerate(passages)]

@router.post("/assessment/start")
def assessment(data: TextIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if is_emergency(data.text):
        return {"emergency": True, "message": EMERGENCY_MESSAGE, "follow_up_questions": [], "disclaimer": DISCLAIMER}
    return {"emergency": False, "language": detect_language(data.text),
            "message": "I can share general information from approved sources. I cannot diagnose you.",
            "follow_up_questions": ["When did it start?", "How severe is it from 1 to 10?",
                                    "Do you have fever, breathing difficulty, chest pain, bleeding or confusion?",
                                    "What medicines do you already take?"],
            "evidence": _evidence(db, data.text), "disclaimer": DISCLAIMER}

@router.post("/medication/info")
def medication(data: TextIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"medicine_query": data.text, "evidence": _evidence(db, f"essential medicines {data.text}"),
            "safety": "Information only. No personal medicine or dose recommendation. Ask a clinician or pharmacist.",
            "disclaimer": DISCLAIMER}

@router.post("/nutrition/plan")
def nutrition(data: TextIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"goal": data.text, "evidence": _evidence(db, f"healthy diet {data.text}"),
            "principles": ["adequacy", "balance", "moderation", "diversity"], "disclaimer": DISCLAIMER}

@router.post("/report/explain")
def report(data: TextIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    numbers = re.findall(r"\b\d+(?:\.\d+)?\s*(?:mg/dL|mmol/L|g/dL|mmHg|%|kg|cm)?", data.text)[:20]
    terms = sorted({w for w in re.findall(r"[A-Za-z]{4,}", data.text.lower())
                    if w in {"glucose", "cholesterol", "haemoglobin", "hemoglobin", "creatinine", "pressure", "diabetes", "anaemia", "anemia"}})
    return {"found_values": numbers, "found_terms": terms, "values": labs.read_report(data.text),
            "evidence": _evidence(db, data.text[:500]),
            "safety": "Plain-language information only. This does not interpret your report or diagnose you. Review it with your clinician.",
            "disclaimer": DISCLAIMER}

@router.get("/discovery/mock")
def discovery(user: User = Depends(current_user)):
    return {"is_mock": True, "notice": "Demo data only. Not real providers, doctors, addresses or availability.",
            "providers": [
                {"name": "Demo Clinic A", "type": "clinic", "is_mock": True},
                {"name": "Demo Hospital B", "type": "hospital", "is_mock": True}],
            "doctors": [
                {"name": "Dr Demo One", "specialty": "General Medicine", "is_mock": True},
                {"name": "Dr Demo Two", "specialty": "Paediatrics", "is_mock": True}]}
