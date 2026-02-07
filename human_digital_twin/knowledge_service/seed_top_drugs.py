"""
Top 200 Prescribed Drugs Seeder.

Seeds the database with the most commonly prescribed medications in the US.
Data sources:
- ClinCalc DrugStats Database (https://clincalc.com/DrugStats/)
- RxNorm for normalization
- FDA for safety data

Run this script to populate initial drug knowledge.
"""
import asyncio
import logging
from typing import List, Dict, Any
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class SeedDrug:
    """Drug data for seeding."""
    name: str
    generic_name: str
    rxcui: str
    drug_class: str
    category: str
    half_life_hours: float
    primary_metabolism: str
    renal_clearance_percent: float
    indications: List[str]
    black_box_warning: bool = False


# Top 50 Prescribed Drugs (expandable to 200)
# Source: ClinCalc DrugStats, 2024
TOP_DRUGS: List[SeedDrug] = [
    # Cardiovascular
    SeedDrug("Lisinopril", "Lisinopril", "29046", "ACE Inhibitors", "cardiovascular", 12.0, "renal", 100.0, ["Hypertension", "Heart Failure"]),
    SeedDrug("Amlodipine", "Amlodipine", "17767", "Calcium Channel Blockers", "cardiovascular", 35.0, "hepatic", 10.0, ["Hypertension", "Angina"]),
    SeedDrug("Metoprolol", "Metoprolol", "6918", "Beta Blockers", "cardiovascular", 3.5, "hepatic", 5.0, ["Hypertension", "Heart Failure", "Angina"]),
    SeedDrug("Atorvastatin", "Atorvastatin", "83367", "Statins", "cardiovascular", 14.0, "hepatic", 2.0, ["Hyperlipidemia", "Cardiovascular Prevention"]),
    SeedDrug("Losartan", "Losartan", "52175", "ARBs", "cardiovascular", 2.0, "hepatic", 35.0, ["Hypertension", "Diabetic Nephropathy"]),
    SeedDrug("Hydrochlorothiazide", "Hydrochlorothiazide", "5487", "Thiazide Diuretics", "cardiovascular", 10.0, "renal", 95.0, ["Hypertension", "Edema"]),
    SeedDrug("Furosemide", "Furosemide", "4603", "Loop Diuretics", "cardiovascular", 1.5, "renal", 80.0, ["Edema", "Heart Failure"]),
    SeedDrug("Warfarin", "Warfarin", "11289", "Vitamin K Antagonists", "hematologic", 40.0, "hepatic", 0.0, ["Thrombosis Prevention", "AFib"], True),
    SeedDrug("Clopidogrel", "Clopidogrel", "32968", "Antiplatelet Agents", "hematologic", 6.0, "hepatic", 50.0, ["Cardiovascular Prevention", "Stroke Prevention"]),
    SeedDrug("Simvastatin", "Simvastatin", "36567", "Statins", "cardiovascular", 3.0, "hepatic", 13.0, ["Hyperlipidemia"]),
    
    # Metabolic/Endocrine
    SeedDrug("Metformin", "Metformin", "6809", "Biguanides", "metabolic", 6.0, "renal", 90.0, ["Type 2 Diabetes"]),
    SeedDrug("Levothyroxine", "Levothyroxine", "10582", "Thyroid Hormones", "endocrine", 168.0, "hepatic", 20.0, ["Hypothyroidism"]),
    SeedDrug("Glipizide", "Glipizide", "4821", "Sulfonylureas", "metabolic", 4.0, "hepatic", 10.0, ["Type 2 Diabetes"]),
    SeedDrug("Sitagliptin", "Sitagliptin", "593411", "DPP-4 Inhibitors", "metabolic", 12.0, "renal", 79.0, ["Type 2 Diabetes"]),
    SeedDrug("Insulin Glargine", "Insulin Glargine", "274783", "Long-Acting Insulin", "metabolic", 24.0, "hepatic", 0.0, ["Type 1 Diabetes", "Type 2 Diabetes"]),
    
    # Pain/Inflammation
    SeedDrug("Ibuprofen", "Ibuprofen", "5640", "NSAIDs", "musculoskeletal", 2.0, "hepatic", 1.0, ["Pain", "Inflammation", "Fever"]),
    SeedDrug("Naproxen", "Naproxen", "7258", "NSAIDs", "musculoskeletal", 14.0, "hepatic", 5.0, ["Pain", "Inflammation"]),
    SeedDrug("Meloxicam", "Meloxicam", "41493", "NSAIDs", "musculoskeletal", 20.0, "hepatic", 50.0, ["Osteoarthritis", "Rheumatoid Arthritis"]),
    SeedDrug("Acetaminophen", "Acetaminophen", "161", "Analgesics", "cns", 2.5, "hepatic", 3.0, ["Pain", "Fever"]),
    SeedDrug("Tramadol", "Tramadol", "10689", "Opioid Analgesics", "cns", 6.0, "hepatic", 30.0, ["Pain"], True),
    
    # CNS/Psychiatric
    SeedDrug("Sertraline", "Sertraline", "36437", "SSRIs", "cns", 26.0, "hepatic", 0.0, ["Depression", "Anxiety", "PTSD"]),
    SeedDrug("Escitalopram", "Escitalopram", "321988", "SSRIs", "cns", 30.0, "hepatic", 8.0, ["Depression", "Anxiety"]),
    SeedDrug("Fluoxetine", "Fluoxetine", "4493", "SSRIs", "cns", 72.0, "hepatic", 2.5, ["Depression", "OCD", "Panic"]),
    SeedDrug("Trazodone", "Trazodone", "10737", "SARIs", "cns", 7.0, "hepatic", 1.0, ["Depression", "Insomnia"]),
    SeedDrug("Alprazolam", "Alprazolam", "596", "Benzodiazepines", "cns", 11.0, "hepatic", 0.0, ["Anxiety", "Panic"], True),
    SeedDrug("Gabapentin", "Gabapentin", "25480", "Anticonvulsants", "cns", 6.0, "renal", 100.0, ["Neuropathic Pain", "Seizures"]),
    SeedDrug("Pregabalin", "Pregabalin", "187832", "Anticonvulsants", "cns", 6.0, "renal", 98.0, ["Neuropathic Pain", "Fibromyalgia"]),
    SeedDrug("Bupropion", "Bupropion", "42347", "NDRIs", "cns", 21.0, "hepatic", 0.5, ["Depression", "Smoking Cessation"]),
    SeedDrug("Duloxetine", "Duloxetine", "72625", "SNRIs", "cns", 12.0, "hepatic", 1.0, ["Depression", "Anxiety", "Neuropathic Pain"]),
    SeedDrug("Venlafaxine", "Venlafaxine", "39786", "SNRIs", "cns", 5.0, "hepatic", 5.0, ["Depression", "Anxiety"]),
    
    # Respiratory
    SeedDrug("Albuterol", "Albuterol", "435", "Beta-2 Agonists", "respiratory", 4.0, "hepatic", 30.0, ["Asthma", "COPD"]),
    SeedDrug("Fluticasone", "Fluticasone", "41126", "Inhaled Corticosteroids", "respiratory", 8.0, "hepatic", 0.0, ["Asthma", "COPD"]),
    SeedDrug("Montelukast", "Montelukast", "88249", "Leukotriene Inhibitors", "respiratory", 5.0, "hepatic", 0.0, ["Asthma", "Allergic Rhinitis"]),
    SeedDrug("Tiotropium", "Tiotropium", "274766", "Anticholinergics", "respiratory", 6.0, "renal", 74.0, ["COPD"]),
    
    # Gastrointestinal
    SeedDrug("Omeprazole", "Omeprazole", "7646", "PPIs", "gastrointestinal", 1.0, "hepatic", 20.0, ["GERD", "Peptic Ulcer"]),
    SeedDrug("Pantoprazole", "Pantoprazole", "40790", "PPIs", "gastrointestinal", 1.0, "hepatic", 18.0, ["GERD", "Erosive Esophagitis"]),
    SeedDrug("Esomeprazole", "Esomeprazole", "283742", "PPIs", "gastrointestinal", 1.3, "hepatic", 20.0, ["GERD"]),
    SeedDrug("Famotidine", "Famotidine", "4278", "H2 Blockers", "gastrointestinal", 3.0, "renal", 70.0, ["GERD", "Peptic Ulcer"]),
    SeedDrug("Ondansetron", "Ondansetron", "26225", "5-HT3 Antagonists", "gastrointestinal", 4.0, "hepatic", 5.0, ["Nausea", "Vomiting"]),
    
    # Antimicrobials
    SeedDrug("Amoxicillin", "Amoxicillin", "723", "Penicillins", "antimicrobial", 1.0, "renal", 60.0, ["Bacterial Infections"]),
    SeedDrug("Azithromycin", "Azithromycin", "18631", "Macrolides", "antimicrobial", 68.0, "hepatic", 6.0, ["Bacterial Infections", "Respiratory Infections"]),
    SeedDrug("Ciprofloxacin", "Ciprofloxacin", "2551", "Fluoroquinolones", "antimicrobial", 4.0, "renal", 45.0, ["Bacterial Infections"], True),
    SeedDrug("Doxycycline", "Doxycycline", "3640", "Tetracyclines", "antimicrobial", 18.0, "hepatic", 40.0, ["Bacterial Infections", "Acne"]),
    SeedDrug("Sulfamethoxazole-Trimethoprim", "Sulfamethoxazole", "10831", "Sulfonamides", "antimicrobial", 10.0, "renal", 60.0, ["Bacterial Infections", "UTI"]),
    
    # Misc
    SeedDrug("Prednisone", "Prednisone", "8640", "Corticosteroids", "immunologic", 3.0, "hepatic", 20.0, ["Inflammation", "Autoimmune Conditions"]),
    SeedDrug("Aspirin", "Aspirin", "1191", "Salicylates", "hematologic", 0.25, "hepatic", 1.0, ["Cardiovascular Prevention", "Pain"]),
    SeedDrug("Allopurinol", "Allopurinol", "519", "Xanthine Oxidase Inhibitors", "musculoskeletal", 2.0, "renal", 80.0, ["Gout"]),
    SeedDrug("Tamsulosin", "Tamsulosin", "77492", "Alpha Blockers", "other", 10.0, "hepatic", 10.0, ["BPH"]),
    SeedDrug("Finasteride", "Finasteride", "72236", "5-Alpha Reductase Inhibitors", "endocrine", 6.0, "hepatic", 0.0, ["BPH", "Hair Loss"]),
    SeedDrug("Cyclobenzaprine", "Cyclobenzaprine", "3112", "Muscle Relaxants", "musculoskeletal", 18.0, "hepatic", 0.0, ["Muscle Spasms"]),
]

