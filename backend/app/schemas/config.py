"""System config Pydantic schemas."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.config import ConfigScope


class SystemConfigBase(BaseModel):
    """Base system config schema."""

    model_config = ConfigDict(from_attributes=True)

    config_key: str = Field(..., min_length=1, max_length=100)
    scope: ConfigScope = ConfigScope.GLOBAL
    scope_id: str | None = Field(None, max_length=50)
    value: dict | list | str | int | float | bool | None = None
    value_type: str = Field(default="json", max_length=20)
    description: str | None = None
    is_sensitive: bool = False
    is_readonly: bool = False
    requires_restart: bool = False
    validation_schema: dict[str, Any] | None = None
    allowed_values: list[Any] | None = None
    min_value: float | None = None
    max_value: float | None = None


class SystemConfigCreate(SystemConfigBase):
    """Schema for creating a system config."""
    pass


class SystemConfigUpdate(BaseModel):
    """Schema for updating a system config."""

    model_config = ConfigDict(from_attributes=True)

    value: dict | list | str | int | float | bool | None = None
    description: str | None = None
    is_sensitive: bool | None = None
    is_readonly: bool | None = None
    requires_restart: bool | None = None
    validation_schema: dict[str, Any] | None = None
    allowed_values: list[Any] | None = None
    min_value: float | None = None
    max_value: float | None = None
    effective_at: datetime | None = None
    expires_at: datetime | None = None


class SystemConfigResponse(SystemConfigBase):
    """Schema for system config response."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    version: int
    previous_value: dict | list | str | int | float | bool | None
    changed_by: str | None
    change_reason: str | None
    created_at: datetime
    updated_at: datetime
    effective_at: datetime | None
    expires_at: datetime | None
