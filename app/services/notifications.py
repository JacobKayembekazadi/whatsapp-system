"""Notification service placeholder."""
from __future__ import annotations


class NotificationService:
    """Placeholder for agent notification logic (email/SMS/etc.)."""

    async def notify_agent(self, agent_id: str, message: str) -> None:
        """Send notification to an agent."""
        raise NotImplementedError("Notification service not implemented yet")