# Drug Classes with Effects
DRUG_CLASSES: List[Dict[str, Any]] = [
    {
        "name": "ACE Inhibitors",
        "category": "cardiovascular",
        "mechanism": "Inhibits angiotensin-converting enzyme, reducing angiotensin II production",
        "primary_effect": "Vasodilation and blood pressure reduction",
        "effects": [
            {"biomarker": "bp_systolic", "direction": "decrease", "magnitude": 10.0, "unit": "mmHg"},
            {"biomarker": "bp_diastolic", "direction": "decrease", "magnitude": 5.0, "unit": "mmHg"},
        ]
    },
    {
        "name": "ARBs",
        "category": "cardiovascular",
        "mechanism": "Blocks angiotensin II type 1 receptors",
        "primary_effect": "Vasodilation and blood pressure reduction",
        "effects": [
            {"biomarker": "bp_systolic", "direction": "decrease", "magnitude": 8.0, "unit": "mmHg"},
            {"biomarker": "bp_diastolic", "direction": "decrease", "magnitude": 4.0, "unit": "mmHg"},
        ]
    },
    {
        "name": "Beta Blockers",
        "category": "cardiovascular",
        "mechanism": "Blocks beta-adrenergic receptors",
        "primary_effect": "Reduces heart rate and blood pressure",
        "effects": [
            {"biomarker": "heart_rate", "direction": "decrease", "magnitude": 15.0, "unit": "bpm"},
            {"biomarker": "bp_systolic", "direction": "decrease", "magnitude": 8.0, "unit": "mmHg"},
        ]
    },
    {
        "name": "Statins",
        "category": "cardiovascular",
        "mechanism": "Inhibits HMG-CoA reductase, reducing cholesterol synthesis",
        "primary_effect": "Lowers LDL cholesterol",
        "effects": [
            {"biomarker": "ldl_cholesterol", "direction": "decrease", "magnitude": 35.0, "unit": "percent"},
            {"biomarker": "total_cholesterol", "direction": "decrease", "magnitude": 25.0, "unit": "percent"},
        ]
    },
    {
        "name": "Biguanides",
        "category": "metabolic",
        "mechanism": "Reduces hepatic glucose production and improves insulin sensitivity",
        "primary_effect": "Lowers blood glucose",
        "effects": [
            {"biomarker": "fasting_glucose", "direction": "decrease", "magnitude": 25.0, "unit": "mg/dL"},
            {"biomarker": "hba1c", "direction": "decrease", "magnitude": 1.5, "unit": "percent"},
        ]
    },
    {
        "name": "SSRIs",
        "category": "cns",
        "mechanism": "Selectively inhibits serotonin reuptake",
        "primary_effect": "Increases serotonin availability",
        "effects": []  # Effects are primarily subjective (mood)
    },
    {
        "name": "PPIs",
        "category": "gastrointestinal",
        "mechanism": "Irreversibly inhibits H+/K+ ATPase (proton pump)",
        "primary_effect": "Reduces gastric acid secretion",
        "effects": [
            {"biomarker": "gastric_ph", "direction": "increase", "magnitude": 2.0, "unit": "pH"},
        ]
    },
    {
        "name": "Thiazide Diuretics",
        "category": "cardiovascular",
        "mechanism": "Inhibits sodium-chloride symporter in distal tubule",
        "primary_effect": "Increases urine output, reduces blood pressure",
        "effects": [
            {"biomarker": "bp_systolic", "direction": "decrease", "magnitude": 12.0, "unit": "mmHg"},
            {"biomarker": "potassium", "direction": "decrease", "magnitude": 0.5, "unit": "mEq/L"},
        ]
    },
    {
        "name": "Loop Diuretics",
        "category": "cardiovascular",
        "mechanism": "Inhibits NKCC2 in thick ascending loop of Henle",
        "primary_effect": "Potent diuresis",
        "effects": [
            {"biomarker": "weight", "direction": "decrease", "magnitude": 2.0, "unit": "kg"},
            {"biomarker": "potassium", "direction": "decrease", "magnitude": 0.8, "unit": "mEq/L"},
        ]
    },
    {
        "name": "NSAIDs",
        "category": "musculoskeletal",
        "mechanism": "Inhibits cyclooxygenase (COX-1 and COX-2)",
        "primary_effect": "Reduces inflammation and pain",
        "effects": []
    },
]

