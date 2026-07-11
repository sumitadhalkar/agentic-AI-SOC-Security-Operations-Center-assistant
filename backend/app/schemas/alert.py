"""
File: app/schemas/alert.py
Purpose: Pydantic models for alert ingestion and API responses. AlertIngest
is the untrusted-input boundary - every field here is treated as
attacker-controllable text and passed through the prompt-injection guard
before ever reaching an LLM.
"""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.models.alert import AlertSeverity, AlertStatus


class AlertIngest(BaseModel):
    external_id: str = Field(min_length=1, max_length=255)
    source: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=500)
    description: str = Field(default="", max_length=10_000)
    severity: AlertSeverity = AlertSeverity.MEDIUM
    raw_payload: dict = Field(default_factory=dict)
    entity_ip: str = Field(default="", max_length=64)
    entity_user: str = Field(default="", max_length=255)
    entity_host: str = Field(default="", max_length=255)


class AlertRead(BaseModel):
    id: int
    external_id: str
    source: str
    title: str
    description: str
    severity: AlertSeverity
    status: AlertStatus
    entity_ip: str
    entity_user: str
    entity_host: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
