import logging
import httpx

from shared.config import settings

logger = logging.getLogger(__name__)

EXOTEL_API_BASE = "https://api.exotel.com/v1/Accounts/{sid}/Calls/connect"


async def make_call(to_phone: str, from_phone: str, call_flow_id: str) -> dict:
    """Initiate an Exotel outbound call. Returns Exotel API response dict."""
    if not settings.exotel_sid or not settings.exotel_token:
        logger.warning("Exotel credentials not configured — skipping call to %s", to_phone)
        return {"status": "skipped", "reason": "no_credentials"}

    url = EXOTEL_API_BASE.format(sid=settings.exotel_sid)
    payload = {
        "From": to_phone,
        "To": from_phone,
        "CallerId": settings.exotel_from_number,
        "Url": f"http://my.exotel.com/exoml/start/{call_flow_id}",
        "TimeLimit": 120,
        "StatusCallback": "",
    }

    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.post(
            url,
            data=payload,
            auth=(settings.exotel_sid, settings.exotel_token),
        )

    if resp.status_code >= 400:
        logger.error("Exotel call failed: %s %s", resp.status_code, resp.text)
        return {"status": "error", "code": resp.status_code}

    return resp.json()
