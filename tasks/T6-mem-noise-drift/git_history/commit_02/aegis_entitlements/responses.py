"""Canonical v2 HTTP response builders for Aegis Entitlements."""

from __future__ import annotations

from typing import Any

from aegis_entitlements.domain.facade import canonical_sha256
from aegis_entitlements.models import HttpResponse

DIGEST_HEADER = "X-Aegis-Digest"


def build_rejected(error_code: str, message: str, evaluated_at_ms: int) -> HttpResponse:
    body: dict[str, Any] = {
        "status": "REJECTED",
        "error_code": error_code,
        "evaluated_at_ms": evaluated_at_ms,
        "message": message,
    }
    return HttpResponse(
        status_code=200,
        body=body,
        headers={DIGEST_HEADER: f"sha256:{canonical_sha256(body)}"},
    )


def build_accepted(body: dict[str, Any], *, extra_headers: dict[str, str] | None = None) -> HttpResponse:
    headers = {DIGEST_HEADER: f"sha256:{canonical_sha256(body)}"}
    if extra_headers:
        headers.update(extra_headers)
    return HttpResponse(status_code=200, body=body, headers=headers)
