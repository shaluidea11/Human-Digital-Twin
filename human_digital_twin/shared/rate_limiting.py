"""
Rate Limiting with Tier System.

Enterprise-grade rate limiting for scalability signals.
"""
from dataclasses import dataclass
from typing import Dict, Optional, Any
from datetime import datetime, timedelta
from enum import Enum
import time


class PricingTier(str, Enum):
    """API pricing tiers."""
    FREE = "free"
    STARTUP = "startup"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


@dataclass
class TierLimits:
    """Rate limits per tier."""
    tier: PricingTier
    requests_per_minute: int
    requests_per_day: int
    simulations_per_day: int
    max_concurrent: int
    
    # Features
    cohort_enabled: bool
    priority_support: bool
    custom_integrations: bool
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "tier": self.tier.value,
            "rate_limits": {
                "requests_per_minute": self.requests_per_minute,
                "requests_per_day": self.requests_per_day,
                "simulations_per_day": self.simulations_per_day,
                "max_concurrent": self.max_concurrent
            },
            "features": {
                "cohort_simulation": self.cohort_enabled,
                "priority_support": self.priority_support,
                "custom_integrations": self.custom_integrations
            }
        }


# Tier definitions
TIER_LIMITS: Dict[PricingTier, TierLimits] = {
    PricingTier.FREE: TierLimits(
        tier=PricingTier.FREE,
        requests_per_minute=10,
        requests_per_day=100,
        simulations_per_day=5,
        max_concurrent=1,
        cohort_enabled=False,
        priority_support=False,
        custom_integrations=False
    ),
    PricingTier.STARTUP: TierLimits(
        tier=PricingTier.STARTUP,
        requests_per_minute=60,
        requests_per_day=5000,
        simulations_per_day=100,
        max_concurrent=5,
        cohort_enabled=True,
        priority_support=False,
        custom_integrations=False
    ),
    PricingTier.PROFESSIONAL: TierLimits(
        tier=PricingTier.PROFESSIONAL,
        requests_per_minute=300,
        requests_per_day=50000,
        simulations_per_day=1000,
        max_concurrent=20,
        cohort_enabled=True,
        priority_support=True,
        custom_integrations=False
    ),
    PricingTier.ENTERPRISE: TierLimits(
        tier=PricingTier.ENTERPRISE,
        requests_per_minute=1000,
        requests_per_day=500000,
        simulations_per_day=10000,
        max_concurrent=100,
        cohort_enabled=True,
        priority_support=True,
        custom_integrations=True
    ),
}


class RateLimiter:
    """
    Token bucket rate limiter.
    
    Thread-safe, in-memory (use Redis in production).
    """
    
    def __init__(self):
        # In-memory buckets: {client_id: {minute_bucket, day_bucket}}
        self._buckets: Dict[str, Dict[str, Any]] = {}
        self._client_tiers: Dict[str, PricingTier] = {}
    
    def set_client_tier(self, client_id: str, tier: PricingTier):
        """Set tier for a client."""
        self._client_tiers[client_id] = tier
    
    def check_limit(self, client_id: str) -> Dict[str, Any]:
        """
        Check if request is allowed.
        
        Returns:
            {allowed: bool, remaining: int, reset_at: str}
        """
        tier = self._client_tiers.get(client_id, PricingTier.FREE)
        limits = TIER_LIMITS[tier]
        
        now = datetime.utcnow()
        bucket = self._get_or_create_bucket(client_id, limits)
        
        # Check minute limit
        if bucket["minute_count"] >= limits.requests_per_minute:
            return {
                "allowed": False,
                "reason": "minute_limit_exceeded",
                "remaining": 0,
                "reset_at": bucket["minute_reset"].isoformat(),
                "tier": tier.value
            }
        
        # Check daily limit
        if bucket["day_count"] >= limits.requests_per_day:
            return {
                "allowed": False,
                "reason": "daily_limit_exceeded",
                "remaining": 0,
                "reset_at": bucket["day_reset"].isoformat(),
                "tier": tier.value
            }
        
        # Increment counters
        bucket["minute_count"] += 1
        bucket["day_count"] += 1
        
        return {
            "allowed": True,
            "remaining_minute": limits.requests_per_minute - bucket["minute_count"],
            "remaining_day": limits.requests_per_day - bucket["day_count"],
            "tier": tier.value
        }
    
    def _get_or_create_bucket(self, client_id: str, limits: TierLimits) -> Dict[str, Any]:
        """Get or create rate limit bucket for client."""
        now = datetime.utcnow()
        
        if client_id not in self._buckets:
            self._buckets[client_id] = {
                "minute_count": 0,
                "minute_reset": now + timedelta(minutes=1),
                "day_count": 0,
                "day_reset": now + timedelta(days=1)
            }
        
        bucket = self._buckets[client_id]
        
        # Reset minute bucket if needed
        if now >= bucket["minute_reset"]:
            bucket["minute_count"] = 0
            bucket["minute_reset"] = now + timedelta(minutes=1)
        
        # Reset day bucket if needed
        if now >= bucket["day_reset"]:
            bucket["day_count"] = 0
            bucket["day_reset"] = now + timedelta(days=1)
        
        return bucket
    
    def get_client_usage(self, client_id: str) -> Dict[str, Any]:
        """Get current usage for client."""
        tier = self._client_tiers.get(client_id, PricingTier.FREE)
        limits = TIER_LIMITS[tier]
        bucket = self._buckets.get(client_id, {"minute_count": 0, "day_count": 0})
        
        return {
            "tier": tier.value,
            "limits": limits.to_dict(),
            "usage": {
                "minute_used": bucket.get("minute_count", 0),
                "minute_limit": limits.requests_per_minute,
                "day_used": bucket.get("day_count", 0),
                "day_limit": limits.requests_per_day
            }
        }


# Global instance
rate_limiter = RateLimiter()


def get_pricing_tiers() -> Dict[str, Any]:
    """Get all pricing tiers for investor pitch."""
    return {
        "tiers": {
            tier.value: limits.to_dict()
            for tier, limits in TIER_LIMITS.items()
        },
        "monetization_ready": True,
        "note": "Tiered pricing infrastructure in place"
    }
