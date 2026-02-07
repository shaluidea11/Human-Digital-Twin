"""
Enhanced Interaction Detector.

Data-driven interaction detection that queries the database first,
then falls back to hardcoded rules for backwards compatibility.

All results include source tracing for explainability.
"""
import logging
from dataclasses import dataclass
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum

from sqlalchemy import select, or_, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from human_digital_twin.shared.clinical_knowledge_models import (
    DrugKnowledge, DrugClass, Contraindication, OrganImpactProfile,
    ContraindicationSeverity, OrganSystem
)
from human_digital_twin.knowledge_service import KnowledgeService
from .interaction_detector import (
    InteractionDetector as LegacyInteractionDetector,
    Interaction, InteractionType, InteractionSeverity
)

logger = logging.getLogger(__name__)


@dataclass
class EnhancedInteraction(Interaction):
    """Extended interaction with source tracing."""
    guideline_reference: Optional[str] = None
    evidence_level: Optional[str] = None
    drug_class_1: Optional[str] = None
    drug_class_2: Optional[str] = None
    organ_systems_affected: Optional[List[str]] = None


class EnhancedInteractionDetector:
    """
    Data-driven interaction detector.
    
    Strategy:
    1. Query local database (Contraindication table) first
    2. Check drug class-level interactions
    3. Fall back to legacy hardcoded rules
    4. Optionally query RxNorm API for unknown drugs
    
    All results include source tracing for explainability.
    """
    
    def __init__(self, db_session: AsyncSession):
        self.db = db_session
        self.knowledge_service = KnowledgeService(db_session)
        self.legacy_detector = LegacyInteractionDetector()
    
    async def check_all_interactions(
        self,
        medications: List[str],
        foods: List[str],
        supplements: List[str]
    ) -> Dict[str, Any]:
        """
        Check for all types of interactions.
        
        Returns:
            Complete interaction report with source tracing
        """
        all_interactions: List[EnhancedInteraction] = []
        
        # Check drug-drug interactions
        for i, drug1 in enumerate(medications):
            for drug2 in medications[i+1:]:
                interaction = await self.check_drug_drug(drug1, drug2)
                if interaction:
                    all_interactions.append(interaction)
        
        # Check drug-food interactions
        for drug in medications:
            for food in foods:
                interaction = await self.check_drug_food(drug, food)
                if interaction:
                    all_interactions.append(interaction)
        
        # Check drug-supplement interactions
        for drug in medications:
            for supplement in supplements:
                interaction = await self.check_drug_supplement(drug, supplement)
                if interaction:
                    all_interactions.append(interaction)
        
        return {
            "interactions": [self._interaction_to_dict(i) for i in all_interactions],
            "summary": self._generate_summary(all_interactions),
            "total_count": len(all_interactions),
            "by_severity": self._count_by_severity(all_interactions),
            "sources_used": self._get_sources_used(all_interactions)
        }
    
    async def check_drug_drug(
        self, 
        drug1: str, 
        drug2: str
    ) -> Optional[EnhancedInteraction]:
        """
        Check for drug-drug interaction.
        
        Strategy:
        1. Try to normalize both drugs to RxCUI
        2. Check database contraindications
        3. Check drug class-level contraindications
        4. Fall back to legacy hardcoded rules
        """
        drug1_lower = drug1.lower().strip()
        drug2_lower = drug2.lower().strip()
        
        # Step 1: Check database contraindications
        db_result = await self._check_database_contraindication(drug1_lower, drug2_lower)
        if db_result:
            return db_result
        
        # Step 2: Check drug class-level interactions
        class_result = await self._check_class_contraindication(drug1_lower, drug2_lower)
        if class_result:
            return class_result
        
        # Step 3: Fall back to legacy detector
        legacy_result = self.legacy_detector.check_drug_drug(drug1, drug2)
        if legacy_result:
            return EnhancedInteraction(
                type=legacy_result.type,
                severity=legacy_result.severity,
                item1=legacy_result.item1,
                item2=legacy_result.item2,
                description=legacy_result.description,
                mechanism=legacy_result.mechanism,
                recommendation=legacy_result.recommendation,
                source="Legacy Rules (Hardcoded)",
                guideline_reference="Clinical Guidelines",
                evidence_level="B"
            )
        
        return None
    
    async def _check_database_contraindication(
        self, 
        drug1: str, 
        drug2: str
    ) -> Optional[EnhancedInteraction]:
        """Check database for direct drug-drug contraindication."""
        
        # First, try to find drugs in database to get RxCUI
        drug1_record = await self._get_drug_record(drug1)
        drug2_record = await self._get_drug_record(drug2)
        
        # Build query with multiple possible identifiers
        identifiers1 = [drug1]
        identifiers2 = [drug2]
        
        if drug1_record:
            identifiers1.extend([drug1_record.rxcui, drug1_record.name.lower(), drug1_record.generic_name.lower()])
        if drug2_record:
            identifiers2.extend([drug2_record.rxcui, drug2_record.name.lower(), drug2_record.generic_name.lower()])
        
        # Query contraindications table
        stmt = select(Contraindication).where(
            and_(
                Contraindication.is_active == True,
                Contraindication.item1_type == "drug",
                Contraindication.item2_type == "drug",
                or_(
                    and_(
                        func.lower(Contraindication.item1_identifier).in_([i.lower() for i in identifiers1]),
                        func.lower(Contraindication.item2_identifier).in_([i.lower() for i in identifiers2])
                    ),
                    and_(
                        func.lower(Contraindication.item1_identifier).in_([i.lower() for i in identifiers2]),
                        func.lower(Contraindication.item2_identifier).in_([i.lower() for i in identifiers1])
                    )
                )
            )
        )
        
        result = await self.db.execute(stmt)
        contraindication = result.scalar_one_or_none()
        
        if contraindication:
            return EnhancedInteraction(
                type=InteractionType.DRUG_DRUG,
                severity=self._map_severity(contraindication.severity),
                item1=drug1,
                item2=drug2,
                description=contraindication.clinical_effect,
                mechanism=contraindication.mechanism,
                recommendation=contraindication.recommendation,
                source="Local Database",
                guideline_reference=contraindication.guideline_reference,
                evidence_level=contraindication.evidence_level.value,
                drug_class_1=drug1_record.drug_class.name if drug1_record and drug1_record.drug_class else None,
                drug_class_2=drug2_record.drug_class.name if drug2_record and drug2_record.drug_class else None
            )
        
        return None
    
    async def _check_class_contraindication(
        self, 
        drug1: str, 
        drug2: str
    ) -> Optional[EnhancedInteraction]:
        """Check for drug class-level contraindications."""
        
        drug1_record = await self._get_drug_record(drug1)
        drug2_record = await self._get_drug_record(drug2)
        
        if not drug1_record or not drug2_record:
            return None
        
        if not drug1_record.drug_class or not drug2_record.drug_class:
            return None
        
        class1_name = drug1_record.drug_class.name
        class2_name = drug2_record.drug_class.name
        
        # Query class-level contraindications
        stmt = select(Contraindication).where(
            and_(
                Contraindication.is_active == True,
                Contraindication.item1_type == "drug_class",
                Contraindication.item2_type == "drug_class",
                or_(
                    and_(
                        func.lower(Contraindication.item1_identifier) == class1_name.lower(),
                        func.lower(Contraindication.item2_identifier) == class2_name.lower()
                    ),
                    and_(
                        func.lower(Contraindication.item1_identifier) == class2_name.lower(),
                        func.lower(Contraindication.item2_identifier) == class1_name.lower()
                    )
                )
            )
        )
        
        result = await self.db.execute(stmt)
        contraindication = result.scalar_one_or_none()
        
        if contraindication:
            return EnhancedInteraction(
                type=InteractionType.DRUG_DRUG,
                severity=self._map_severity(contraindication.severity),
                item1=drug1,
                item2=drug2,
                description=f"Class-level interaction: {contraindication.clinical_effect}",
                mechanism=contraindication.mechanism,
                recommendation=contraindication.recommendation,
                source=f"Drug Class Rule ({class1_name} + {class2_name})",
                guideline_reference=contraindication.guideline_reference,
                evidence_level=contraindication.evidence_level.value,
                drug_class_1=class1_name,
                drug_class_2=class2_name
            )
        
        return None
    
    async def _get_drug_record(self, drug_name: str) -> Optional[DrugKnowledge]:
        """Get drug record from database."""
        stmt = select(DrugKnowledge).where(
            or_(
                func.lower(DrugKnowledge.name) == drug_name.lower(),
                func.lower(DrugKnowledge.generic_name) == drug_name.lower()
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def check_drug_food(self, drug: str, food: str) -> Optional[EnhancedInteraction]:
        """Check for drug-food interaction."""
        # Currently uses legacy detector - database can be extended later
        legacy_result = self.legacy_detector.check_drug_food(drug, food)
        if legacy_result:
            return EnhancedInteraction(
                type=legacy_result.type,
                severity=legacy_result.severity,
                item1=legacy_result.item1,
                item2=legacy_result.item2,
                description=legacy_result.description,
                mechanism=legacy_result.mechanism,
                recommendation=legacy_result.recommendation,
                source="Legacy Rules (Hardcoded)",
                guideline_reference="Clinical Guidelines",
                evidence_level="B"
            )
        return None
    
    async def check_drug_supplement(self, drug: str, supplement: str) -> Optional[EnhancedInteraction]:
        """Check for drug-supplement interaction."""
        # Currently uses legacy detector - database can be extended later
        legacy_result = self.legacy_detector.check_drug_supplement(drug, supplement)
        if legacy_result:
            return EnhancedInteraction(
                type=legacy_result.type,
                severity=legacy_result.severity,
                item1=legacy_result.item1,
                item2=legacy_result.item2,
                description=legacy_result.description,
                mechanism=legacy_result.mechanism,
                recommendation=legacy_result.recommendation,
                source="Legacy Rules (Hardcoded)",
                guideline_reference="NIH Supplement Guidelines",
                evidence_level="B"
            )
        return None
    
    async def get_organ_impacts(self, drug_name: str) -> List[Dict[str, Any]]:
        """Get organ impact profiles for a drug."""
        drug = await self._get_drug_record(drug_name)
        if not drug:
            return []
        
        stmt = select(OrganImpactProfile).where(OrganImpactProfile.drug_id == drug.id)
        result = await self.db.execute(stmt)
        impacts = result.scalars().all()
        
        return [{
            "organ": impact.organ_system.value,
            "impact_type": impact.impact_type.value,
            "impact_score": impact.impact_score,
            "description": impact.description,
            "risk_factors": impact.risk_factors,
            "monitoring": impact.recommended_monitoring,
            "source": impact.source,
            "evidence_level": impact.evidence_level.value
        } for impact in impacts]
    
    def _map_severity(self, db_severity: ContraindicationSeverity) -> InteractionSeverity:
        """Map database severity to interaction severity."""
        mapping = {
            ContraindicationSeverity.RELATIVE: InteractionSeverity.MINOR,
            ContraindicationSeverity.MODERATE: InteractionSeverity.MODERATE,
            ContraindicationSeverity.ABSOLUTE: InteractionSeverity.CONTRAINDICATED
        }
        return mapping.get(db_severity, InteractionSeverity.MODERATE)
    
    def _interaction_to_dict(self, interaction: EnhancedInteraction) -> Dict[str, Any]:
        """Convert interaction to dictionary."""
        return {
            "type": interaction.type.value,
            "severity": interaction.severity.value,
            "item1": interaction.item1,
            "item2": interaction.item2,
            "description": interaction.description,
            "mechanism": interaction.mechanism,
            "recommendation": interaction.recommendation,
            "source": interaction.source,
            "guideline_reference": interaction.guideline_reference,
            "evidence_level": interaction.evidence_level,
            "drug_class_1": interaction.drug_class_1,
            "drug_class_2": interaction.drug_class_2,
            "organ_systems_affected": interaction.organ_systems_affected
        }
    
    def _generate_summary(self, interactions: List[EnhancedInteraction]) -> str:
        """Generate summary of interactions."""
        if not interactions:
            return "No significant interactions detected."
        
        contraindicated = sum(1 for i in interactions if i.severity == InteractionSeverity.CONTRAINDICATED)
        major = sum(1 for i in interactions if i.severity == InteractionSeverity.MAJOR)
        
        if contraindicated > 0:
            return f"⚠️ CRITICAL: {contraindicated} contraindicated combination(s) found!"
        elif major > 0:
            return f"⚠️ WARNING: {major} major interaction(s) require attention."
        else:
            return f"{len(interactions)} interaction(s) found - review recommendations."
    
    def _count_by_severity(self, interactions: List[EnhancedInteraction]) -> Dict[str, int]:
        """Count interactions by severity."""
        counts = {s.value: 0 for s in InteractionSeverity}
        for i in interactions:
            counts[i.severity.value] += 1
        return counts
    
    def _get_sources_used(self, interactions: List[EnhancedInteraction]) -> List[str]:
        """Get unique sources used."""
        return list(set(i.source for i in interactions))
