"""
RxNorm API Client.

Provides drug normalization using the NLM RxNorm REST API.
All drugs are normalized to RxCUI (RxNorm Concept Unique Identifier).
"""
import httpx
import logging
from dataclasses import dataclass
from typing import Optional, List, Dict, Any
from functools import lru_cache

logger = logging.getLogger(__name__)


@dataclass
class RxNormDrug:
    """Normalized drug information from RxNorm."""
    rxcui: str
    name: str
    tty: str  # Term Type (SBD, SCD, GPCK, etc.)
    synonym: Optional[str] = None
    
    def __hash__(self):
        return hash(self.rxcui)


@dataclass
class DrugInteraction:
    """Drug interaction from RxNorm interaction API."""
    drug1_rxcui: str
    drug1_name: str
    drug2_rxcui: str
    drug2_name: str
    severity: str
    description: str
    source: str


class RxNormClient:
    """
    Client for NLM RxNorm REST API.
    
    Documentation: https://lhncbc.nlm.nih.gov/RxNav/APIs/RxNormAPIs.html
    
    This API is FREE and does not require authentication.
    Rate limit: Be respectful (< 20 requests/second).
    """
    
    BASE_URL = "https://rxnav.nlm.nih.gov/REST"
    INTERACTION_URL = "https://rxnav.nlm.nih.gov/REST/interaction"
    
    def __init__(self, timeout: float = 10.0):
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client
    
    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    async def normalize_drug(self, drug_name: str) -> Optional[RxNormDrug]:
        """
        Normalize a drug name to its RxNorm concept.
        
        Args:
            drug_name: Any drug name (brand, generic, misspelling)
            
        Returns:
            RxNormDrug with RxCUI if found, None otherwise.
        """
        client = await self._get_client()
        
        try:
            # First try approximate match for fuzzy matching
            response = await client.get(
                f"{self.BASE_URL}/approximateTerm.json",
                params={"term": drug_name, "maxEntries": 1}
            )
            response.raise_for_status()
            data = response.json()
            
            candidates = data.get("approximateGroup", {}).get("candidate", [])
            if candidates:
                best_match = candidates[0]
                return RxNormDrug(
                    rxcui=best_match["rxcui"],
                    name=best_match.get("name", drug_name),
                    tty=best_match.get("tty", "UNKNOWN")
                )
            
            # Fallback to exact search
            response = await client.get(
                f"{self.BASE_URL}/rxcui.json",
                params={"name": drug_name}
            )
            response.raise_for_status()
            data = response.json()
            
            rxcui_list = data.get("idGroup", {}).get("rxnormId", [])
            if rxcui_list:
                rxcui = rxcui_list[0]
                # Get full properties
                props = await self.get_drug_properties(rxcui)
                return RxNormDrug(
                    rxcui=rxcui,
                    name=props.get("name", drug_name),
                    tty=props.get("tty", "UNKNOWN")
                )
            
            logger.warning(f"Drug not found in RxNorm: {drug_name}")
            return None
            
        except httpx.HTTPError as e:
            logger.error(f"RxNorm API error for '{drug_name}': {e}")
            return None
    
    async def get_drug_properties(self, rxcui: str) -> Dict[str, Any]:
        """Get all properties for an RxCUI."""
        client = await self._get_client()
        
        try:
            response = await client.get(
                f"{self.BASE_URL}/rxcui/{rxcui}/properties.json"
            )
            response.raise_for_status()
            data = response.json()
            return data.get("properties", {})
        except httpx.HTTPError as e:
            logger.error(f"Error getting properties for RxCUI {rxcui}: {e}")
            return {}
    
    async def get_drug_class(self, rxcui: str) -> List[Dict[str, str]]:
        """
        Get drug class information for an RxCUI.
        Uses the rxclass API to get ATC classification.
        """
        client = await self._get_client()
        
        try:
            response = await client.get(
                f"{self.BASE_URL}/rxclass/class/byRxcui.json",
                params={"rxcui": rxcui, "relaSource": "ATC"}
            )
            response.raise_for_status()
            data = response.json()
            
            classes = []
            for concept in data.get("rxclassDrugInfoList", {}).get("rxclassDrugInfo", []):
                class_info = concept.get("rxclassMinConceptItem", {})
                classes.append({
                    "classId": class_info.get("classId", ""),
                    "className": class_info.get("className", ""),
                    "classType": class_info.get("classType", "")
                })
            return classes
            
        except httpx.HTTPError as e:
            logger.error(f"Error getting drug class for RxCUI {rxcui}: {e}")
            return []
    
    async def get_interactions(self, rxcui: str) -> List[DrugInteraction]:
        """
        Get known drug-drug interactions for an RxCUI.
        """
        client = await self._get_client()
        
        try:
            response = await client.get(
                f"{self.INTERACTION_URL}/interaction.json",
                params={"rxcui": rxcui}
            )
            response.raise_for_status()
            data = response.json()
            
            interactions = []
            for group in data.get("interactionTypeGroup", []):
                source_name = group.get("sourceName", "Unknown")
                for itype in group.get("interactionType", []):
                    for pair in itype.get("interactionPair", []):
                        concepts = pair.get("interactionConcept", [])
                        if len(concepts) >= 2:
                            interactions.append(DrugInteraction(
                                drug1_rxcui=concepts[0].get("minConceptItem", {}).get("rxcui", ""),
                                drug1_name=concepts[0].get("minConceptItem", {}).get("name", ""),
                                drug2_rxcui=concepts[1].get("minConceptItem", {}).get("rxcui", ""),
                                drug2_name=concepts[1].get("minConceptItem", {}).get("name", ""),
                                severity=pair.get("severity", "unknown"),
                                description=pair.get("description", ""),
                                source=source_name
                            ))
            return interactions
            
        except httpx.HTTPError as e:
            logger.error(f"Error getting interactions for RxCUI {rxcui}: {e}")
            return []
    
    async def get_multi_drug_interactions(self, rxcuis: List[str]) -> List[DrugInteraction]:
        """
        Get interactions between multiple drugs.
        
        Args:
            rxcuis: List of RxCUI strings
            
        Returns:
            List of interactions between any pair of the input drugs.
        """
        if len(rxcuis) < 2:
            return []
            
        client = await self._get_client()
        rxcui_string = "+".join(rxcuis)
        
        try:
            response = await client.get(
                f"{self.INTERACTION_URL}/list.json",
                params={"rxcuis": rxcui_string}
            )
            response.raise_for_status()
            data = response.json()
            
            interactions = []
            for group in data.get("fullInteractionTypeGroup", []):
                source_name = group.get("sourceName", "Unknown")
                for itype in group.get("fullInteractionType", []):
                    for pair in itype.get("interactionPair", []):
                        concepts = pair.get("interactionConcept", [])
                        if len(concepts) >= 2:
                            interactions.append(DrugInteraction(
                                drug1_rxcui=concepts[0].get("minConceptItem", {}).get("rxcui", ""),
                                drug1_name=concepts[0].get("minConceptItem", {}).get("name", ""),
                                drug2_rxcui=concepts[1].get("minConceptItem", {}).get("rxcui", ""),
                                drug2_name=concepts[1].get("minConceptItem", {}).get("name", ""),
                                severity=pair.get("severity", "unknown"),
                                description=pair.get("description", ""),
                                source=source_name
                            ))
            return interactions
            
        except httpx.HTTPError as e:
            logger.error(f"Error getting multi-drug interactions: {e}")
            return []


# Singleton instance for convenience
_rxnorm_client: Optional[RxNormClient] = None


def get_rxnorm_client() -> RxNormClient:
    """Get the singleton RxNorm client instance."""
    global _rxnorm_client
    if _rxnorm_client is None:
        _rxnorm_client = RxNormClient()
    return _rxnorm_client
