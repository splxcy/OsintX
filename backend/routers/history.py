import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse, JSONResponse
from sqlalchemy.orm import Session
from database import get_db
from db_models import ScanHistory

router = APIRouter(prefix="/api/history", tags=["History & Export"])


@router.get("")
def list_history(
    limit: int = Query(default=25, ge=1, le=100),
    module: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(ScanHistory).order_by(ScanHistory.created_at.desc())
    if module:
        query = query.filter(ScanHistory.module == module.strip().lower())
    rows = query.limit(limit).all()

    items = []
    for row in rows:
        try:
            parsed = json.loads(row.result_json)
        except json.JSONDecodeError:
            parsed = {}
        items.append(
            {
                "id": row.id,
                "module": row.module,
                "indicator": row.indicator,
                "indicator_type": row.indicator_type,
                "summary": parsed.get("summary", ""),
                "status": parsed.get("status", ""),
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
        )
    return {"total": len(items), "items": items}


@router.get("/{scan_id}")
def get_history_item(scan_id: int, db: Session = Depends(get_db)):
    row = db.query(ScanHistory).filter(ScanHistory.id == scan_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    try:
        payload = json.loads(row.result_json)
    except json.JSONDecodeError:
        payload = {"raw": row.result_json}
    return {
        "id": row.id,
        "module": row.module,
        "indicator": row.indicator,
        "indicator_type": row.indicator_type,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "result": payload,
    }


@router.delete("/{scan_id}")
def delete_history_item(scan_id: int, db: Session = Depends(get_db)):
    row = db.query(ScanHistory).filter(ScanHistory.id == scan_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Registro no encontrado")
    db.delete(row)
    db.commit()
    return {"deleted": True, "id": scan_id}


@router.get("/{scan_id}/export")
def export_history_item(
    scan_id: int,
    fmt: str = Query(default="md", pattern="^(md|json)$"),
    db: Session = Depends(get_db),
):
    row = db.query(ScanHistory).filter(ScanHistory.id == scan_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Registro no encontrado")

    try:
        payload = json.loads(row.result_json)
    except json.JSONDecodeError:
        payload = {"raw": row.result_json}

    if fmt == "json":
        return JSONResponse(
            content={
                "id": row.id,
                "module": row.module,
                "indicator": row.indicator,
                "indicator_type": row.indicator_type,
                "created_at": row.created_at.isoformat() if row.created_at else None,
                "result": payload,
            },
            headers={"Content-Disposition": f'attachment; filename="osintx_scan_{scan_id}.json"'},
        )

    md_lines = [
        f"# Reporte OsintX - Escaneo #{row.id}",
        "",
        f"- **Indicador:** `{row.indicator}`",
        f"- **Tipo:** `{row.indicator_type}`",
        f"- **Modulo:** `{row.module}`",
        f"- **Fecha (UTC):** `{row.created_at.isoformat() if row.created_at else 'N/A'}`",
        f"- **Resumen:** {payload.get('summary', 'Sin resumen')}",
        "",
        "## Datos recolectados",
        "",
        "```json",
        json.dumps(payload.get("data", payload), indent=2, ensure_ascii=False),
        "```",
    ]
    return PlainTextResponse(
        content="\n".join(md_lines),
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="osintx_scan_{scan_id}.md"'},
    )
