"""
Knowledge Service Package.

Provides data-driven clinical knowledge abstraction layer
with RxNorm normalization and external API integration.
"""
from .service import KnowledgeService
from .rxnorm_client import RxNormClient

__all__ = ["KnowledgeService", "RxNormClient"]
