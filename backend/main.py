import os
import json
from datetime import datetime
from typing import Optional, List
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func, desc
from dotenv import load_dotenv

from database import get_db, engine, Base
from models import Competitor, Shadowban, BanEvent, NotificationLog
from email_service import send_notification, notify_new_ban, notify_access_attempt, notify_ota_intercept

load_dotenv()

# ── Lifespan ──
@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title="Shiori Tamano Shadowban Dashboard", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── WebSocket Manager ──
class ConnectionManager:
    def __init__(self):
        self.active: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        self.active.remove(ws)

    async def broadcast(self, message: dict):
        for conn in self.active:
            try:
                await conn.send_json(message)
            except Exception:
                pass

manager = ConnectionManager()

# ── Pydantic Schemas ──
class ShadowbanCreate(BaseModel):
    competitor_id: int
    ip_address: Optional[str] = None
    browser_fingerprint: Optional[str] = None
    email: Optional[str] = None
    reason: str
    ban_tier: str = "AMBER"

class ShadowbanUpdate(BaseModel):
    ban_tier: Optional[str] = None
    is_active: Optional[bool] = None

class OTAPayload(BaseModel):
    competitor_id: int
    ota_source: str
    booking_reference: Optional[str] = None
    guest_email: Optional[str] = None
    details: dict = {}

# ── API Endpoints ──

@app.get("/api/competitors")
def list_competitors(db: Session = Depends(get_db)):
    comps = db.query(Competitor).order_by(Competitor.number).all()
    return [
        {
            "id": c.id, "number": c.number, "name": c.name,
            "house_classification": c.house_classification,
            "google_stars": float(c.google_stars) if c.google_stars else None,
            "baseline_price_jpy": c.baseline_price_jpy,
            "address": c.address, "telephone": c.telephone,
            "has_direct_booking": c.has_direct_booking,
            "primary_website": c.primary_website,
            "primary_ota": c.primary_ota,
            "other_channels": c.other_channels or [],
            "amenities": c.amenities, "details": c.details,
            "parking": c.parking,
            "check_in_time": str(c.check_in_time) if c.check_in_time else None,
            "check_out_time": str(c.check_out_time) if c.check_out_time else None,
            "sleep_capacity": c.sleep_capacity,
            "bedrooms": c.bedrooms, "beds": c.beds, "bathrooms": c.bathrooms,
        }
        for c in comps
    ]


@app.get("/api/shadowbans")
def list_shadowbans(
    active_only: bool = Query(True),
    db: Session = Depends(get_db),
):
    q = db.query(Shadowban)
    if active_only:
        q = q.filter(Shadowban.is_active == True)
    bans = q.order_by(desc(Shadowban.banned_at)).all()
    return [
        {
            "id": b.id,
            "competitor_id": b.competitor_id,
            "competitor_name": b.competitor.name if b.competitor else None,
            "ip_address": b.ip_address,
            "browser_fingerprint": b.browser_fingerprint,
            "email": b.email,
            "reason": b.reason,
            "ban_tier": b.ban_tier,
            "banned_at": b.banned_at.isoformat() if b.banned_at else None,
            "last_attempt": b.last_attempt.isoformat() if b.last_attempt else None,
            "attempt_count": b.attempt_count,
            "is_active": b.is_active,
        }
        for b in bans
    ]


@app.post("/api/shadowbans")
def create_shadowban(data: ShadowbanCreate, db: Session = Depends(get_db)):
    comp = db.query(Competitor).filter(Competitor.id == data.competitor_id).first()
    if not comp:
        raise HTTPException(404, "Competitor not found")

    ban = Shadowban(
        competitor_id=data.competitor_id,
        ip_address=data.ip_address,
        browser_fingerprint=data.browser_fingerprint,
        email=data.email,
        reason=data.reason,
        ban_tier=data.ban_tier,
    )
    db.add(ban)
    db.flush()

    event = BanEvent(
        shadowban_id=ban.id,
        event_type="BAN_CREATED",
        details={"reason": data.reason, "tier": data.ban_tier},
    )
    db.add(event)
    db.flush()

    notify_new_ban(comp.name, data.reason, data.ban_tier)

    notif = NotificationLog(
        event_id=event.id,
        email_sent_to=os.getenv("NOTIFY_EMAIL", "info@shioritamano.com"),
        subject=f"[SHADOWBAN] New adversary flagged - {comp.name}",
        status="SENT",
    )
    db.add(notif)
    db.commit()

    return {
        "id": ban.id, "competitor_name": comp.name,
        "ban_tier": ban.ban_tier, "banned_at": ban.banned_at.isoformat(),
    }


@app.get("/api/shadowbans/{ban_id}")
def get_shadowban(ban_id: int, db: Session = Depends(get_db)):
    ban = db.query(Shadowban).filter(Shadowban.id == ban_id).first()
    if not ban:
        raise HTTPException(404, "Shadowban not found")
    return {
        "id": ban.id, "competitor_id": ban.competitor_id,
        "competitor_name": ban.competitor.name if ban.competitor else None,
        "ip_address": ban.ip_address, "email": ban.email,
        "reason": ban.reason, "ban_tier": ban.ban_tier,
        "banned_at": ban.banned_at.isoformat() if ban.banned_at else None,
        "attempt_count": ban.attempt_count, "is_active": ban.is_active,
    }


