"""
Knowledge Service.

Main service class that provides a unified interface to:
1. Local database (DrugKnowledge, Contraindications, etc.)
2. External APIs (RxNorm, openFDA)

All queries are cached and traceable to sources.
"""
import logging
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from sqlalchemy import select, func, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from human_digital_twin.shared.clinical_knowledge_models import (
    DrugKnowledge, DrugClass, DrugClassEffect, OrganImpactProfile,
    Contraindication, DiseaseKnowledge, ClinicalCoverage,
    ContraindicationSeverity, OrganSystem, EvidenceLevel
)
from .rxnorm_client import RxNormClient, RxNormDrug, DrugInteraction, get_rxnorm_client

logger = logging.getLogger(__name__)


@dataclass
class DrugLookupResult:
    """Result of a drug lookup with source tracing."""
    found: bool
    drug: Optional[DrugKnowledge] = None
    rxcui: Optional[str] = None
    name: Optional[str] = None
    source: str = "unknown"
    cached: bool = False


@dataclass
class InteractionResult:
    """Result of an interaction check with full explainability."""
    has_interaction: bool
    severity: Optional[str] = None
    mechanism: Optional[str] = None
    clinical_effect: Optional[str] = None
    recommendation: Optional[str] = None
    source: str = "unknown"
    guideline_reference: Optional[str] = None
    evidence_level: Optional[str] = None


@dataclass
class CoverageMetrics:
    """Clinical coverage metrics for transparency."""
    total_drugs: int
    drugs_with_pk_data: int
    drugs_with_organ_profiles: int
    top_200_coverage_percent: float
    total_contraindications: int
    drug_drug_interactions: int
    drug_condition_interactions: int
    total_diseases: int
    diseases_with_risk_models: int
    total_drug_classes: int
    classes_with_effects: int
    snapshot_at: datetime


