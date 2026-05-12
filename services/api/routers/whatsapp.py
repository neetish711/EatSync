import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, Request

from services.api.middleware.rate_limiter import rate_limit_whatsapp
from shared.config import settings
from shared.utils.crypto import verify_meta_signature
from shared.utils.whatsapp_formatter import parse_inbound_message

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/webhook/whatsapp", include_in_schema=False)
async def verify_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
) -> int:
    """Meta webhook verification handshake (GET).

    Meta sends this request when you save a new webhook URL in the
    developer portal. We must echo back hub.challenge as a plain integer.
    """
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_webhook_secret:
        return int(hub_challenge)
    raise HTTPException(status_code=403, detail="Webhook verification failed")


@router.post(
    "/webhook/whatsapp",
    dependencies=[Depends(rate_limit_whatsapp)],
)
async def whatsapp_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
) -> dict:
    """Receive inbound WhatsApp messages from Meta Cloud API.

    We respond with HTTP 200 immediately and process the payload asynchronously
    so that Meta does not retry the webhook (their timeout is ~5 s).
    Signature verification is enforced in production environments.
    """
    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")

    if settings.is_production and not verify_meta_signature(
        body, signature, settings.whatsapp_webhook_secret
    ):
        logger.warning("Rejected WhatsApp webhook with invalid HMAC signature")
        raise HTTPException(status_code=403, detail="Invalid signature")

    payload: dict = await request.json()
    background_tasks.add_task(process_whatsapp_event, payload)
    return {"status": "ok"}


async def process_whatsapp_event(payload: dict) -> None:
    """Extract messages from the Meta Cloud API webhook envelope and route them.

    Meta payload structure:
    {
      "entry": [
        {
          "changes": [
            {
              "value": {
                "messages": [...],
                "statuses": [...]   # delivery/read receipts — ignored here
              }
            }
          ]
        }
      ]
    }

    Each message is parsed into a normalised dict by parse_inbound_message()
    and then handed off to the message router which dispatches it to the
    appropriate LangGraph workflow.
    """
    from workflows.message_router import route_message

    try:
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                messages = value.get("messages")
                if not messages:
                    continue
                for raw_message in messages:
                    try:
                        parsed = parse_inbound_message(raw_message)
                        await route_message(parsed)
                    except Exception as msg_exc:
                        logger.error(
                            "Failed to process individual message %s: %s",
                            raw_message.get("id", "unknown"),
                            msg_exc,
                            exc_info=True,
                        )
    except Exception as exc:
        logger.error(
            "Unhandled error in process_whatsapp_event: %s", exc, exc_info=True
        )
