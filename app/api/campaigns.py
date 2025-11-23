"""Campaign ingestion endpoints."""
from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.airtable import AirtableService
from app.utils.validators import validate_and_normalize_phone

router = APIRouter(prefix="/api/campaigns", tags=["campaigns"])

airtable_service = AirtableService()


class ContactIngest(BaseModel):
    first_name: str = Field(..., description="Prospect first name")
    surname: str = Field(..., description="Prospect surname")
    phone: str = Field(..., description="Prospect phone number in any format")
    notes: Optional[str] = Field(None, description="Internal notes")


class CampaignIngestRequest(BaseModel):
    user_id: str
    campaign_name: str
    script_id: str
    contacts: List[ContactIngest]


@router.post("/ingest")
async def ingest_campaign(payload: CampaignIngestRequest) -> dict:
    """Create a campaign plus related contacts."""
    if not payload.contacts:
        raise HTTPException(status_code=400, detail="At least one contact is required")

    normalized_contacts = []
    rejected_contacts = []

    for contact in payload.contacts:
        is_valid, normalized_phone = validate_and_normalize_phone(contact.phone)
        if not is_valid or not normalized_phone:
            rejected_contacts.append(
                {
                    "contact": contact.dict(),
                    "reason": "Invalid phone number",
                }
            )
            continue

        normalized_contacts.append(
            {
                "fields": {
                    "campaign_id": payload.campaign_name,
                    "first_name": contact.first_name,
                    "surname": contact.surname,
                    "phone": normalized_phone,
                    "notes": contact.notes or "",
                }
            }
        )

    if not normalized_contacts:
        raise HTTPException(status_code=400, detail="All contacts failed validation")

    try:
        campaign = await airtable_service.create_campaign(
            user_id=payload.user_id,
            campaign_name=payload.campaign_name,
            script_id=payload.script_id,
        )
        # Update campaign_id field with actual Airtable record id
        for contact in normalized_contacts:
            contact["fields"]["campaign_id"] = campaign["id"]

        contacts = await airtable_service.bulk_create_contacts(normalized_contacts)
        await airtable_service.log_activity(
            action="Campaign Created",
            entity_type="Campaign",
            entity_id=campaign["id"],
            metadata={"contacts_created": len(contacts)},
        )

        return {
            "campaign_id": campaign["id"],
            "contacts_created": len(contacts),
            "contacts_rejected": rejected_contacts,
        }
    except Exception as exc:  # pragma: no cover - surfaces upstream errors
        raise HTTPException(status_code=500, detail=str(exc)) from exc


