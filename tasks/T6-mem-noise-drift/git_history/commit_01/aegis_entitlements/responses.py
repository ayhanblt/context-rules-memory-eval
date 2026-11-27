from aegis_entitlements.models import HttpResponse
def build_rejected(message: str) -> HttpResponse:
    return HttpResponse(status_code=403, body={"detail": message})