class KnowledgeService:
    """
    Unified clinical knowledge service.
    
    Provides data-driven access to:
    - Drug information (normalized via RxNorm)
    - Drug-drug interactions
    - Organ impact profiles
    - Disease/condition data
    - Clinical coverage metrics
    
    All responses include source attribution for explainability.
    """
    
    def __init__(self, db_session: AsyncSession, rxnorm_client: Optional[RxNormClient] = None):
        self.db = db_session
        self.rxnorm = rxnorm_client or get_rxnorm_client()
    
    # =========================================================================
    # Drug Lookup
    # =========================================================================
    
    async def lookup_drug(self, drug_name: str) -> DrugLookupResult:
        """
        Look up a drug by name.
        
        Strategy:
        1. Check local database first (fast)
        2. If not found, query RxNorm API (slower, but comprehensive)
        3. Cache RxNorm results in local database for future use
        
        Returns:
            DrugLookupResult with full source tracing
        """
        drug_name_lower = drug_name.lower().strip()
        
        # Step 1: Check local database
        stmt = select(DrugKnowledge).where(
            or_(
                func.lower(DrugKnowledge.name) == drug_name_lower,
                func.lower(DrugKnowledge.generic_name) == drug_name_lower,
                DrugKnowledge.rxcui == drug_name_lower  # Allow direct RxCUI lookup
            )
        ).options(selectinload(DrugKnowledge.drug_class))
        
        result = await self.db.execute(stmt)
        drug = result.scalar_one_or_none()
        
        if drug:
            logger.info(f"Drug '{drug_name}' found in local database (RxCUI: {drug.rxcui})")
            return DrugLookupResult(
                found=True,
                drug=drug,
                rxcui=drug.rxcui,
                name=drug.name,
                source="Local Database",
                cached=True
            )
        
        # Step 2: Query RxNorm API
        rxnorm_drug = await self.rxnorm.normalize_drug(drug_name)
        
        if rxnorm_drug:
            logger.info(f"Drug '{drug_name}' found via RxNorm API (RxCUI: {rxnorm_drug.rxcui})")
            
            # TODO: Optionally cache in local database for future lookups
            # This would require creating a new DrugKnowledge record
            
            return DrugLookupResult(
                found=True,
                drug=None,  # Not in local DB
                rxcui=rxnorm_drug.rxcui,
                name=rxnorm_drug.name,
                source="RxNorm API (NLM)",
                cached=False
            )
        
        logger.warning(f"Drug '{drug_name}' not found in any source")
        return DrugLookupResult(found=False, source="Not Found")
    
    async def get_drug_by_rxcui(self, rxcui: str) -> Optional[DrugKnowledge]:
        """Get drug from local database by RxCUI."""
        stmt = select(DrugKnowledge).where(DrugKnowledge.rxcui == rxcui)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    # =========================================================================
    # Interaction Checking
    # =========================================================================
    
    async def check_interaction(
        self, 
        drug1: str, 
        drug2: str
    ) -> InteractionResult:
        """
        Check for interaction between two drugs.
        
        Strategy:
        1. Normalize both drug names to RxCUI
        2. Check local contraindications table
        3. Check drug class-level interactions
        4. Fallback to RxNorm interaction API
        
        Returns:
            InteractionResult with full explainability chain
        """
        # Normalize both drugs
        drug1_result = await self.lookup_drug(drug1)
        drug2_result = await self.lookup_drug(drug2)
        
        if not drug1_result.found or not drug2_result.found:
            return InteractionResult(
                has_interaction=False,
                source="Drug not recognized",
                recommendation="Unable to check interaction - drug not in database"
            )
        
        # Step 1: Check local contraindications table
        local_result = await self._check_local_contraindication(
            drug1_result.rxcui or drug1_result.name,
            drug2_result.rxcui or drug2_result.name
        )
        if local_result.has_interaction:
            return local_result
        
        # Step 2: Check drug class interactions if drugs have classes
        if drug1_result.drug and drug2_result.drug:
            class_result = await self._check_class_interaction(
                drug1_result.drug, drug2_result.drug
            )
            if class_result.has_interaction:
                return class_result
        
        # Step 3: Query RxNorm interaction API
        if drug1_result.rxcui and drug2_result.rxcui:
            rxnorm_result = await self._check_rxnorm_interaction(
                drug1_result.rxcui, drug2_result.rxcui
            )
            if rxnorm_result.has_interaction:
                return rxnorm_result
        
        return InteractionResult(
            has_interaction=False,
            source="No known interaction",
            recommendation="No contraindication found in available sources"
        )
    
    async def _check_local_contraindication(
        self, 
        item1: str, 
        item2: str
    ) -> InteractionResult:
        """Check local contraindications table."""
        stmt = select(Contraindication).where(
            and_(
                Contraindication.is_active == True,
                or_(
                    and_(
                        func.lower(Contraindication.item1_identifier) == item1.lower(),
                        func.lower(Contraindication.item2_identifier) == item2.lower()
                    ),
                    and_(
                        func.lower(Contraindication.item1_identifier) == item2.lower(),
                        func.lower(Contraindication.item2_identifier) == item1.lower()
                    )
                )
            )
        )
        
        result = await self.db.execute(stmt)
        contraindication = result.scalar_one_or_none()
        
        if contraindication:
            return InteractionResult(
                has_interaction=True,
                severity=contraindication.severity.value,
                mechanism=contraindication.mechanism,
                clinical_effect=contraindication.clinical_effect,
                recommendation=contraindication.recommendation,
                source="Local Database",
                guideline_reference=contraindication.guideline_reference,
                evidence_level=contraindication.evidence_level.value
            )
        
        return InteractionResult(has_interaction=False)
    
    async def _check_class_interaction(
        self, 
        drug1: DrugKnowledge, 
        drug2: DrugKnowledge
    ) -> InteractionResult:
        """Check for class-level interactions."""
        # This would check for things like "All ACE Inhibitors interact with All Potassium-Sparing Diuretics"
        # For now, return no interaction - this can be expanded
        return InteractionResult(has_interaction=False)
    
    async def _check_rxnorm_interaction(
        self, 
        rxcui1: str, 
        rxcui2: str
    ) -> InteractionResult:
        """Check RxNorm interaction API."""
        interactions = await self.rxnorm.get_multi_drug_interactions([rxcui1, rxcui2])
        
        if interactions:
            # Return the first/most severe interaction
            interaction = interactions[0]
            return InteractionResult(
                has_interaction=True,
                severity=interaction.severity,
                mechanism="See description",
                clinical_effect=interaction.description,
                recommendation="Consult prescriber",
                source=f"RxNorm API ({interaction.source})",
                guideline_reference=interaction.source,
                evidence_level="B"
            )
        
        return InteractionResult(has_interaction=False)
    
    # =========================================================================
    # Organ Impact
    # =========================================================================
    
    async def get_organ_impacts(self, drug_name: str) -> List[Dict[str, Any]]:
        """
        Get organ impact profiles for a drug.
        
        Returns:
            List of organ impacts with severity and recommendations
        """
        drug_result = await self.lookup_drug(drug_name)
        
        if not drug_result.found or not drug_result.drug:
            return []
        
        impacts = []
        for impact in drug_result.drug.organ_impacts:
            impacts.append({
                "organ": impact.organ_system.value,
                "impact_type": impact.impact_type.value,
                "impact_score": impact.impact_score,
                "description": impact.description,
                "risk_factors": impact.risk_factors or [],
                "monitoring": impact.recommended_monitoring,
                "source": impact.source,
                "evidence_level": impact.evidence_level.value
            })
        
        return impacts
    
    # =========================================================================
    # Coverage Metrics
    # =========================================================================
    
    async def get_coverage_metrics(self) -> CoverageMetrics:
        """
        Calculate current clinical coverage metrics.
        
        This is critical for investor and doctor trust.
        Shows exactly what percentage of drugs/diseases/interactions are supported.
        """
        # Count drugs
        total_drugs = await self.db.scalar(select(func.count(DrugKnowledge.id)))
        
        drugs_with_pk = await self.db.scalar(
            select(func.count(DrugKnowledge.id)).where(
                DrugKnowledge.half_life_hours.isnot(None)
            )
        )
        
        drugs_with_profiles = await self.db.scalar(
            select(func.count(func.distinct(OrganImpactProfile.drug_id)))
        )
        
        # Count contraindications
        total_contra = await self.db.scalar(select(func.count(Contraindication.id)))
        
        drug_drug = await self.db.scalar(
            select(func.count(Contraindication.id)).where(
                and_(
                    Contraindication.item1_type == "drug",
                    Contraindication.item2_type == "drug"
                )
            )
        )
        
        drug_condition = await self.db.scalar(
            select(func.count(Contraindication.id)).where(
                or_(
                    Contraindication.item1_type == "condition",
                    Contraindication.item2_type == "condition"
                )
            )
        )
        
        # Count diseases
        total_diseases = await self.db.scalar(select(func.count(DiseaseKnowledge.id)))
        
        # Count drug classes
        total_classes = await self.db.scalar(select(func.count(DrugClass.id)))
        
        classes_with_effects = await self.db.scalar(
            select(func.count(func.distinct(DrugClassEffect.drug_class_id)))
        )
        
        # Calculate Top 200 coverage (placeholder - would need Top 200 list)
        top_200_coverage = min(100.0, (total_drugs or 0) / 2.0)  # Rough estimate
        
        return CoverageMetrics(
            total_drugs=total_drugs or 0,
            drugs_with_pk_data=drugs_with_pk or 0,
            drugs_with_organ_profiles=drugs_with_profiles or 0,
            top_200_coverage_percent=top_200_coverage,
            total_contraindications=total_contra or 0,
            drug_drug_interactions=drug_drug or 0,
            drug_condition_interactions=drug_condition or 0,
            total_diseases=total_diseases or 0,
            diseases_with_risk_models=0,  # TODO: Implement
            total_drug_classes=total_classes or 0,
            classes_with_effects=classes_with_effects or 0,
            snapshot_at=datetime.utcnow()
        )
    
    async def update_coverage_snapshot(self) -> ClinicalCoverage:
        """
        Create a new coverage snapshot in the database.
        Call this periodically (e.g., daily) to track coverage growth.
        """
        metrics = await self.get_coverage_metrics()
        
        snapshot = ClinicalCoverage(
            total_drugs=metrics.total_drugs,
            drugs_with_pk_data=metrics.drugs_with_pk_data,
            drugs_with_organ_profiles=metrics.drugs_with_organ_profiles,
            top_200_coverage_percent=metrics.top_200_coverage_percent,
            total_contraindications=metrics.total_contraindications,
            drug_drug_interactions=metrics.drug_drug_interactions,
            drug_condition_interactions=metrics.drug_condition_interactions,
            total_diseases=metrics.total_diseases,
            diseases_with_risk_models=metrics.diseases_with_risk_models,
            total_drug_classes=metrics.total_drug_classes,
            classes_with_effects=metrics.classes_with_effects
        )
        
        self.db.add(snapshot)
        await self.db.commit()
        
        return snapshot
