"""
Drug, Food, and Supplement Interaction Detector.
Based on FDA drug interaction data, NIH supplement information, and clinical guidelines.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum


class InteractionType(str, Enum):
    DRUG_DRUG = "drug_drug"
    DRUG_FOOD = "drug_food"
    DRUG_SUPPLEMENT = "drug_supplement"
    SUPPLEMENT_SUPPLEMENT = "supplement_supplement"
    FOOD_SUPPLEMENT = "food_supplement"


class InteractionSeverity(str, Enum):
    MINOR = "minor"  # Minimal clinical significance
    MODERATE = "moderate"  # May need dose adjustment
    MAJOR = "major"  # Avoid combination
    CONTRAINDICATED = "contraindicated"  # Never use together


@dataclass
class Interaction:
    """Represents a detected interaction."""
    type: InteractionType
    severity: InteractionSeverity
    item1: str
    item2: str
    description: str
    mechanism: str
    recommendation: str
    source: str = "Clinical Guidelines"


class InteractionDetector:
    """
    Detects interactions between drugs, foods, and supplements.
    """
    
    # Drug-Drug Interactions (common examples)
    DRUG_DRUG_INTERACTIONS: Dict[Tuple[str, str], Dict[str, Any]] = {
        ("warfarin", "aspirin"): {
            "severity": InteractionSeverity.MAJOR,
            "description": "Increased bleeding risk",
            "mechanism": "Both affect blood clotting pathways",
            "recommendation": "Avoid combination unless specifically prescribed; monitor for bleeding"
        },
        ("metformin", "alcohol"): {
            "severity": InteractionSeverity.MAJOR,
            "description": "Increased risk of lactic acidosis",
            "mechanism": "Both affect lactate metabolism",
            "recommendation": "Limit alcohol consumption; avoid heavy drinking"
        },
        ("lisinopril", "potassium"): {
            "severity": InteractionSeverity.MODERATE,
            "description": "Risk of hyperkalemia",
            "mechanism": "ACE inhibitors retain potassium",
            "recommendation": "Monitor potassium levels; avoid potassium supplements"
        },
        ("simvastatin", "grapefruit"): {
            "severity": InteractionSeverity.MAJOR,
            "description": "Increased statin toxicity risk",
            "mechanism": "Grapefruit inhibits CYP3A4 metabolism",
            "recommendation": "Avoid grapefruit; consider alternative statin"
        },
        ("levothyroxine", "calcium"): {
            "severity": InteractionSeverity.MODERATE,
            "description": "Reduced thyroid hormone absorption",
            "mechanism": "Calcium chelates with levothyroxine",
            "recommendation": "Take levothyroxine 4 hours before or after calcium"
        },
        ("ciprofloxacin", "antacids"): {
            "severity": InteractionSeverity.MODERATE,
            "description": "Reduced antibiotic effectiveness",
            "mechanism": "Antacids reduce absorption",
            "recommendation": "Take ciprofloxacin 2 hours before or 6 hours after antacids"
        },
        ("ssri", "maoi"): {
            "severity": InteractionSeverity.CONTRAINDICATED,
            "description": "Serotonin syndrome risk",
            "mechanism": "Excessive serotonin accumulation",
            "recommendation": "Never combine; wait 2 weeks between medications"
        },
        ("methotrexate", "nsaid"): {
            "severity": InteractionSeverity.MAJOR,
            "description": "Increased methotrexate toxicity",
            "mechanism": "NSAIDs reduce methotrexate clearance",
            "recommendation": "Avoid combination; use acetaminophen if needed"
        },
    }
    
    # Drug-Food Interactions
    DRUG_FOOD_INTERACTIONS: Dict[str, List[Dict[str, Any]]] = {
        "warfarin": [
            {
                "food": "vitamin k foods",
                "foods_list": ["spinach", "kale", "broccoli", "brussels sprouts", "green tea"],
                "severity": InteractionSeverity.MODERATE,
                "description": "Reduced anticoagulant effect",
                "mechanism": "Vitamin K antagonizes warfarin effect",
                "recommendation": "Maintain consistent vitamin K intake; don't suddenly increase or decrease"
            },
            {
                "food": "grapefruit",
                "foods_list": ["grapefruit", "grapefruit juice"],
                "severity": InteractionSeverity.MODERATE,
                "description": "Increased bleeding risk",
                "mechanism": "Inhibits warfarin metabolism",
                "recommendation": "Limit grapefruit consumption"
            }
        ],
        "statins": [
            {
                "food": "grapefruit",
                "foods_list": ["grapefruit", "grapefruit juice", "pomelo", "seville oranges"],
                "severity": InteractionSeverity.MAJOR,
                "description": "Increased statin toxicity, muscle damage risk",
                "mechanism": "Inhibits CYP3A4 enzyme that metabolizes statins",
                "recommendation": "Avoid grapefruit completely with simvastatin, lovastatin, atorvastatin"
            }
        ],
        "maois": [
            {
                "food": "tyramine",
                "foods_list": ["aged cheese", "cured meats", "soy sauce", "fermented foods", "red wine", "tap beer"],
                "severity": InteractionSeverity.CONTRAINDICATED,
                "description": "Hypertensive crisis risk",
                "mechanism": "MAOIs prevent tyramine breakdown causing severe BP spike",
                "recommendation": "Strictly avoid all tyramine-containing foods"
            }
        ],
        "tetracycline": [
            {
                "food": "dairy",
                "foods_list": ["milk", "cheese", "yogurt", "calcium supplements"],
                "severity": InteractionSeverity.MODERATE,
                "description": "Reduced antibiotic absorption",
                "mechanism": "Calcium chelates with tetracycline",
                "recommendation": "Take 2 hours before or after dairy products"
            }
        ],
        "thyroid medications": [
            {
                "food": "soy",
                "foods_list": ["soy milk", "tofu", "edamame", "soy protein"],
                "severity": InteractionSeverity.MODERATE,
                "description": "Reduced thyroid hormone absorption",
                "mechanism": "Soy interferes with absorption",
                "recommendation": "Take thyroid medication 4 hours before or after soy"
            },
            {
                "food": "fiber",
                "foods_list": ["bran", "fiber supplements", "high-fiber foods"],
                "severity": InteractionSeverity.MINOR,
                "description": "Slightly reduced absorption",
                "mechanism": "Fiber binds thyroid hormone",
                "recommendation": "Maintain consistent fiber intake timing"
            }
        ],
    }
    
    # Drug-Supplement Interactions
    DRUG_SUPPLEMENT_INTERACTIONS: Dict[str, List[Dict[str, Any]]] = {
        "warfarin": [
            {
                "supplement": "fish oil",
                "severity": InteractionSeverity.MODERATE,
                "description": "Increased bleeding risk",
                "mechanism": "Both affect platelet function",
                "recommendation": "Monitor INR closely; may need dose adjustment"
            },
            {
                "supplement": "vitamin e",
                "severity": InteractionSeverity.MODERATE,
                "description": "Increased bleeding risk",
                "mechanism": "Vitamin E has mild anticoagulant effect",
                "recommendation": "Limit to <400 IU daily; monitor INR"
            },
            {
                "supplement": "ginkgo",
                "severity": InteractionSeverity.MAJOR,
                "description": "Significantly increased bleeding risk",
                "mechanism": "Ginkgo inhibits platelet aggregation",
                "recommendation": "Avoid combination"
            },
            {
                "supplement": "st johns wort",
                "severity": InteractionSeverity.MAJOR,
                "description": "Reduced warfarin effectiveness",
                "mechanism": "Induces CYP enzymes that metabolize warfarin",
                "recommendation": "Avoid combination"
            }
        ],
        "blood pressure medications": [
            {
                "supplement": "licorice",
                "severity": InteractionSeverity.MODERATE,
                "description": "May raise blood pressure",
                "mechanism": "Glycyrrhizin causes sodium retention",
                "recommendation": "Avoid licorice root supplements"
            },
            {
                "supplement": "potassium",
                "severity": InteractionSeverity.MODERATE,
                "description": "Risk of hyperkalemia with ACE inhibitors/ARBs",
                "mechanism": "These drugs already increase potassium",
                "recommendation": "Monitor potassium levels; avoid supplements"
            }
        ],
        "metformin": [
            {
                "supplement": "vitamin b12",
                "severity": InteractionSeverity.MINOR,
                "description": "Metformin reduces B12 absorption",
                "mechanism": "Affects intrinsic factor-mediated absorption",
                "recommendation": "Consider B12 supplementation with long-term metformin use"
            }
        ],
        "thyroid medications": [
            {
                "supplement": "iron",
                "severity": InteractionSeverity.MODERATE,
                "description": "Reduced thyroid hormone absorption",
                "mechanism": "Iron chelates with levothyroxine",
                "recommendation": "Take 4 hours apart"
            },
            {
                "supplement": "calcium",
                "severity": InteractionSeverity.MODERATE,
                "description": "Reduced thyroid hormone absorption",
                "mechanism": "Calcium chelates with levothyroxine",
                "recommendation": "Take 4 hours apart"
            }
        ],
        "immunosuppressants": [
            {
                "supplement": "echinacea",
                "severity": InteractionSeverity.MAJOR,
                "description": "May reduce immunosuppressant effectiveness",
                "mechanism": "Echinacea stimulates immune function",
                "recommendation": "Avoid echinacea with immunosuppressants"
            }
        ],
        "antidepressants": [
            {
                "supplement": "st johns wort",
                "severity": InteractionSeverity.CONTRAINDICATED,
                "description": "Serotonin syndrome risk with SSRIs",
                "mechanism": "Both increase serotonin levels",
                "recommendation": "Never combine with SSRIs/SNRIs"
            },
            {
                "supplement": "5-htp",
                "severity": InteractionSeverity.MAJOR,
                "description": "Serotonin syndrome risk",
                "mechanism": "5-HTP is a serotonin precursor",
                "recommendation": "Avoid combination with antidepressants"
            }
        ],
    }
    
    # Common food-nutrient interactions
    FOOD_NUTRIENT_INTERACTIONS = {
        ("iron", "dairy"): {
            "severity": InteractionSeverity.MODERATE,
            "description": "Calcium in dairy reduces iron absorption by up to 50%",
            "recommendation": "Take iron supplements 2 hours away from dairy"
        },
        ("iron", "tea"): {
            "severity": InteractionSeverity.MODERATE,
            "description": "Tannins in tea reduce iron absorption",
            "recommendation": "Avoid tea with iron-rich meals or supplements"
        },
        ("iron", "coffee"): {
            "severity": InteractionSeverity.MINOR,
            "description": "Coffee polyphenols reduce iron absorption",
            "recommendation": "Drink coffee 1 hour before or after iron"
        },
        ("calcium", "spinach"): {
            "severity": InteractionSeverity.MINOR,
            "description": "Oxalates in spinach reduce calcium absorption",
            "recommendation": "Don't rely on spinach as primary calcium source"
        },
    }
    
    def __init__(self):
        self.drug_drug = self.DRUG_DRUG_INTERACTIONS
        self.drug_food = self.DRUG_FOOD_INTERACTIONS
        self.drug_supplement = self.DRUG_SUPPLEMENT_INTERACTIONS
    
    def check_all_interactions(
        self,
        medications: List[str],
        foods: List[str],
        supplements: List[str]
    ) -> Dict[str, Any]:
        """
        Check for all types of interactions.
        
        Args:
            medications: List of medication names
            foods: List of food items
            supplements: List of supplement names
        
        Returns:
            Complete interaction report
        """
        interactions = []
        
        # Check drug-drug interactions
        for i, drug1 in enumerate(medications):
            for drug2 in medications[i+1:]:
                result = self.check_drug_drug(drug1, drug2)
                if result:
                    interactions.append(result)
        
        # Check drug-food interactions
        for drug in medications:
            for food in foods:
                result = self.check_drug_food(drug, food)
                if result:
                    interactions.append(result)
        
        # Check drug-supplement interactions
        for drug in medications:
            for supp in supplements:
                result = self.check_drug_supplement(drug, supp)
                if result:
                    interactions.append(result)
        
        # Sort by severity
        severity_order = {
            InteractionSeverity.CONTRAINDICATED: 0,
            InteractionSeverity.MAJOR: 1,
            InteractionSeverity.MODERATE: 2,
            InteractionSeverity.MINOR: 3
        }
        interactions.sort(key=lambda x: severity_order[x.severity])
        
        # Generate summary
        critical_count = sum(1 for i in interactions if i.severity in [InteractionSeverity.CONTRAINDICATED, InteractionSeverity.MAJOR])
        
        return {
            "total_interactions": len(interactions),
            "critical_interactions": critical_count,
            "requires_medical_review": critical_count > 0,
            "interactions": [
                {
                    "type": i.type.value,
                    "severity": i.severity.value,
                    "items": [i.item1, i.item2],
                    "description": i.description,
                    "mechanism": i.mechanism,
                    "recommendation": i.recommendation
                }
                for i in interactions
            ],
            "summary": self._generate_summary(interactions)
        }
    
    def check_drug_drug(self, drug1: str, drug2: str) -> Optional[Interaction]:
        """Check for drug-drug interaction."""
        d1, d2 = drug1.lower(), drug2.lower()
        
        # Check both orderings
        for (a, b), info in self.drug_drug.items():
            if (a in d1 and b in d2) or (a in d2 and b in d1):
                return Interaction(
                    type=InteractionType.DRUG_DRUG,
                    severity=info["severity"],
                    item1=drug1,
                    item2=drug2,
                    description=info["description"],
                    mechanism=info["mechanism"],
                    recommendation=info["recommendation"]
                )
        return None
    
    def check_drug_food(self, drug: str, food: str) -> Optional[Interaction]:
        """Check for drug-food interaction."""
        drug_lower = drug.lower()
        food_lower = food.lower()
        
        for drug_pattern, food_interactions in self.drug_food.items():
            if drug_pattern in drug_lower:
                for fi in food_interactions:
                    if any(f in food_lower for f in fi["foods_list"]):
                        return Interaction(
                            type=InteractionType.DRUG_FOOD,
                            severity=fi["severity"],
                            item1=drug,
                            item2=food,
                            description=fi["description"],
                            mechanism=fi["mechanism"],
                            recommendation=fi["recommendation"]
                        )
        return None
    
    def check_drug_supplement(self, drug: str, supplement: str) -> Optional[Interaction]:
        """Check for drug-supplement interaction."""
        drug_lower = drug.lower()
        supp_lower = supplement.lower().replace("_", " ")
        
        for drug_pattern, interactions in self.drug_supplement.items():
            if drug_pattern in drug_lower or any(word in drug_lower for word in drug_pattern.split()):
                for si in interactions:
                    if si["supplement"].replace("_", " ") in supp_lower or supp_lower in si["supplement"]:
                        return Interaction(
                            type=InteractionType.DRUG_SUPPLEMENT,
                            severity=si["severity"],
                            item1=drug,
                            item2=supplement,
                            description=si["description"],
                            mechanism=si["mechanism"],
                            recommendation=si["recommendation"]
                        )
        return None
    
    def _generate_summary(self, interactions: List[Interaction]) -> str:
        """Generate summary of interactions."""
        if not interactions:
            return "No interactions detected"
        
        contraindicated = sum(1 for i in interactions if i.severity == InteractionSeverity.CONTRAINDICATED)
        major = sum(1 for i in interactions if i.severity == InteractionSeverity.MAJOR)
        
        if contraindicated > 0:
            return f"CRITICAL: {contraindicated} contraindicated combination(s) detected. Consult healthcare provider immediately."
        elif major > 0:
            return f"WARNING: {major} major interaction(s) detected. Medical review recommended."
        else:
            return f"{len(interactions)} interaction(s) detected. Review recommendations and adjust timing if needed."
