"""
Compliance Middleware - FastAPI middleware for audit logging and safety enforcement.

Provides:
- Request/response audit logging
- Safety disclaimer injection
- Self-prescription tracking
- Rate limiting for simulations
"""
from datetime import datetime
from typing import Callable, Dict, Any, Optional, List
from uuid import uuid4
import time
import json
import asyncio

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from human_digital_twin.shared.audit_logger import (
    AuditLogger, AuditEvent, AuditEventType, AuditSeverity,
    get_audit_logger, ConsentStatus,
)
from human_digital_twin.shared.safety_guardrails import (
    SafetyGuardrails, DisclaimerType, SelfPrescriptionFlag,
    DataCompleteness, DISCLAIMERS,
)


# =============================================================================
# Compliance Middleware
# =============================================================================

class ComplianceMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware for compliance and audit logging.
    
    Features:
    - Logs all API requests to audit trail
    - Injects safety disclaimers into responses
    - Tracks self-prescription scenarios
    - Enforces rate limits on simulations
    """
    
    def __init__(
        self,
        app: ASGIApp,
        audit_logger: Optional[AuditLogger] = None,
        inject_disclaimers: bool = True,
        track_self_prescription: bool = True,
        simulation_rate_limit: int = 10,  # per minute
    ):
        super().__init__(app)
        self.audit_logger = audit_logger or get_audit_logger()
        self.guardrails = SafetyGuardrails()
        self.inject_disclaimers = inject_disclaimers
        self.track_self_prescription = track_self_prescription
        self.simulation_rate_limit = simulation_rate_limit
        
        # Rate limiting state
        self._simulation_requests: Dict[str, List[float]] = {}
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request through compliance checks."""
        start_time = time.time()
        
        # Generate request ID
        request_id = str(uuid4())
        request.state.request_id = request_id
        
        # Extract context
        patient_id = self._extract_patient_id(request)
        user_id = request.headers.get("X-User-ID")
        session_id = request.headers.get("X-Session-ID")
        
        # Check rate limits for simulation endpoints
        if self._is_simulation_endpoint(request.url.path):
            if not await self._check_rate_limit(user_id or request.client.host):
                return JSONResponse(
                    status_code=429,
                    content={
                        "error": "Rate limit exceeded",
                        "message": "Too many simulation requests. Please wait before trying again.",
                        "retry_after_seconds": 60,
                    }
                )
        
        try:
            # Process request
            response = await call_next(request)
            
            # Log successful request
            await self._log_request(
                request=request,
                response=response,
                request_id=request_id,
                patient_id=patient_id,
                user_id=user_id,
                duration_ms=(time.time() - start_time) * 1000,
            )
            
            # Inject disclaimers if applicable
            if self.inject_disclaimers and self._should_inject_disclaimer(request, response):
                response = await self._inject_disclaimer_to_response(request, response)
            
            return response
            
        except Exception as e:
            # Log error
            await self._log_error(
                request=request,
                error=str(e),
                request_id=request_id,
                patient_id=patient_id,
                user_id=user_id,
            )
            raise
    
    # -------------------------------------------------------------------------
    # Helper Methods
    # -------------------------------------------------------------------------
    
    def _extract_patient_id(self, request: Request) -> Optional[str]:
        """Extract patient ID from request path or query."""
        # Check path parameters
        path_parts = request.url.path.split("/")
        for i, part in enumerate(path_parts):
            if part in ("patients", "twin", "patient") and i + 1 < len(path_parts):
                return path_parts[i + 1]
        
        # Check query parameters
        if "patient_id" in request.query_params:
            return request.query_params["patient_id"]
        
        return None
    
    def _is_simulation_endpoint(self, path: str) -> bool:
        """Check if this is a simulation endpoint."""
        simulation_paths = [
            "/what-if",
            "/simulate",
            "/simulation",
        ]
        return any(p in path for p in simulation_paths)
    
    async def _check_rate_limit(self, identifier: str) -> bool:
        """Check if request is within rate limit."""
        now = time.time()
        window_start = now - 60  # 1 minute window
        
        # Get requests in window
        if identifier not in self._simulation_requests:
            self._simulation_requests[identifier] = []
        
        # Clean old entries
        self._simulation_requests[identifier] = [
            t for t in self._simulation_requests[identifier]
            if t > window_start
        ]
        
        # Check limit
        if len(self._simulation_requests[identifier]) >= self.simulation_rate_limit:
            return False
        
        # Record request
        self._simulation_requests[identifier].append(now)
        return True
    
    def _should_inject_disclaimer(self, request: Request, response: Response) -> bool:
        """Determine if disclaimer should be injected."""
        # Only inject for JSON responses
        content_type = response.headers.get("content-type", "")
        if "application/json" not in content_type:
            return False
        
        # Inject for specific paths
        disclaimer_paths = [
            "/risk",
            "/what-if",
            "/simulation",
            "/twin",
            "/recommendation",
            "/prediction",
            "/living-ui",
        ]
        return any(p in request.url.path for p in disclaimer_paths)
    
    async def _inject_disclaimer_to_response(
        self,
        request: Request,
        response: Response
    ) -> Response:
        """Inject disclaimer into JSON response."""
        # Read response body
        body = b""
        async for chunk in response.body_iterator:
            body += chunk
        
        try:
            data = json.loads(body)
            
            # Determine disclaimer types needed
            disclaimer_types = [DisclaimerType.GENERAL]
            
            if "/simulation" in request.url.path or "/what-if" in request.url.path:
                disclaimer_types.append(DisclaimerType.SIMULATION)
            
            if "/risk" in request.url.path:
                disclaimer_types.append(DisclaimerType.RISK_PREDICTION)
            
            # Check for self-prescription flag in response
            if isinstance(data, dict):
                sp_flag = data.get("safety_metadata", {}).get("self_prescription_flag")
                if sp_flag and sp_flag != "none":
                    disclaimer_types.insert(0, DisclaimerType.SELF_PRESCRIPTION)
            
            # Add disclaimers to response
            disclaimers = [DISCLAIMERS[dt] for dt in disclaimer_types]
            
            if isinstance(data, dict):
                if "disclaimers" not in data:
                    data["disclaimers"] = []
                data["disclaimers"].extend(disclaimers)
                # Remove duplicates while preserving order
                data["disclaimers"] = list(dict.fromkeys(data["disclaimers"]))
            
            # Create new response
            new_body = json.dumps(data).encode()
            return Response(
                content=new_body,
                status_code=response.status_code,
                headers=dict(response.headers),
                media_type="application/json",
            )
            
        except json.JSONDecodeError:
            # Return original response if not valid JSON
            return Response(
                content=body,
                status_code=response.status_code,
                headers=dict(response.headers),
                media_type=response.media_type,
            )
    
    async def _log_request(
        self,
        request: Request,
        response: Response,
        request_id: str,
        patient_id: Optional[str],
        user_id: Optional[str],
        duration_ms: float,
    ):
        """Log API request to audit trail."""
        event = AuditEvent(
            event_id=request_id,
            event_type=AuditEventType.API_REQUEST,
            patient_id=patient_id,
            user_id=user_id,
            action=f"{request.method} {request.url.path}",
            resource="api",
            details={
                "method": request.method,
                "path": request.url.path,
                "query": str(request.query_params),
                "status_code": response.status_code,
                "duration_ms": round(duration_ms, 2),
                "user_agent": request.headers.get("user-agent", ""),
            },
            source_component="compliance_middleware",
        )
        await self.audit_logger.log(event)
    
    async def _log_error(
        self,
        request: Request,
        error: str,
        request_id: str,
        patient_id: Optional[str],
        user_id: Optional[str],
    ):
        """Log API error to audit trail."""
        event = AuditEvent(
            event_id=request_id,
            event_type=AuditEventType.API_REQUEST,
            severity=AuditSeverity.WARNING,
            patient_id=patient_id,
            user_id=user_id,
            action=f"{request.method} {request.url.path} - ERROR",
            resource="api",
            details={
                "method": request.method,
                "path": request.url.path,
                "error": error,
            },
            source_component="compliance_middleware",
        )
        await self.audit_logger.log(event)