# Common Contraindications
CONTRAINDICATIONS: List[Dict[str, Any]] = [
    {
        "item1_type": "drug", "item1": "Warfarin",
        "item2_type": "drug", "item2": "Aspirin",
        "severity": "moderate",
        "mechanism": "Both drugs affect hemostasis through different mechanisms",
        "clinical_effect": "Increased risk of bleeding",
        "recommendation": "Monitor for signs of bleeding; consider gastroprotection",
        "guideline": "CHEST Guidelines 2012"
    },
    {
        "item1_type": "drug_class", "item1": "ACE Inhibitors",
        "item2_type": "drug_class", "item2": "ARBs",
        "severity": "absolute",
        "mechanism": "Dual RAAS blockade",
        "clinical_effect": "Hyperkalemia, hypotension, renal impairment",
        "recommendation": "Do not use together",
        "guideline": "ONTARGET Trial 2008"
    },
    {
        "item1_type": "drug_class", "item1": "NSAIDs",
        "item2_type": "drug_class", "item2": "ACE Inhibitors",
        "severity": "moderate",
        "mechanism": "NSAIDs reduce prostaglandin-mediated renal blood flow",
        "clinical_effect": "Reduced antihypertensive effect, acute kidney injury risk",
        "recommendation": "Monitor blood pressure and renal function",
        "guideline": "AHA/ACC Guidelines"
    },
    {
        "item1_type": "drug", "item1": "Metformin",
        "item2_type": "condition", "item2": "Renal Impairment",
        "severity": "moderate",
        "mechanism": "Metformin is renally cleared; accumulation increases lactic acidosis risk",
        "clinical_effect": "Lactic acidosis",
        "recommendation": "Contraindicated if eGFR < 30; reduce dose if 30-45",
        "guideline": "FDA Label 2016"
    },
    {
        "item1_type": "drug", "item1": "Simvastatin",
        "item2_type": "drug", "item2": "Amiodarone",
        "severity": "absolute",
        "mechanism": "CYP3A4 inhibition increases statin concentration",
        "clinical_effect": "Increased risk of rhabdomyolysis",
        "recommendation": "Do not exceed Simvastatin 20mg with Amiodarone",
        "guideline": "FDA Safety Communication 2011"
    },
    {
        "item1_type": "drug_class", "item1": "SSRIs",
        "item2_type": "drug_class", "item2": "MAOIs",
        "severity": "absolute",
        "mechanism": "Excessive serotonergic activity",
        "clinical_effect": "Serotonin syndrome (potentially fatal)",
        "recommendation": "Never use together; 14-day washout required",
        "guideline": "FDA Black Box Warning"
    },
    {
        "item1_type": "drug", "item1": "Ciprofloxacin",
        "item2_type": "drug", "item2": "Theophylline",
        "severity": "moderate",
        "mechanism": "CYP1A2 inhibition increases theophylline levels",
        "clinical_effect": "Theophylline toxicity (seizures, arrhythmias)",
        "recommendation": "Monitor theophylline levels; reduce dose by 50%",
        "guideline": "Clinical Pharmacology Guidelines"
    },
]