@app.delete("/api/shadowbans/{ban_id}")
def delete_shadowban(ban_id: int, db: Session = Depends(get_db)):
    ban = db.query(Shadowban).filter(Shadowban.id == ban_id).first()
    if not ban:
        raise HTTPException(404, "Shadowban not found")

    comp_name = ban.competitor.name if ban.competitor else "Unknown"
    ban.is_active = False
    event = BanEvent(shadowban_id=ban.id, event_type="BAN_REMOVED", details={"removed": True})
    db.add(event)
    db.commit()
    return {"status": "removed", "competitor": comp_name}


@app.get("/api/events")
def list_events(
    shadowban_id: Optional[int] = Query(None),
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    q = db.query(BanEvent)
    if shadowban_id:
        q = q.filter(BanEvent.shadowban_id == shadowban_id)
    events = q.order_by(desc(BanEvent.created_at)).limit(limit).all()
    return [
        {
            "id": e.id, "shadowban_id": e.shadowban_id,
            "competitor_name": e.shadowban.competitor.name if e.shadowban and e.shadowban.competitor else None,
            "event_type": e.event_type,
            "ip_used": e.ip_used,
            "details": e.details,
            "created_at": e.created_at.isoformat() if e.created_at else None,
        }
        for e in events
    ]


@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    total_bans = db.query(Shadowban).filter(Shadowban.is_active == True).count()
    today = datetime.utcnow().date()
    attempts_today = (
        db.query(BanEvent)
        .filter(BanEvent.event_type == "ACCESS_ATTEMPT", func.date(BanEvent.created_at) == today)
        .count()
    )
    total_emails = db.query(NotificationLog).count()
    tier_counts = dict(
        db.query(Shadowban.ban_tier, func.count(Shadowban.id))
        .filter(Shadowban.is_active == True)
        .group_by(Shadowban.ban_tier)
        .all()
    )
    return {
        "total_bans": total_bans,
        "attempts_today": attempts_today,
        "total_emails": total_emails,
        "tier_counts": tier_counts,
    }


@app.post("/api/webhook/ota-intercept")
def ota_intercept(data: OTAPayload, db: Session = Depends(get_db)):
    comp = db.query(Competitor).filter(Competitor.id == data.competitor_id).first()
    if not comp:
        raise HTTPException(404, "Competitor not found")

    ban = db.query(Shadowban).filter(
        Shadowban.competitor_id == data.competitor_id,
        Shadowban.is_active == True,
    ).first()

    event = BanEvent(
        shadowban_id=ban.id if ban else None,
        event_type="OTA_INTERCEPT",
        details={**data.details, "ota_source": data.ota_source, "booking_ref": data.booking_reference},
    )
    db.add(event)
    db.flush()

    notify_ota_intercept(comp.name, data.ota_source, json.dumps(data.details))

    notif = NotificationLog(
        event_id=event.id,
        email_sent_to=os.getenv("NOTIFY_EMAIL", "info@shioritamano.com"),
        subject=f"[OTA BLOCK] {comp.name} via {data.ota_source}",
        status="SENT",
    )
    db.add(notif)
    db.commit()

    return {"status": "intercepted", "competitor": comp.name, "ota": data.ota_source}


@app.post("/api/shadowbans/{ban_id}/attempt")
def record_attempt(ban_id: int, ip: Optional[str] = None, db: Session = Depends(get_db)):
    ban = db.query(Shadowban).filter(Shadowban.id == ban_id).first()
    if not ban:
        raise HTTPException(404, "Shadowban not found")

    ban.attempt_count = (ban.attempt_count or 0) + 1
    ban.last_attempt = func.now()

    event = BanEvent(
        shadowban_id=ban.id,
        event_type="ACCESS_ATTEMPT",
        ip_used=ip,
        details={"attempt_number": ban.attempt_count},
    )
    db.add(event)
    db.flush()

    comp_name = ban.competitor.name if ban.competitor else "Unknown"
    notify_access_attempt(comp_name, ip or "unknown", f"Attempt #{ban.attempt_count}")

    notif = NotificationLog(
        event_id=event.id,
        email_sent_to=os.getenv("NOTIFY_EMAIL", "info@shioritamano.com"),
        subject=f"[SHADOWBAN ATTEMPT] {comp_name} tried to access",
        status="SENT",
    )
    db.add(notif)
    db.commit()

    return {"status": "recorded", "attempt_count": ban.attempt_count}


@app.get("/api/notifications")
def list_notifications(limit: int = Query(50, le=200), db: Session = Depends(get_db)):
    notifs = db.query(NotificationLog).order_by(desc(NotificationLog.sent_at)).limit(limit).all()
    return [
        {
            "id": n.id, "event_id": n.event_id,
            "email_sent_to": n.email_sent_to,
            "subject": n.subject,
            "sent_at": n.sent_at.isoformat() if n.sent_at else None,
            "status": n.status,
        }
        for n in notifs
    ]


# ── WebSocket ──
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        while True:
            data = await ws.receive_text()
            if data == "ping":
                await ws.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(ws)


# ── Serve React build ──
frontend_build = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.exists(frontend_build):
    app.mount("/", StaticFiles(directory=frontend_build, html=True), name="static")
