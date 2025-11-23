"""WhatsApp sending service (Meta Cloud API + Twilio)."""
from __future__ import annotations

import asyncio
import logging
from typing import Dict, Optional

import httpx
from twilio.base.exceptions import TwilioRestException
from twilio.rest import Client as TwilioClient

from app.config import get_settings

logger = logging.getLogger(__name__)


class WhatsAppService:
    """Send WhatsApp messages through Meta or Twilio APIs."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._meta_url = (
            f"https://graph.facebook.com/v19.0/"
            f"{self.settings.meta_phone_number_id}/messages"
        )
        self._http_client = httpx.AsyncClient(timeout=10)

        if self.settings.twilio_account_sid and self.settings.twilio_auth_token:
            self._twilio_client: Optional[TwilioClient] = TwilioClient(
                self.settings.twilio_account_sid,
                self.settings.twilio_auth_token,
            )
        else:
            self._twilio_client = None

    async def send_message(
        self,
        to: str,
        message: str,
        provider: str = "Meta",
    ) -> Dict[str, str]:
        """Fan-out to provider-specific senders."""
        provider_lower = provider.lower()
        if provider_lower == "twilio":
            return await self._send_twilio_message(to, message)
        return await self._send_meta_message(to, message)

    async def _send_meta_message(self, to: str, message: str) -> Dict[str, str]:
        """Send via Meta Cloud API."""
        payload = {
            "messaging_product": "whatsapp",
            "to": to.replace("+", ""),
            "type": "text",
            "text": {"body": message},
        }
        headers = {
            "Authorization": f"Bearer {self.settings.meta_access_token}",
            "Content-Type": "application/json",
        }
        response = await self._http_client.post(
            self._meta_url,
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        logger.info("Meta WhatsApp message queued for %s", to)
        return response.json()

    async def _send_twilio_message(self, to: str, message: str) -> Dict[str, str]:
        """Send via Twilio WhatsApp."""
        if not self._twilio_client or not self.settings.twilio_whatsapp_number:
            raise RuntimeError("Twilio credentials not configured")

        def _send():
            msg = self._twilio_client.messages.create(
                from_=self.settings.twilio_whatsapp_number,
                body=message,
                to=f"whatsapp:{to}",
            )
            return {"sid": msg.sid, "status": msg.status}

        try:
            result = await asyncio.to_thread(_send)
            logger.info("Twilio WhatsApp message queued for %s", to)
            return result
        except TwilioRestException as exc:
            logger.error("Twilio send failed for %s: %s", to, exc)
            raise

    async def close(self) -> None:
        """Close underlying HTTP client."""
        await self._http_client.aclose()


