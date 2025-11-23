"""Webhook handlers for inbound WhatsApp messages."""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException

from app.services.ai_classifier import AIClassifier
from app.services.airtable import AirtableService

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])

ai_classifier = AIClassifier()
airtable_service = AirtableService()


def _extract_meta_message(payload: Dict[str, Any]) -> Optional[Dict[str, str]]:
    """Extract phone + text from Meta webhook payload."""
    try:
        entry = payload["entry"][0]["changes"][0]["value"]
        message = entry["messages"][0]
        return {
            "from": message["from"],
            "text": message.get("text", {}).get("body", ""),
        }
    except (KeyError, IndexError):
        return None


def _extract_twilio_message(payload: Dict[str, Any]) -> Optional[Dict[str, str]]:
    """Extract phone + text from Twilio webhook payload."""
    if "From" in payload and "Body" in payload:
        return {
            "from": payload["From"].replace("whatsapp:", ""),
            "text": payload["Body"],
        }
    return None


@router.post("/meta")
async def meta_webhook(payload: Dict[str, Any]) -> dict:
    """Handle inbound webhooks from Meta."""
    message = _extract_meta_message(payload)
    if not message:
        raise HTTPException(status_code=400, detail="Invalid webhook payload")
    return await _handle_inbound_message(message)


@router.post("/twilio")
async def twilio_webhook(payload: Dict[str, Any]) -> dict:
    """Handle inbound webhooks from Twilio."""
    message = _extract_twilio_message(payload)
    if not message:
        raise HTTPException(status_code=400, detail="Invalid webhook payload")
    return await _handle_inbound_message(message)


async def _handle_inbound_message(message: Dict[str, str]) -> dict:
    """Shared logic for inbound message processing."""
    classification = await ai_classifier.classify_lead(message["text"])
    contact = await airtable_service.find_contact_by_phone(message["from"])
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")

    await airtable_service.update_contact_reply(
        contact_id=contact["id"],
        reply_text=message["text"],
        classification=classification,
    )

    await airtable_service.log_activity(
        action="Reply Received",
        entity_type="Contact",
        entity_id=contact["id"],
        metadata={"classification": classification},
    )

    return {"success": True, "classification": classification}


