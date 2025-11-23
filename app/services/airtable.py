"""Airtable data access layer."""
from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

from pyairtable import Api

from app.config import get_settings


class AirtableService:
    """Service responsible for all Airtable interactions."""

    def __init__(self) -> None:
        settings = get_settings()
        self._api = Api(settings.airtable_api_key)
        self._base_id = settings.airtable_base_id

    def _table(self, table_name: str):
        """Return a Table instance for the given table name."""
        return self._api.table(self._base_id, table_name)

    async def _to_thread(self, func, *args, **kwargs):
        """Execute blocking Airtable call in a thread."""
        return await asyncio.to_thread(func, *args, **kwargs)

    async def create_campaign(
        self,
        user_id: str,
        campaign_name: str,
        script_id: str,
        status: str = "Active",
    ) -> Dict[str, Any]:
        """Create a campaign record."""

        payload = {
            "user_id": user_id,
            "campaign_name": campaign_name,
            "script_id": script_id,
            "status": status,
            "created_at": datetime.utcnow().isoformat(),
        }
        return await self._to_thread(self._table("Campaigns").create, payload)

    async def bulk_create_contacts(
        self,
        contacts: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Bulk insert contacts for a campaign."""
        if not contacts:
            return []
        return await self._to_thread(
            self._table("Contacts").batch_create,
            contacts,
            typecast=True,
        )

    async def get_active_campaigns(self) -> List[Dict[str, Any]]:
        """Fetch all active campaigns."""
        formula = "{status} = 'Active'"
        return await self._to_thread(
            self._table("Campaigns").all,
            formula=formula,
        )

    async def get_unsent_contacts(
        self,
        campaign_id: str,
        limit: int = 60,
    ) -> List[Dict[str, Any]]:
        """Fetch contacts that still need the initial send."""
        formula = (
            f"AND({{campaign_id}} = '{campaign_id}', {{message_sent}} = FALSE())"
        )
        return await self._to_thread(
            self._table("Contacts").all,
            formula=formula,
            max_records=limit,
        )

    async def mark_message_sent(
        self,
        contact_id: str,
        follow_up_count: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Update a contact once a message has been sent."""
        payload: Dict[str, Any] = {
            "message_sent": True,
            "sent_at": datetime.utcnow().isoformat(),
        }
        if follow_up_count is not None:
            payload["follow_up_count"] = follow_up_count

        return await self._to_thread(
            self._table("Contacts").update,
            contact_id,
            payload,
        )

    async def log_activity(
        self,
        action: str,
        entity_type: str,
        entity_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Write to the ActivityLog table."""
        payload = {
            "action": action,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "metadata": metadata or {},
            "timestamp": datetime.utcnow().isoformat(),
        }
        return await self._to_thread(
            self._table("ActivityLog").create,
            payload,
            typecast=True,
        )

    async def is_opted_out(self, phone: str) -> bool:
        """Check if a phone number exists in the opt-out list."""
        formula = f"{{phone}} = '{phone}'"
        record = await self._to_thread(
            self._table("OptOuts").first,
            formula=formula,
        )
        return record is not None

    async def find_contact_by_phone(
        self,
        phone: str,
    ) -> Optional[Dict[str, Any]]:
        """Return the latest contact record for a given phone number."""
        formula = f"{{phone}} = '{phone}'"
        return await self._to_thread(
            self._table("Contacts").first,
            formula=formula,
        )

    async def update_contact_reply(
        self,
        contact_id: str,
        reply_text: str,
        classification: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Update contact record with reply metadata."""
        payload = {
            "replied": True,
            "reply_text": reply_text,
            "reply_at": datetime.utcnow().isoformat(),
            "classification": classification["classification"],
            "lead_score": classification["lead_score"],
            "sentiment": classification["sentiment"],
        }
        return await self._to_thread(
            self._table("Contacts").update,
            contact_id,
            payload,
        )