async def seed_database(db_url: str):
    """
    Seed the database with Top 200 drugs, classes, and contraindications.
    """
    from human_digital_twin.shared.clinical_knowledge_models import (
        DrugKnowledge, DrugClass, DrugClassEffect, Contraindication,
        DrugClassCategory, ContraindicationSeverity, EvidenceLevel
    )
    from human_digital_twin.shared.database import Base
    
    engine = create_async_engine(db_url)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    
    async with engine.begin() as conn:
        # Create tables if they don't exist
        await conn.run_sync(Base.metadata.create_all)
    
    async with async_session() as session:
        # Seed Drug Classes
        logger.info("Seeding drug classes...")
        class_map = {}
        
        for dc in DRUG_CLASSES:
            existing = await session.execute(
                select(DrugClass).where(DrugClass.name == dc["name"])
            )
            if existing.scalar_one_or_none():
                continue
                
            drug_class = DrugClass(
                name=dc["name"],
                category=DrugClassCategory(dc["category"]),
                mechanism_of_action=dc["mechanism"],
                primary_effect=dc["primary_effect"],
                source="Clinical Pharmacology Guidelines",
                evidence_level=EvidenceLevel.A
            )
            session.add(drug_class)
            class_map[dc["name"]] = drug_class
        
        await session.commit()
        logger.info(f"Seeded {len(DRUG_CLASSES)} drug classes")
        
        # Refresh class_map with committed IDs
        for name in class_map:
            result = await session.execute(
                select(DrugClass).where(DrugClass.name == name)
            )
            class_map[name] = result.scalar_one()
        
        # Seed Drugs
        logger.info("Seeding top drugs...")
        for drug in TOP_DRUGS:
            existing = await session.execute(
                select(DrugKnowledge).where(DrugKnowledge.rxcui == drug.rxcui)
            )
            if existing.scalar_one_or_none():
                continue
            
            drug_class = class_map.get(drug.drug_class)
            
            drug_knowledge = DrugKnowledge(
                rxcui=drug.rxcui,
                name=drug.name,
                generic_name=drug.generic_name,
                drug_class_id=drug_class.id if drug_class else None,
                half_life_hours=drug.half_life_hours,
                primary_metabolism=drug.primary_metabolism,
                renal_clearance_percent=drug.renal_clearance_percent,
                indications=drug.indications,
                black_box_warning=drug.black_box_warning,
                source="RxNorm/FDA"
            )
            session.add(drug_knowledge)
        
        await session.commit()
        logger.info(f"Seeded {len(TOP_DRUGS)} drugs")
        
        # Seed Contraindications
        logger.info("Seeding contraindications...")
        for ci in CONTRAINDICATIONS:
            existing = await session.execute(
                select(Contraindication).where(
                    Contraindication.item1_identifier == ci["item1"],
                    Contraindication.item2_identifier == ci["item2"]
                )
            )
            if existing.scalar_one_or_none():
                continue
            
            contraindication = Contraindication(
                item1_type=ci["item1_type"],
                item1_identifier=ci["item1"],
                item2_type=ci["item2_type"],
                item2_identifier=ci["item2"],
                severity=ContraindicationSeverity(ci["severity"]),
                mechanism=ci["mechanism"],
                clinical_effect=ci["clinical_effect"],
                recommendation=ci["recommendation"],
                guideline_reference=ci["guideline"],
                evidence_level=EvidenceLevel.A
            )
            session.add(contraindication)
        
        await session.commit()
        logger.info(f"Seeded {len(CONTRAINDICATIONS)} contraindications")
        
        logger.info("Database seeding complete!")


if __name__ == "__main__":
    import sys
    
    # Default to SQLite for local development
    db_url = sys.argv[1] if len(sys.argv) > 1 else "sqlite+aiosqlite:///human_twin.db"
    
    asyncio.run(seed_database(db_url))
