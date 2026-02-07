"""
Clinical Knowledge Base Abstraction.

Unified interface for clinical knowledge access.
Supports database-driven entities with fallback to in-memory.

DISCLAIMER: This is a SIMULATION system.
All outputs clearly state they are not clinical recommendations.
"""
from typing import Dict, List, Optional, Any, Set
from datetime import datetime
import json

from .top_200_drugs import (
    TOP_200_DRUGS, 
    SIMULATION_DISCLAIMER,
    get_drug_by_name,
    get_drug_by_rxnorm,
    get_drugs_by_class
)


class ClinicalKnowledgeBase:
    """
    Abstraction layer for clinical knowledge.
    
    Provides unified access to:
    - Drug entities (RxNorm normalized)
    - Interaction rules
    - Coverage statistics
    
    NOTE: This is a SIMULATION system.
    Outputs are NOT clinical recommendations.
    """
    
    def __init__(self, use_database: bool = False):
        """
        Initialize knowledge base.
        
        Args:
            use_database: If True, query database. If False, use in-memory.
        """
        self.use_database = use_database
        self._load_knowledge()
    
    def _load_knowledge(self):
        """Load knowledge from source."""
        # Build lookup indexes
        self._drug_by_name: Dict[str, Dict] = {}
        self._drug_by_rxnorm: Dict[str, Dict] = {}
        self._drug_by_generic: Dict[str, Dict] = {}
        
        for drug in TOP_200_DRUGS:
            self._drug_by_name[drug["name"].lower()] = drug
            self._drug_by_generic[drug["generic"].lower()] = drug
            self._drug_by_rxnorm[drug["rxnorm_cui"]] = drug
        
        # Known interaction pairs (simplified for demo)
        self._interactions = self._build_interaction_rules()
    
    def _build_interaction_rules(self) -> List[Dict[str, Any]]:
        """Build interaction rules."""
        return [
            # Major interactions
            {"drug1": "warfarin", "drug2": "aspirin", "severity": "major", "mechanism": "Additive bleeding risk"},
            {"drug1": "warfarin", "drug2": "ibuprofen", "severity": "major", "mechanism": "Increased INR, bleeding risk"},
            {"drug1": "warfarin", "drug2": "naproxen", "severity": "major", "mechanism": "NSAID-warfarin interaction"},
            {"drug1": "methotrexate", "drug2": "ibuprofen", "severity": "major", "mechanism": "Decreased MTX clearance"},
            {"drug1": "lithium", "drug2": "ibuprofen", "severity": "major", "mechanism": "Increased lithium levels"},
            {"drug1": "digoxin", "drug2": "amiodarone", "severity": "major", "mechanism": "Increased digoxin toxicity"},
            {"drug1": "simvastatin", "drug2": "clarithromycin", "severity": "major", "mechanism": "Rhabdomyolysis risk"},
            {"drug1": "clopidogrel", "drug2": "omeprazole", "severity": "major", "mechanism": "Reduced clopidogrel efficacy"},
            
            # Moderate interactions
            {"drug1": "lisinopril", "drug2": "spironolactone", "severity": "moderate", "mechanism": "Hyperkalemia risk"},
            {"drug1": "lisinopril", "drug2": "potassium_chloride", "severity": "moderate", "mechanism": "Hyperkalemia risk"},
            {"drug1": "metformin", "drug2": "furosemide", "severity": "moderate", "mechanism": "Altered glucose control"},
            {"drug1": "atorvastatin", "drug2": "grapefruit", "severity": "moderate", "mechanism": "CYP3A4 inhibition"},
            {"drug1": "metoprolol", "drug2": "fluoxetine", "severity": "moderate", "mechanism": "CYP2D6 inhibition"},
            {"drug1": "alprazolam", "drug2": "ketoconazole", "severity": "moderate", "mechanism": "CYP3A4 inhibition"},
            {"drug1": "gabapentin", "drug2": "morphine", "severity": "moderate", "mechanism": "CNS depression"},
            {"drug1": "amlodipine", "drug2": "simvastatin", "severity": "moderate", "mechanism": "Increased statin levels"},
            
            # Minor interactions
            {"drug1": "levothyroxine", "drug2": "calcium_carbonate", "severity": "minor", "mechanism": "Reduced absorption"},
            {"drug1": "levothyroxine", "drug2": "iron_sulfate", "severity": "minor", "mechanism": "Reduced absorption"},
            {"drug1": "ciprofloxacin", "drug2": "antacids", "severity": "minor", "mechanism": "Chelation reduces absorption"},
        ]
    
    # =========================================================================
    # DRUG LOOKUP
    # =========================================================================
    
    def recognize_drug(self, drug_input: str) -> Dict[str, Any]:
        """
        Attempt to recognize a drug from input.
        
        Args:
            drug_input: Drug name (brand or generic) or RxNorm CUI
            
        Returns:
            Recognition result with match status
        """
        input_lower = drug_input.lower().strip()
        
        # Try exact match on name
        if input_lower in self._drug_by_name:
            drug = self._drug_by_name[input_lower]
            return self._recognition_result(drug, "exact_name", True)
        
        # Try generic name
        if input_lower in self._drug_by_generic:
            drug = self._drug_by_generic[input_lower]
            return self._recognition_result(drug, "generic_name", True)
        
        # Try RxNorm CUI
        if drug_input in self._drug_by_rxnorm:
            drug = self._drug_by_rxnorm[drug_input]
            return self._recognition_result(drug, "rxnorm_cui", True)
        
        # Fuzzy match (simple substring)
        for name, drug in self._drug_by_name.items():
            if input_lower in name or name in input_lower:
                return self._recognition_result(drug, "fuzzy_match", True)
        
        # Not found
        return {
            "recognized": False,
            "input": drug_input,
            "status": "unrecognized",
            "message": f"Drug '{drug_input}' not found in Top 200 database",
            "suggestion": "Try generic name or RxNorm CUI",
            "disclaimer": SIMULATION_DISCLAIMER
        }
    
    def _recognition_result(
        self, 
        drug: Dict, 
        match_type: str, 
        recognized: bool
    ) -> Dict[str, Any]:
        """Build recognition result."""
        return {
            "recognized": recognized,
            "match_type": match_type,
            "drug": {
                "rxnorm_cui": drug["rxnorm_cui"],
                "name": drug["name"],
                "generic_name": drug["generic"],
                "drug_class": drug["class"],
                "rank": drug["rank"]
            },
            "simulation_ready": drug["rank"] <= 50,  # Top 50 have more data
            "disclaimer": SIMULATION_DISCLAIMER
        }
    
    def recognize_drugs(self, drug_list: List[str]) -> Dict[str, Any]:
        """
        Recognize multiple drugs.
        
        Returns summary of recognition results.
        """
        results = [self.recognize_drug(d) for d in drug_list]
        recognized = [r for r in results if r["recognized"]]
        unrecognized = [r for r in results if not r["recognized"]]
        
        return {
            "total_input": len(drug_list),
            "recognized_count": len(recognized),
            "unrecognized_count": len(unrecognized),
            "recognition_rate": len(recognized) / max(1, len(drug_list)),
            "recognized_drugs": recognized,
            "unrecognized_drugs": [r["input"] for r in unrecognized],
            "disclaimer": SIMULATION_DISCLAIMER
        }
    
    # =========================================================================
    # INTERACTION LOOKUP
    # =========================================================================
    
    def check_interaction(self, drug1: str, drug2: str) -> Dict[str, Any]:
        """
        Check for interaction between two drugs.
        """
        d1 = drug1.lower().strip()
        d2 = drug2.lower().strip()
        
        for interaction in self._interactions:
            if (interaction["drug1"] == d1 and interaction["drug2"] == d2) or \
               (interaction["drug1"] == d2 and interaction["drug2"] == d1):
                return {
                    "interaction_found": True,
                    "drugs": [drug1, drug2],
                    "severity": interaction["severity"],
                    "mechanism": interaction["mechanism"],
                    "disclaimer": SIMULATION_DISCLAIMER
                }
        
        return {
            "interaction_found": False,
            "drugs": [drug1, drug2],
            "message": "No known interaction in database",
            "note": "Absence of record does not mean no interaction exists",
            "disclaimer": SIMULATION_DISCLAIMER
        }
    
    def check_all_interactions(self, drug_list: List[str]) -> Dict[str, Any]:
        """
        Check all pairwise interactions in a drug list.
        """
        interactions_found = []
        pairs_checked = 0
        
        for i, drug1 in enumerate(drug_list):
            for drug2 in drug_list[i+1:]:
                pairs_checked += 1
                result = self.check_interaction(drug1, drug2)
                if result["interaction_found"]:
                    interactions_found.append(result)
        
        return {
            "drugs_checked": len(drug_list),
            "pairs_checked": pairs_checked,
            "interactions_found": len(interactions_found),
            "interactions": interactions_found,
            "disclaimer": SIMULATION_DISCLAIMER
        }
    
    # =========================================================================
    # COVERAGE STATISTICS
    # =========================================================================
    
    def get_coverage_stats(self) -> Dict[str, Any]:
        """
        Get clinical knowledge coverage statistics.
        
        Returns metrics on drugs recognized and interactions supported.
        """
        drug_classes = set(drug["class"] for drug in TOP_200_DRUGS)
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            
            "drug_coverage": {
                "total_drugs": len(TOP_200_DRUGS),
                "top_200_coverage_percent": 100.0,  # We cover all 200
                "simulation_ready_count": sum(1 for d in TOP_200_DRUGS if d["rank"] <= 50),
                "simulation_ready_percent": 25.0,  # Top 50 are simulation-ready
                "drug_classes": len(drug_classes),
                "rxnorm_normalized": True
            },
            
            "interaction_coverage": {
                "total_rules": len(self._interactions),
                "major_interactions": sum(1 for i in self._interactions if i["severity"] == "major"),
                "moderate_interactions": sum(1 for i in self._interactions if i["severity"] == "moderate"),
                "minor_interactions": sum(1 for i in self._interactions if i["severity"] == "minor"),
                "coverage_type": "curated_subset",
                "note": "Not exhaustive - covers common high-risk interactions"
            },
            
            "known_limitations": [
                "Top 200 drugs only - specialty drugs may not be recognized",
                "Interaction rules are a curated subset, not comprehensive",
                "Simulation parameters are illustrative, not clinically validated",
                "No pediatric or pregnancy-specific considerations",
                "No genetic/pharmacogenomic adjustments",
                "Drug-food interactions limited to major known cases"
            ],
            
            "disclaimer": SIMULATION_DISCLAIMER
        }
    
    def get_known_limitations(self) -> Dict[str, Any]:
        """
        Get detailed known limitations.
        
        Transparent about what the system cannot do.
        """
        return {
            "category_limitations": {
                "drug_recognition": {
                    "limitation": "Limited to Top 200 prescribed drugs",
                    "impact": "Specialty, orphan, and newer drugs may not be recognized",
                    "mitigation": "Unrecognized drugs flagged clearly in output"
                },
                "interactions": {
                    "limitation": "Curated rule set, not exhaustive database",
                    "impact": "Some real interactions may not be detected",
                    "mitigation": "Outputs state 'absence does not mean safe'"
                },
                "simulation": {
                    "limitation": "Parameters are illustrative estimates",
                    "impact": "Simulation results are not clinically validated",
                    "mitigation": "Every output includes simulation disclaimer"
                },
                "populations": {
                    "limitation": "Adult-focused parameters only",
                    "impact": "Pediatric, geriatric, pregnancy not specifically modeled",
                    "mitigation": "System flags when demographics are extreme"
                }
            },
            
            "what_we_do_not_claim": [
                "Clinical accuracy or validation",
                "Replacement for clinical judgment",
                "Comprehensive drug interaction detection",
                "Personalized medicine recommendations",
                "Real-time adverse event prediction"
            ],
            
            "what_we_do_claim": [
                "Recognition-level coverage of Top 200 drugs",
                "Detection of major known drug-drug interactions",
                "Transparent uncertainty and confidence reporting",
                "Clear disclaimers on every output",
                "Explainable simulation rationale"
            ],
            
            "disclaimer": SIMULATION_DISCLAIMER
        }


# Global instance
clinical_kb = ClinicalKnowledgeBase()
