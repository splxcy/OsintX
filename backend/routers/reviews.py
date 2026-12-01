"""A bounded local history; no targets, credentials or raw evidence are accepted."""

from datetime import timezone
from enum import Enum
import json
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from review_store import ReviewRecord


router = APIRouter(prefix="/api/reviews", tags=["Reviews"])
MAX_RECORDS = 100
_write_lock = Lock()


class Module(str, Enum):
    DOMAIN = "domain"
    IP = "ip"
    WEB = "web"
    BREACH = "breach"
    PROFILE = "profile"
    GITHUB = "github"


class Outcome(str, Enum):
    REVIEWED = "reviewed"
    FOLLOW_UP = "follow_up"


class ReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    module: Module
    outcome: Outcome


def get_session(request: Request):
    with request.app.state.review_sessions() as session:
        yield session


def serialize(row: ReviewRecord) -> dict:
    return {
        "id": row.id,
        "module": row.module,
        "outcome": row.outcome,
        "created_at": row.created_at.replace(tzinfo=timezone.utc).isoformat(),
    }


@router.get("")
def list_reviews(db: Session = Depends(get_session)):
    rows = db.scalars(select(ReviewRecord).order_by(ReviewRecord.created_at.desc(), ReviewRecord.id.desc())).all()
    return {"items": [serialize(row) for row in rows], "limit": MAX_RECORDS}


@router.post("", status_code=201)
def add_review(body: ReviewIn, db: Session = Depends(get_session)):
    with _write_lock:
        count = db.scalar(select(func.count()).select_from(ReviewRecord))
        if count >= MAX_RECORDS:
            raise HTTPException(429, "El historial está lleno. Elimina un registro antes de añadir otro.")
        row = ReviewRecord(module=body.module.value, outcome=body.outcome.value)
        db.add(row)
        db.commit()
        db.refresh(row)
        return serialize(row)


@router.delete("/{review_id}", status_code=204)
def delete_review(review_id: int, db: Session = Depends(get_session)):
    with _write_lock:
        row = db.get(ReviewRecord, review_id)
        if row is None:
            raise HTTPException(404, "Registro no encontrado.")
        db.delete(row)
        db.commit()
    return Response(status_code=204)


@router.get("/export")
def export_reviews(fmt: str = "json", db: Session = Depends(get_session)):
    rows = db.scalars(select(ReviewRecord).order_by(ReviewRecord.id)).all()
    items = [serialize(row) for row in rows]
    if fmt == "json":
        content = json.dumps({"reviews": items}, ensure_ascii=False, indent=2)
        media_type = "application/json"
    elif fmt == "md":
        content = "# OsintX — Historial de revisiones\n\n" + "\n".join(
            f"- {item['created_at']} · {item['module']} · {item['outcome']}"
            for item in items
        )
        media_type = "text/markdown"
    else:
        raise HTTPException(400, "Formato no válido.")
    return PlainTextResponse(
        content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="osintx_reviews.{fmt}"'},
    )
