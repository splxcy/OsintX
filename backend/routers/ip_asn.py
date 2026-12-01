import ipaddress
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db
from schemas import OsintFinding
from services.cache_service import get_cached_result, save_scan_history, set_cached_result
from services.http_client import fetch_json

router = APIRouter(prefix="/api/ip", tags=["IP & ASN"])


@router.get("/{ip_address}", response_model=OsintFinding)
async def lookup_ip(
    ip_address: str,
    force_refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    cleaned = ip_address.strip()
    try:
        parsed_ip = ipaddress.ip_address(cleaned)
    except ValueError:
        raise HTTPException(status_code=400, detail="Direccion IP no valida")

    if parsed_ip.is_private or parsed_ip.is_loopback or parsed_ip.is_reserved:
        raise HTTPException(status_code=400, detail="Solo se pueden consultar IPs publicas")

    if not force_refresh:
        cached = get_cached_result(db, "ip_asn", cleaned)
        if cached:
            finding = OsintFinding(**cached)
            finding.cached = True
            finding.status = "cached"
            return finding

    status_code, payload, error = await fetch_json(f"https://ipwho.is/{cleaned}", timeout=7.0)
    if error or not isinstance(payload, dict) or not payload.get("success", False):
        finding = OsintFinding(
            source="ipwho.is",
            indicator=cleaned,
            indicator_type="ip",
            status="error",
            confidence=0,
            summary=error or payload.get("message", "No se pudo consultar la IP") if isinstance(payload, dict) else "Error de consulta",
            data={"http_status": status_code, "error": error},
        )
        return finding

    conn = payload.get("connection") or {}
    tz = payload.get("timezone") or {}
    data = {
        "ip": cleaned,
        "type": payload.get("type"),
        "country": payload.get("country"),
        "country_code": payload.get("country_code"),
        "region": payload.get("region"),
        "city": payload.get("city"),
        "latitude": payload.get("latitude"),
        "longitude": payload.get("longitude"),
        "isp": conn.get("isp"),
        "org": conn.get("org"),
        "asn": conn.get("asn"),
        "domain": conn.get("domain"),
        "timezone": tz.get("id"),
    }

    finding = OsintFinding(
        source="ipwho.is",
        indicator=cleaned,
        indicator_type="ip",
        status="found",
        confidence=90,
        summary=f"{cleaned} en {data.get('city') or 'N/A'}, {data.get('country') or 'N/A'} (ISP: {data.get('isp') or 'N/A'})",
        data=data,
    )

    set_cached_result(db, "ip_asn", cleaned, finding.model_dump(), ttl_seconds=86400)
    save_scan_history(db, module="ip_asn", indicator=cleaned, indicator_type="ip", result_payload=finding.model_dump())
    return finding
