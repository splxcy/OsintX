from urllib.parse import urlparse
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db
from schemas import OsintFinding
from services.cache_service import get_cached_result, save_scan_history, set_cached_result
from services.http_client import fetch_text, get_async_client
import httpx

router = APIRouter(prefix="/api/web", tags=["Web Recon"])

SECURITY_HEADERS = [
    "content-security-policy",
    "strict-transport-security",
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
    "permissions-policy",
]


def _normalize_url(raw: str) -> str:
    value = raw.strip()
    if not value:
        raise ValueError("URL vacia")
    if not value.startswith(("http://", "https://")):
        value = f"https://{value}"
    parsed = urlparse(value)
    if not parsed.netloc:
        raise ValueError("URL invalida")
    return value


@router.get("/inspect", response_model=OsintFinding)
async def inspect_web(
    url: str = Query(..., description="Dominio o URL a inspeccionar"),
    force_refresh: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    try:
        target_url = _normalize_url(url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if not force_refresh:
        cached = get_cached_result(db, "web_recon", target_url)
        if cached:
            finding = OsintFinding(**cached)
            finding.cached = True
            finding.status = "cached"
            return finding

    redirect_chain: list[str] = []
    try:
        async with get_async_client(timeout=8.0) as client:
            resp = await client.get(target_url)
            redirect_chain = [str(r.url) for r in resp.history]
            final_url = str(resp.url)
            headers_lower = {k.lower(): v for k, v in resp.headers.items()}
            present_security = {h: headers_lower[h] for h in SECURITY_HEADERS if h in headers_lower}
            missing_security = [h for h in SECURITY_HEADERS if h not in headers_lower]
            server_header = headers_lower.get("server")
            powered_by = headers_lower.get("x-powered-by")
            status_code = resp.status_code
    except httpx.TimeoutException:
        return OsintFinding(
            source="web_recon",
            indicator=target_url,
            indicator_type="url",
            status="error",
            confidence=0,
            summary="Tiempo de espera agotado al conectar con el sitio",
            data={"url": target_url, "error": "Timeout"},
        )
    except httpx.HTTPError as exc:
        return OsintFinding(
            source="web_recon",
            indicator=target_url,
            indicator_type="url",
            status="error",
            confidence=0,
            summary=f"Error de red: {exc}",
            data={"url": target_url, "error": str(exc)},
        )

    parsed_final = urlparse(final_url)
    robots_url = f"{parsed_final.scheme}://{parsed_final.netloc}/robots.txt"
    robots_status, robots_text, _ = await fetch_text(robots_url, timeout=5.0)
    has_robots = robots_status == 200 and bool((robots_text or "").strip())

    data = {
        "requested_url": target_url,
        "final_url": final_url,
        "status_code": status_code,
        "redirects": redirect_chain,
        "server": server_header,
        "x_powered_by": powered_by,
        "security_headers_present": present_security,
        "security_headers_missing": missing_security,
        "robots_txt_found": has_robots,
        "robots_txt_url": robots_url,
    }

    finding = OsintFinding(
        source="web_recon",
        indicator=target_url,
        indicator_type="url",
        status="found",
        confidence=85,
        summary=f"HTTP {status_code} en {final_url} ({len(present_security)}/{len(SECURITY_HEADERS)} cabeceras de seguridad, robots.txt: {'si' if has_robots else 'no'})",
        data=data,
    )

    set_cached_result(db, "web_recon", target_url, finding.model_dump(), ttl_seconds=43200)
    save_scan_history(db, module="web_recon", indicator=target_url, indicator_type="url", result_payload=finding.model_dump())
    return finding
