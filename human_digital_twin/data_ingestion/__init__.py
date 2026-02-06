"""Data Ingestion Module - ETL and FHIR integration."""
from . import schemas
from . import crud
from .fhir_adapter import FHIRAdapter

__all__ = ["schemas", "crud", "FHIRAdapter"]
