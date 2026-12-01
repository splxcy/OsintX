import json
from datetime import datetime, timedelta, timezone
from typing import Any
from sqlalchemy.orm import Session
from db_models import CacheEntry, ScanHistory


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _make_key(module: str, indicator: str) -> str:
    return f"{module.strip().lower()}::{indicator.strip().lower()}"


def get_cached_result(db: Session, module: str, indicator: str) -> dict[str, Any] | None:
    key = _make_key(module, indicator)
    now = _now_utc()
    entry = db.query(CacheEntry).filter(CacheEntry.cache_key == key).first()
    if not entry:
        return None

    expires_at = entry.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= now:
        db.delete(entry)
        db.commit()
        return None

    try:
        return json.loads(entry.payload_json)
    except json.JSONDecodeError:
        return None


def set_cached_result(
    db: Session,
    module: str,
    indicator: str,
    payload: dict[str, Any],
    ttl_seconds: int = 86400,
) -> None:
    key = _make_key(module, indicator)
    expires_at = _now_utc() + timedelta(seconds=ttl_seconds)
    serialized = json.dumps(payload, ensure_ascii=False, default=str)

    entry = db.query(CacheEntry).filter(CacheEntry.cache_key == key).first()
    if entry:
        entry.payload_json = serialized
        entry.expires_at = expires_at
    else:
        entry = CacheEntry(
            cache_key=key,
            module=module.strip().lower(),
            indicator=indicator.strip().lower(),
            payload_json=serialized,
            expires_at=expires_at,
        )
        db.add(entry)
    db.commit()


def save_scan_history(
    db: Session,
    *,
    module: str,
    indicator: str,
    result_payload: Any,
    indicator_type: str = "unknown",
    user_id: int | None = None,
) -> ScanHistory:
    record = ScanHistory(
        user_id=user_id,
        module=module.strip().lower(),
        indicator=indicator.strip(),
        indicator_type=indicator_type,
        result_json=json.dumps(result_payload, ensure_ascii=False, default=str),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