# =============================================================================
# Response Wrapper for Safety Metadata
# =============================================================================

class SafeJSONResponse(JSONResponse):
    """
    JSON response with safety metadata automatically injected.
    
    Ensures all responses include:
    - Disclaimers
    - Self-prescription flags
    - Data completeness indicator
    """
    
    def __init__(
        self,
        content: Any,
        status_code: int = 200,
        headers: Optional[Dict[str, str]] = None,
        media_type: Optional[str] = None,
        # Safety options
        disclaimers: Optional[List[DisclaimerType]] = None,
        self_prescription_flag: SelfPrescriptionFlag = SelfPrescriptionFlag.NONE,
        data_completeness: DataCompleteness = DataCompleteness.COMPLETE,
        uncertainty_message: str = "",
    ):
        guardrails = SafetyGuardrails()
        
        # Build safety metadata
        safety_metadata = {
            "self_prescription_flag": self_prescription_flag.value,
            "data_completeness": data_completeness.value,
            "uncertainty_message": uncertainty_message,
        }
        
        # Get self-prescription warning if applicable
        if self_prescription_flag != SelfPrescriptionFlag.NONE:
            sp_warning = guardrails.get_self_prescription_warning(self_prescription_flag)
            safety_metadata["self_prescription_warning"] = sp_warning
        
        # Build disclaimers
        disclaimer_texts = []
        if disclaimers:
            disclaimer_texts = [DISCLAIMERS[dt] for dt in disclaimers]
        else:
            # Default disclaimers
            disclaimer_texts = [DISCLAIMERS[DisclaimerType.GENERAL]]
            if self_prescription_flag != SelfPrescriptionFlag.NONE:
                disclaimer_texts.insert(0, DISCLAIMERS[DisclaimerType.SELF_PRESCRIPTION])
        
        # Wrap content with safety metadata
        if isinstance(content, dict):
            content["safety_metadata"] = safety_metadata
            content["disclaimers"] = disclaimer_texts
        else:
            content = {
                "data": content,
                "safety_metadata": safety_metadata,
                "disclaimers": disclaimer_texts,
            }
        
        super().__init__(
            content=content,
            status_code=status_code,
            headers=headers,
            media_type=media_type,
        )


# =============================================================================
# Utility Functions
# =============================================================================

def setup_compliance_middleware(
    app,
    audit_logger: Optional[AuditLogger] = None,
    inject_disclaimers: bool = True,
    simulation_rate_limit: int = 10,
):
    """
    Add compliance middleware to FastAPI app.
    
    Usage:
        from human_digital_twin.orchestration_api.compliance_middleware import setup_compliance_middleware
        setup_compliance_middleware(app)
    """
    app.add_middleware(
        ComplianceMiddleware,
        audit_logger=audit_logger,
        inject_disclaimers=inject_disclaimers,
        simulation_rate_limit=simulation_rate_limit,
    )
