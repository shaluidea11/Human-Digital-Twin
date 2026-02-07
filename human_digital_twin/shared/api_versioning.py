"""
API Versioning and Deprecation.

Startup-grade API management with clear versioning.
"""
from fastapi import APIRouter, Request, Response
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from functools import wraps
import warnings


# Current API version
CURRENT_VERSION = "v1"
SUPPORTED_VERSIONS = ["v1"]
DEPRECATED_VERSIONS: Dict[str, str] = {}  # version -> sunset date

# Version changelog for investors
VERSION_CHANGELOG = {
    "v1": {
        "release_date": "2026-02-07",
        "status": "current",
        "highlights": [
            "Initial API release",
            "Biological simulation engine",
            "Multi-audience narratives",
            "Predictive UI endpoints",
            "Feature flag system"
        ]
    }
}


class APIVersionManager:
    """
    Manages API versioning and deprecation.
    
    Demonstrates enterprise-grade API lifecycle management.
    """
    
    def __init__(self):
        self.current = CURRENT_VERSION
        self.supported = SUPPORTED_VERSIONS
        self.deprecated = DEPRECATED_VERSIONS
        self.changelog = VERSION_CHANGELOG
    
    def get_version_info(self) -> Dict[str, Any]:
        """Get API version information."""
        return {
            "current_version": self.current,
            "supported_versions": self.supported,
            "deprecated_versions": self.deprecated,
            "changelog": self.changelog
        }
    
    def is_version_supported(self, version: str) -> bool:
        """Check if version is supported."""
        return version in self.supported
    
    def is_version_deprecated(self, version: str) -> bool:
        """Check if version is deprecated."""
        return version in self.deprecated
    
    def get_sunset_date(self, version: str) -> Optional[str]:
        """Get sunset date for deprecated version."""
        return self.deprecated.get(version)
    
    def add_deprecation_headers(self, response: Response, version: str):
        """Add deprecation headers to response."""
        if self.is_version_deprecated(version):
            sunset = self.get_sunset_date(version)
            response.headers["Deprecation"] = "true"
            response.headers["Sunset"] = sunset or "TBD"
            response.headers["Link"] = f'</api/{self.current}>; rel="successor-version"'


# Router for version info
router = APIRouter(prefix="/version", tags=["API Version"])
version_manager = APIVersionManager()


@router.get("/")
async def get_version() -> Dict[str, Any]:
    """Get current API version and changelog."""
    return version_manager.get_version_info()


@router.get("/health")
async def version_health() -> Dict[str, Any]:
    """API version health check."""
    return {
        "status": "healthy",
        "version": CURRENT_VERSION,
        "timestamp": datetime.utcnow().isoformat(),
        "uptime_target": "99.9%"
    }
