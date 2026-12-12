"""Configuration service for dynamic system settings."""

import logging
from datetime import datetime
from typing import Any
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.config import SystemConfig, ConfigScope, DEFAULT_SYSTEM_CONFIGS
from app.schemas.config import SystemConfigCreate, SystemConfigUpdate

logger = logging.getLogger(__name__)


class ConfigService:
    """Service for managing system configurations."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self._cache: dict[str, Any] = {}

    async def initialize_defaults(self) -> list[SystemConfig]:
        """Initialize default system configurations."""
        created = []
        for config_data in DEFAULT_SYSTEM_CONFIGS:
            existing = await self.get_config(config_data["config_key"], config_data["scope"])
            if not existing:
                config = SystemConfig(
                    config_key=config_data["config_key"],
                    scope=config_data["scope"],
                    scope_id=config_data.get("scope_id"),
                    value=config_data["value"],
                    value_type=config_data["value_type"],
                    description=config_data.get("description"),
                    min_value=config_data.get("min_value"),
                    max_value=config_data.get("max_value"),
                    allowed_values=config_data.get("allowed_values"),
                    effective_at=datetime.utcnow(),
                )
                self.session.add(config)
                created.append(config)

        await self.session.commit()
        for c in created:
            await self.session.refresh(c)
        return created

    async def get_config(
        self,
        key: str,
        scope: ConfigScope = ConfigScope.GLOBAL,
        scope_id: str | None = None,
    ) -> SystemConfig | None:
        """Get configuration value."""
        cache_key = f"{scope.value}:{scope_id or 'global'}:{key}"
        if cache_key in self._cache:
            return self._cache[cache_key]

        stmt = select(SystemConfig).where(
            and_(
                SystemConfig.config_key == key,
                SystemConfig.scope == scope,
                SystemConfig.scope_id == scope_id,
            )
        ).order_by(SystemConfig.version.desc()).limit(1)
        result = await self.session.execute(stmt)
        config = result.scalar_one_or_none()

        if config:
            self._cache[cache_key] = config
        return config

    async def get_config_value(
        self,
        key: str,
        default: Any = None,
        scope: ConfigScope = ConfigScope.GLOBAL,
        scope_id: str | None = None,
    ) -> Any:
        """Get configuration value with type conversion."""
        config = await self.get_config(key, scope, scope_id)
        if not config:
            return default

        # Convert based on value_type
        value = config.value
        if config.value_type == "int":
            return int(value)
        elif config.value_type == "float":
            return float(value)
        elif config.value_type == "bool":
            return bool(value)
        elif config.value_type == "string":
            return str(value)
        return value

    async def list_configs(
        self,
        scope: ConfigScope | None = None,
        scope_id: str | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[SystemConfig]:
        """List configurations."""
        stmt = select(SystemConfig).order_by(SystemConfig.config_key)
        if scope:
            stmt = stmt.where(SystemConfig.scope == scope)
        if scope_id:
            stmt = stmt.where(SystemConfig.scope_id == scope_id)
        stmt = stmt.offset(skip).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def create_config(self, data: SystemConfigCreate, changed_by: str | None = None) -> SystemConfig:
        """Create a new configuration."""
        # Check if exists
        existing = await self.get_config(data.config_key, data.scope, data.scope_id)
        if existing:
            raise ValueError(f"Config {data.config_key} already exists for scope {data.scope}")

        config = SystemConfig(
            config_key=data.config_key,
            scope=data.scope,
            scope_id=data.scope_id,
            value=data.value,
            value_type=data.value_type,
            description=data.description,
            is_sensitive=data.is_sensitive,
            is_readonly=data.is_readonly,
            requires_restart=data.requires_restart,
            validation_schema=data.validation_schema,
            allowed_values=data.allowed_values,
            min_value=data.min_value,
            max_value=data.max_value,
            changed_by=changed_by,
            effective_at=data.effective_at or datetime.utcnow(),
            expires_at=data.expires_at,
        )
        self.session.add(config)
        await self.session.commit()
        await self.session.refresh(config)

        # Invalidate cache
        self._invalidate_cache(config.config_key, config.scope, config.scope_id)
        return config

    async def update_config(
        self,
        key: str,
        data: SystemConfigUpdate,
        scope: ConfigScope = ConfigScope.GLOBAL,
        scope_id: str | None = None,
        changed_by: str | None = None,
        change_reason: str | None = None,
    ) -> SystemConfig | None:
        """Update configuration value."""
        config = await self.get_config(key, scope, scope_id)
        if not config:
            return None

        if config.is_readonly:
            raise ValueError(f"Config {key} is read-only")

        # Validate new value
        if data.value is not None:
            await self._validate_value(config, data.value)

        # Store previous value
        config.previous_value = config.value
        config.value = data.value
        config.version += 1
        config.changed_by = changed_by
        config.change_reason = change_reason

        # Update optional fields
        update_data = data.model_dump(exclude_unset=True, exclude={"value"})
        for field, value in update_data.items():
            if hasattr(config, field):
                setattr(config, field, value)

        config.updated_at = datetime.utcnow()
        await self.session.commit()
        await self.session.refresh(config)

        # Invalidate cache
        self._invalidate_cache(key, scope, scope_id)
        return config

    async def _validate_value(self, config: SystemConfig, value: Any) -> None:
        """Validate configuration value."""
        # Type validation
        if config.value_type == "int":
            if not isinstance(value, int):
                try:
                    value = int(value)
                except (ValueError, TypeError):
                    raise ValueError(f"Config {config.config_key} requires integer value")
        elif config.value_type == "float":
            if not isinstance(value, (int, float)):
                try:
                    value = float(value)
                except (ValueError, TypeError):
                    raise ValueError(f"Config {config.config_key} requires numeric value")
        elif config.value_type == "bool":
            if not isinstance(value, bool):
                raise ValueError(f"Config {config.config_key} requires boolean value")

        # Range validation
        if config.min_value is not None and isinstance(value, (int, float)):
            if value < config.min_value:
                raise ValueError(f"Config {config.config_key} value {value} below minimum {config.min_value}")
        if config.max_value is not None and isinstance(value, (int, float)):
            if value > config.max_value:
                raise ValueError(f"Config {config.config_key} value {value} above maximum {config.max_value}")

        # Allowed values validation
        if config.allowed_values is not None:
            if value not in config.allowed_values:
                raise ValueError(f"Config {config.config_key} value must be one of {config.allowed_values}")

    async def delete_config(
        self,
        key: str,
        scope: ConfigScope = ConfigScope.GLOBAL,
        scope_id: str | None = None,
    ) -> bool:
        """Delete configuration (soft delete by marking readonly)."""
        config = await self.get_config(key, scope, scope_id)
        if not config:
            return False

        if config.is_readonly:
            raise ValueError("Cannot delete read-only config")

        await self.session.delete(config)
        await self.session.commit()
        self._invalidate_cache(key, scope, scope_id)
        return True

    def _invalidate_cache(self, key: str, scope: ConfigScope, scope_id: str | None) -> None:
        """Invalidate cache for a config key."""
        cache_key = f"{scope.value}:{scope_id or 'global'}:{key}"
        self._cache.pop(cache_key, None)

    def clear_cache(self) -> None:
        """Clear all cache."""
        self._cache.clear()

    # Convenience methods for common configs
    async def get_trading_costs(self) -> dict[str, float]:
        """Get all trading cost parameters."""
        keys = [
            "brokerage_rate", "brokerage_min", "stt_delivery_rate", "stt_intraday_rate",
            "exchange_charge_rate", "sebi_fee_rate", "stamp_duty_buy_rate",
            "gst_rate", "dp_charges_sell",
        ]
        return {key: await self.get_config_value(key) for key in keys}

    async def get_risk_limits(self) -> dict[str, float]:
        """Get all risk limit parameters."""
        keys = [
            "max_portfolio_var_95", "max_position_size_pct", "max_sector_exposure_pct",
            "max_leverage",
        ]
        return {key: await self.get_config_value(key) for key in keys}

    async def get_agent_performance_config(self) -> dict[str, Any]:
        """Get agent performance configuration."""
        keys = [
            "performance_review_interval_days", "min_performance_score",
            "probation_threshold_score", "termination_threshold_score",
            "consecutive_losses_limit", "performance_pressure_enabled",
        ]
        return {key: await self.get_config_value(key) for key in keys}

    async def get_voting_config(self) -> dict[str, float]:
        """Get voting configuration."""
        keys = ["voting_threshold", "veto_override_threshold"]
        return {key: await self.get_config_value(key) for key in keys}

    async def get_market_hours(self) -> dict[str, str]:
        """Get market hours configuration."""
        keys = [
            "market_pre_open_start", "market_open", "market_close",
            "market_post_close", "timezone",
        ]
        return {key: await self.get_config_value(key) for key in keys}

    async def get_data_provider_config(self) -> dict[str, Any]:
        """Get data provider configuration."""
        keys = [
            "primary_data_provider", "quote_frequency_seconds",
            "cache_duration_seconds", "rate_limit_requests_per_second",
            "rate_limit_burst",
        ]
        return {key: await self.get_config_value(key) for key in keys}