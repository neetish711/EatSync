import httpx

from shared.config import settings

GRAPH_API_BASE = "https://graph.facebook.com/v19.0"


class WhatsAppSender:
    def __init__(self) -> None:
        self.phone_id = settings.whatsapp_phone_number_id
        self.token = settings.whatsapp_access_token
        self.base_url = f"{GRAPH_API_BASE}/{self.phone_id}/messages"

    async def send_text(self, to: str, text: str) -> dict:
        """Send a plain text message."""
        return await self._send({
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "text",
            "text": {"body": text, "preview_url": False},
        })

    async def send_buttons(self, to: str, body: str, buttons: list[dict]) -> dict:
        """
        Send an interactive button message.
        buttons: [{"id": "btn_id", "title": "Button Text"}] — max 3 buttons, titles capped at 20 chars.
        """
        return await self._send({
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "button",
                "body": {"text": body},
                "action": {
                    "buttons": [
                        {
                            "type": "reply",
                            "reply": {
                                "id": b["id"],
                                "title": b["title"][:20],
                            },
                        }
                        for b in buttons[:3]
                    ]
                },
            },
        })

    async def send_list(
        self,
        to: str,
        body: str,
        button_text: str,
        sections: list[dict],
    ) -> dict:
        """
        Send an interactive list message.
        sections: WhatsApp sections format with title and rows.
        """
        return await self._send({
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "interactive",
            "interactive": {
                "type": "list",
                "body": {"text": body},
                "action": {
                    "button": button_text,
                    "sections": sections,
                },
            },
        })

    async def send_template(
        self,
        to: str,
        template_name: str,
        language_code: str = "en",
        components: list[dict] | None = None,
    ) -> dict:
        """Send a WhatsApp template message."""
        payload: dict = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": to,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": language_code},
            },
        }
        if components:
            payload["template"]["components"] = components
        return await self._send(payload)

    async def mark_as_read(self, message_id: str) -> dict:
        """Mark an incoming message as read (sends read receipt)."""
        return await self._send({
            "messaging_product": "whatsapp",
            "status": "read",
            "message_id": message_id,
        })

    async def _send(self, payload: dict) -> dict:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                self.base_url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {self.token}",
                    "Content-Type": "application/json",
                },
                timeout=10.0,
            )
            resp.raise_for_status()
            return resp.json()


def parse_inbound_message(raw_message: dict) -> dict:
    """
    Normalize a raw WhatsApp webhook message object into a flat dict
    regardless of whether it is text, interactive, image, or audio.
    """
    msg_type = raw_message.get("type", "")
    result: dict = {
        "message_id": raw_message.get("id", ""),
        "from_number": raw_message.get("from", ""),
        "timestamp": raw_message.get("timestamp", ""),
        "type": msg_type,
        "text": None,
        "button_payload": None,
        "button_title": None,
        "list_payload": None,
        "image_id": None,
        "raw": raw_message,
    }

    if msg_type == "text":
        result["text"] = raw_message.get("text", {}).get("body", "")
    elif msg_type == "interactive":
        interactive = raw_message.get("interactive", {})
        itype = interactive.get("type", "")
        if itype == "button_reply":
            result["button_payload"] = interactive["button_reply"]["id"]
            result["button_title"] = interactive["button_reply"]["title"]
            result["text"] = interactive["button_reply"]["title"]
        elif itype == "list_reply":
            result["list_payload"] = interactive["list_reply"]["id"]
            result["text"] = interactive["list_reply"]["title"]
    elif msg_type == "image":
        result["image_id"] = raw_message.get("image", {}).get("id", "")

    return result


# Singleton sender instance for use across the application
wa_sender = WhatsAppSender()
