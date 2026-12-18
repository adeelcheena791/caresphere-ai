"""Voice uses exactly the same assistant as the chat."""
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy.orm import Session

from ..assistant import engine
from ..core.schemas import ApiModel
from ..database import get_db
from ..deps import current_user
from ..models import User

router = APIRouter(tags=["voice"])
VOICES = {"en": "en-US-AriaNeural", "ur": "ur-PK-UzmaNeural", "roman_ur": "ur-PK-UzmaNeural",
          "hi": "hi-IN-SwaraNeural"}

class VoiceIn(ApiModel):
    text: str = Field(default="", max_length=2000)
    question: str = Field(default="", max_length=2000)
    conversation_id: str | None = Field(default=None, max_length=36)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    city: str = Field(default="", max_length=120)

@router.get("/voice/config")
def config(user: User = Depends(current_user)):
    return {"voices": VOICES, "stt": "browser-or-groq-whisper", "tts": "edge-neural-or-browser",
            "avatar": "homepage-assistant", "paid_upgrade": "elevenlabs-realtime-avatar"}

@router.post("/voice/ask")
async def voice_ask(data: VoiceIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    question = (data.text or data.question).strip()
    if not question:
        raise HTTPException(422, "Please say or type a question")
    result = await engine.answer(db, user.id, question, conversation_id=data.conversation_id,
                                 lat=data.lat, lon=data.lon, city=data.city)
    speak = re.sub(r"\s+", " ", re.sub(r"\[\d+\]", "", result["answer"])).strip()[:900]
    return {**result, "speak_text": speak, "voice": VOICES.get(result["language"], VOICES["en"]),
            "avatar_state": "speaking"}
