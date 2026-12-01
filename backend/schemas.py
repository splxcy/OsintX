from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, Field


ModuleStatus = Literal["found", "not_found", "partial", "error", "cached"]
IndicatorType = Literal["email", "username", "domain", "url", "ip", "hash", "password", "unknown"]


class OsintFinding(BaseModel):
    source: str
    indicator: str
    indicator_type: IndicatorType = "unknown"
    status: ModuleStatus = "found"
    confidence: int = Field(default=80, ge=0, le=100)
    summary: str = ""
    data: dict[str, Any] = Field(default_factory=dict)
    cached: bool = False
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class ScanResponse(BaseModel):
    query: str
    indicator_type: IndicatorType = "unknown"
    total_findings: int = 0
    cached_hits: int = 0
    findings: list[OsintFinding] = Field(default_factory=list)
    pivots: dict[str, list[str]] = Field(default_factory=dict)
