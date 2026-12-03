import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, Text, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session
from google import genai

load_dotenv()
SECRET = os.getenv("JARVIS_SECRET", "")
API_KEY = os.getenv("GEMINI_API_KEY", "")
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./jarvis.db")
APP_VERSION = os.getenv("APP_VERSION", "0.1.0")
if not SECRET or len(SECRET) < 32:
    raise RuntimeError("JARVIS_SECRET must be set to a random value of at least 32 characters.")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    role: Mapped[str] = mapped_column(String(20))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class Reminder(Base):
    __tablename__ = "reminders"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    message: Mapped[str] = mapped_column(String(500))
    remind_at: Mapped[datetime] = mapped_column(DateTime)
    done: Mapped[bool] = mapped_column(Boolean, default=False)

Base.metadata.create_all(engine)
app = FastAPI(title="JARVIS API", version=APP_VERSION)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict to production app/web origins before public launch.
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class RegisterIn(BaseModel):
    install_id: str = Field(min_length=16, max_length=80)
    display_name: str = Field(min_length=1, max_length=40)

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=8000)

class ReminderIn(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    remind_at: datetime

def issue_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": user_id, "iat": now, "exp": now + timedelta(days=90)},
        SECRET, algorithm="HS256"
    )

def current_user(authorization: Optional[str] = Header(default=None), db: Session = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Oturum bulunamadı.")
    try:
        payload = jwt.decode(authorization[7:], SECRET, algorithms=["HS256"])
        user_id = payload["sub"]
    except Exception:
        raise HTTPException(401, "Oturum geçersiz veya süresi dolmuş.")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(401, "Kullanıcı bulunamadı.")
    return user

@app.get("/health")
def health():
    return {"status": "ok", "version": APP_VERSION}

@app.post("/v1/register")
def register(data: RegisterIn, db: Session = Depends(get_db)):
    # Name-only onboarding; installation ID separates each device's data.
    # This is convenience identity, not strong identity verification.
    user_id = str(uuid.uuid5(uuid.NAMESPACE_URL, data.install_id.strip()))
    user = db.get(User, user_id)
    if user is None:
        user = User(id=user_id, display_name=data.display_name.strip())
        db.add(user)
    else:
        user.display_name = data.display_name.strip()
    db.commit()
    return {"access_token": issue_token(user_id), "display_name": user.display_name}

@app.post("/v1/chat")
def chat(data: ChatIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not API_KEY:
        raise HTTPException(503, "Sunucuda Gemini API anahtarı ayarlanmamış.")
    history = db.query(Message).filter(Message.user_id == user.id).order_by(Message.id.desc()).limit(12).all()
    history.reverse()
    prompt = [
        "Sen JARVIS adlı Türkçe kişisel asistansın. Kısa, açık, nazik ve güvenli yanıt ver. "
        "Yapmadığın işlemi yaptığını söyleme. Kullanıcı adı: " + user.display_name,
        *[f"{m.role}: {m.content}" for m in history],
        f"Kullanıcı: {data.message}",
    ]
    try:
        client = genai.Client(api_key=API_KEY)
        model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
        response = client.models.generate_content(model=model, contents="\n".join(prompt))
        answer = (response.text or "").strip()
        if not answer:
            raise RuntimeError("Model boş yanıt döndürdü.")
    except Exception as exc:
        raise HTTPException(502, f"Gemini yanıt hatası: {str(exc)[:250]}")
    db.add(Message(user_id=user.id, role="Kullanıcı", content=data.message))
    db.add(Message(user_id=user.id, role="JARVIS", content=answer))
    db.commit()
    return {"answer": answer, "model": model}

@app.get("/v1/history")
def history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Message).filter(Message.user_id == user.id).order_by(Message.id.desc()).limit(50).all()
    return [{"role": r.role, "content": r.content, "created_at": r.created_at.isoformat()} for r in reversed(rows)]

@app.delete("/v1/history")
def clear_history(user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.query(Message).filter(Message.user_id == user.id).delete()
    db.commit()
    return {"ok": True}

@app.post("/v1/reminders")
def add_reminder(data: ReminderIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = Reminder(user_id=user.id, message=data.message, remind_at=data.remind_at)
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "message": item.message, "remind_at": item.remind_at.isoformat(), "done": item.done}

@app.get("/v1/reminders")
def reminders(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Reminder).filter(Reminder.user_id == user.id).order_by(Reminder.remind_at).all()
    return [{"id": r.id, "message": r.message, "remind_at": r.remind_at.isoformat(), "done": r.done} for r in rows]

@app.get("/v1/app-version")
def app_version():
    return {
        "version": APP_VERSION,
        "android_store_url": os.getenv("ANDROID_STORE_URL", ""),
        "ios_store_url": os.getenv("IOS_STORE_URL", ""),
        "update_policy": "App Store / Google Play handles installation updates."
    }
