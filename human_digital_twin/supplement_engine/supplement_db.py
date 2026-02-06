"""
Supplement Knowledge Database.
Contains information about common supplements, dosages, and interactions.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional
from enum import Enum


class SupplementCategory(str, Enum):
    VITAMIN = "vitamin"
    MINERAL = "mineral"
    AMINO_ACID = "amino_acid"
    FATTY_ACID = "fatty_acid"
    HERBAL = "herbal"
    PROBIOTIC = "probiotic"
    OTHER = "other"


class TimingRecommendation(str, Enum):
    WITH_FOOD = "with_food"
    EMPTY_STOMACH = "empty_stomach"
    MORNING = "morning"
    EVENING = "evening"
    BEFORE_BED = "before_bed"
    ANY_TIME = "any_time"


@dataclass
class SupplementInfo:
    """Information about a supplement."""
    name: str
    category: SupplementCategory
    common_dosage: str
    rda: Optional[str]  # Recommended Daily Allowance
    upper_limit: Optional[str]  # Tolerable Upper Intake Level
    timing: List[TimingRecommendation]
    benefits: List[str]
    absorption_enhancers: List[str]  # What helps absorption
    absorption_inhibitors: List[str]  # What blocks absorption
    interactions: List[str]  # Drug/supplement interactions
    side_effects: List[str]
    contraindications: List[str]


class SupplementDatabase:
    """
    Database of supplement information.
    Based on NIH Office of Dietary Supplements data.
    """
    
    SUPPLEMENTS: Dict[str, SupplementInfo] = {
        "vitamin_d": SupplementInfo(
            name="Vitamin D3 (Cholecalciferol)",
            category=SupplementCategory.VITAMIN,
            common_dosage="1000-4000 IU daily",
            rda="600-800 IU (15-20 mcg)",
            upper_limit="4000 IU (100 mcg)",
            timing=[TimingRecommendation.WITH_FOOD, TimingRecommendation.MORNING],
            benefits=[
                "Bone health and calcium absorption",
                "Immune system support",
                "Mood regulation",
                "Muscle function"
            ],
            absorption_enhancers=["Fat-containing meal", "Vitamin K2", "Magnesium"],
            absorption_inhibitors=["Orlistat", "Cholestyramine", "Mineral oil"],
            interactions=["Corticosteroids", "Weight-loss drugs", "Cholesterol medications"],
            side_effects=["Nausea at high doses", "Hypercalcemia with excess"],
            contraindications=["Hypercalcemia", "Kidney disease", "Sarcoidosis"]
        ),
        
        "vitamin_b12": SupplementInfo(
            name="Vitamin B12 (Methylcobalamin)",
            category=SupplementCategory.VITAMIN,
            common_dosage="500-1000 mcg daily",
            rda="2.4 mcg",
            upper_limit="None established",
            timing=[TimingRecommendation.MORNING, TimingRecommendation.EMPTY_STOMACH],
            benefits=[
                "Energy production",
                "Nerve function",
                "Red blood cell formation",
                "DNA synthesis"
            ],
            absorption_enhancers=["Intrinsic factor", "Sublingual form"],
            absorption_inhibitors=["Metformin", "PPIs", "H2 blockers", "Alcohol"],
            interactions=["Metformin (reduces absorption)", "Proton pump inhibitors"],
            side_effects=["Generally safe", "Rare skin reactions"],
            contraindications=["Leber's disease (rare eye condition)"]
        ),
        
        "iron": SupplementInfo(
            name="Iron (Ferrous Sulfate/Bisglycinate)",
            category=SupplementCategory.MINERAL,
            common_dosage="18-65 mg daily",
            rda="8 mg (men), 18 mg (women)",
            upper_limit="45 mg",
            timing=[TimingRecommendation.EMPTY_STOMACH, TimingRecommendation.MORNING],
            benefits=[
                "Oxygen transport",
                "Energy metabolism",
                "Cognitive function",
                "Immune support"
            ],
            absorption_enhancers=["Vitamin C", "Meat/fish/poultry", "Citric acid"],
            absorption_inhibitors=[
                "Calcium", "Dairy", "Tea", "Coffee", "Phytates", "Fiber"
            ],
            interactions=[
                "Tetracyclines", "Quinolones", "Levothyroxine", 
                "Bisphosphonates", "Antacids"
            ],
            side_effects=["Constipation", "Nausea", "Stomach upset", "Dark stools"],
            contraindications=["Hemochromatosis", "Hemolytic anemia", "Iron overload"]
        ),
        
        "calcium": SupplementInfo(
            name="Calcium (Citrate/Carbonate)",
            category=SupplementCategory.MINERAL,
            common_dosage="500-600 mg per dose (max 2000 mg/day)",
            rda="1000-1200 mg",
            upper_limit="2500 mg",
            timing=[TimingRecommendation.WITH_FOOD, TimingRecommendation.EVENING],
            benefits=[
                "Bone health",
                "Muscle function",
                "Nerve transmission",
                "Blood clotting"
            ],
            absorption_enhancers=["Vitamin D", "Citric acid form", "Small doses"],
            absorption_inhibitors=["Iron", "Zinc", "Oxalic acid", "Phytic acid"],
            interactions=[
                "Thyroid medications (take 4 hours apart)",
                "Bisphosphonates", "Tetracyclines", "Quinolones"
            ],
            side_effects=["Constipation", "Gas", "Bloating"],
            contraindications=["Hypercalcemia", "Kidney stones", "Hyperparathyroidism"]
        ),
        
        "magnesium": SupplementInfo(
            name="Magnesium (Glycinate/Citrate)",
            category=SupplementCategory.MINERAL,
            common_dosage="200-400 mg daily",
            rda="310-420 mg",
            upper_limit="350 mg (supplemental)",
            timing=[TimingRecommendation.EVENING, TimingRecommendation.BEFORE_BED],
            benefits=[
                "Muscle relaxation",
                "Sleep quality",
                "Blood pressure regulation",
                "Energy production",
                "Blood sugar control"
            ],
            absorption_enhancers=["Vitamin D", "Vitamin B6"],
            absorption_inhibitors=["High-dose zinc", "Fiber", "Phytates"],
            interactions=["Antibiotics", "Diuretics", "Bisphosphonates"],
            side_effects=["Diarrhea (especially oxide form)", "Cramping"],
            contraindications=["Kidney failure", "Heart block", "Myasthenia gravis"]
        ),
        
        "omega_3": SupplementInfo(
            name="Omega-3 Fatty Acids (Fish Oil/EPA+DHA)",
            category=SupplementCategory.FATTY_ACID,
            common_dosage="1000-3000 mg EPA+DHA daily",
            rda="250-500 mg EPA+DHA",
            upper_limit="3000 mg",
            timing=[TimingRecommendation.WITH_FOOD, TimingRecommendation.ANY_TIME],
            benefits=[
                "Heart health",
                "Brain function",
                "Anti-inflammatory",
                "Eye health",
                "Joint support"
            ],
            absorption_enhancers=["Fat-containing meal", "Phospholipid form"],
            absorption_inhibitors=["Low-fat meals"],
            interactions=["Blood thinners (Warfarin)", "Aspirin", "NSAIDs"],
            side_effects=["Fishy burps", "GI upset", "Blood thinning"],
            contraindications=["Fish allergy", "Bleeding disorders", "Pre-surgery"]
        ),
        
        "zinc": SupplementInfo(
            name="Zinc (Picolinate/Gluconate)",
            category=SupplementCategory.MINERAL,
            common_dosage="15-30 mg daily",
            rda="8-11 mg",
            upper_limit="40 mg",
            timing=[TimingRecommendation.WITH_FOOD, TimingRecommendation.ANY_TIME],
            benefits=[
                "Immune function",
                "Wound healing",
                "Protein synthesis",
                "Taste/smell",
                "Skin health"
            ],
            absorption_enhancers=["Animal protein", "Citric acid"],
            absorption_inhibitors=["Phytates", "Iron (high dose)", "Copper", "Calcium"],
            interactions=["Antibiotics", "Penicillamine", "Diuretics"],
            side_effects=["Nausea", "Copper deficiency (long-term high dose)"],
            contraindications=["HIV medications (consult doctor)"]
        ),
        
        "vitamin_c": SupplementInfo(
            name="Vitamin C (Ascorbic Acid)",
            category=SupplementCategory.VITAMIN,
            common_dosage="500-1000 mg daily",
            rda="75-90 mg",
            upper_limit="2000 mg",
            timing=[TimingRecommendation.WITH_FOOD, TimingRecommendation.ANY_TIME],
            benefits=[
                "Immune support",
                "Antioxidant",
                "Collagen synthesis",
                "Iron absorption",
                "Wound healing"
            ],
            absorption_enhancers=["Bioflavonoids", "Small frequent doses"],
            absorption_inhibitors=["High doses (reduced efficiency)"],
            interactions=["Blood thinners", "Chemotherapy", "Statins"],
            side_effects=["GI upset at high doses", "Kidney stones risk"],
            contraindications=["Hemochromatosis", "Kidney disease", "G6PD deficiency"]
        ),
        
        "folate": SupplementInfo(
            name="Folate (Methylfolate/Folic Acid)",
            category=SupplementCategory.VITAMIN,
            common_dosage="400-800 mcg daily",
            rda="400 mcg (600 mcg pregnancy)",
            upper_limit="1000 mcg (folic acid)",
            timing=[TimingRecommendation.ANY_TIME, TimingRecommendation.WITH_FOOD],
            benefits=[
                "Cell division",
                "DNA synthesis",
                "Neural tube development",
                "Red blood cell formation",
                "Mental health"
            ],
            absorption_enhancers=["Vitamin B12", "Methylated form (5-MTHF)"],
            absorption_inhibitors=["Alcohol", "Methotrexate", "Some anti-seizure drugs"],
            interactions=["Methotrexate", "Phenytoin", "Sulfasalazine"],
            side_effects=["May mask B12 deficiency"],
            contraindications=["May mask B12 deficiency symptoms"]
        ),
        
        "probiotics": SupplementInfo(
            name="Probiotics (Multi-strain)",
            category=SupplementCategory.PROBIOTIC,
            common_dosage="1-10 billion CFU daily",
            rda="None established",
            upper_limit="None established",
            timing=[TimingRecommendation.EMPTY_STOMACH, TimingRecommendation.MORNING],
            benefits=[
                "Gut health",
                "Immune modulation",
                "Digestive comfort",
                "Microbiome balance"
            ],
            absorption_enhancers=["Prebiotics", "Room temperature water"],
            absorption_inhibitors=["Antibiotics (take 2-3 hours apart)", "Hot beverages"],
            interactions=["Immunosuppressants"],
            side_effects=["Initial gas/bloating", "Rare infections in immunocompromised"],
            contraindications=["Severe immunodeficiency", "Critical illness"]
        ),
    }
    
    def __init__(self):
        self.supplements = self.SUPPLEMENTS
    
    def get_supplement(self, name: str) -> Optional[SupplementInfo]:
        """Get supplement information by name."""
        name_lower = name.lower().replace(" ", "_").replace("-", "_")
        return self.supplements.get(name_lower)
    
    def search_supplements(self, query: str) -> List[SupplementInfo]:
        """Search supplements by name."""
        query_lower = query.lower()
        results = []
        for key, info in self.supplements.items():
            if query_lower in key or query_lower in info.name.lower():
                results.append(info)
        return results
    
    def get_all_supplements(self) -> List[SupplementInfo]:
        """Get all supplements in database."""
        return list(self.supplements.values())
    
    def get_by_category(self, category: SupplementCategory) -> List[SupplementInfo]:
        """Get supplements by category."""
        return [s for s in self.supplements.values() if s.category == category]
    
    def check_interaction(self, supplement_name: str, medication: str) -> Optional[str]:
        """Check if a supplement interacts with a medication."""
        supp = self.get_supplement(supplement_name)
        if not supp:
            return None
        
        med_lower = medication.lower()
        for interaction in supp.interactions:
            if med_lower in interaction.lower() or interaction.lower() in med_lower:
                return f"{supp.name} may interact with {medication}: {interaction}"
        
        return None
