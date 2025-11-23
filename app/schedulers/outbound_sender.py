"""Scheduler for outbound WhatsApp sends."""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Optional

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config import get_settings
from app.services.airtable import AirtableService
from app.services.whatsapp import WhatsAppService

logger = logging.getLogger(__name__)


class OutboundSenderScheduler:
    """Cron-style scheduler that pushes outbound WhatsApp sends."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.airtable = AirtableService()
        self.whatsapp = WhatsAppService()

    def start(self, scheduler: AsyncIOScheduler) -> None:
        """Register job with the provided APScheduler instance."""
        scheduler.add_job(
            self.run_cycle,
            "interval",
            minutes=15,
            id="outbound_sender",
            replace_existing=True,
        )
        logger.info("Outbound sender scheduler registered (every 15 minutes)")

    async def run_cycle(self) -> None:
        """Send eligible messages for all active campaigns."""
        logger.info("Outbound sender cycle started")
        campaigns = await self.airtable.get_active_campaigns()
        total_sent = 0
        for campaign in campaigns:
            if total_sent >= 60:
                logger.info("Rate limit hit (60/hr). Remaining campaigns deferred.")
                break

            campaign_id = campaign["id"]
            contacts = await self.airtable.get_unsent_contacts(
                campaign_id=campaign_id,
                limit=60 - total_sent,
            )

            for contact in contacts:
                phone = contact["fields"]["phone"]
                message_body = contact["fields"].get("personalized_message") or "Hi!"
                provider = contact["fields"].get("whatsapp_provider", "Meta")

                if not self._is_within_business_hours():
                    logger.info("Outside business hours, halting cycle.")
                    return

                try:
                    await self.whatsapp.send_message(
                        to=phone,
                        message=message_body,
                        provider=provider,
                    )
                    await self.airtable.mark_message_sent(contact["id"])
                    await self.airtable.log_activity(
                        action="Message Sent",
                        entity_type="Contact",
                        entity_id=contact["id"],
                        metadata={"campaign_id": campaign_id},
                    )
                    total_sent += 1
                except Exception as exc:  # pragma: no cover - network errors
                    logger.error("Failed to send to %s: %s", phone, exc)
        logger.info("Outbound sender cycle completed (sent: %s)", total_sent)

    def _is_within_business_hours(self) -> bool:
        """Enforce business hour rule from settings."""
        now = datetime.now()
        if now.weekday() >= 5:  # weekend
            return False
        return (
            self.settings.business_hours_start <= now.hour < self.settings.business_hours_end
        )


