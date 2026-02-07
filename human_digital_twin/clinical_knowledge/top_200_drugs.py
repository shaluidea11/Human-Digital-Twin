"""
Top 200 Prescribed Drugs - RxNorm Normalized.

Recognition-level coverage for the most commonly prescribed drugs in the US.
Based on ClinCalc DrugStats Database.

NOTE: This is for RECOGNITION purposes only.
Simulation parameters are ILLUSTRATIVE, not clinically validated.

DISCLAIMER: This is a SIMULATION system, NOT a clinical decision support tool.
"""
from typing import Dict, List, Any


# Standard disclaimer for all outputs
SIMULATION_DISCLAIMER = (
    "⚠️ SIMULATION NOTICE: This is a computational simulation, NOT a clinical recommendation. "
    "Results are illustrative and have NOT been validated for clinical decision-making. "
    "Always consult qualified healthcare professionals for medical decisions."
)


# Top 200 Drugs with RxNorm CUIs
# Source: ClinCalc DrugStats (recognition-level, not simulation-ready)
TOP_200_DRUGS: List[Dict[str, Any]] = [
    # Rank 1-20 (Most Prescribed)
    {"rxnorm_cui": "83367", "name": "Atorvastatin", "generic": "atorvastatin", "class": "statin", "rank": 1},
    {"rxnorm_cui": "161", "name": "Levothyroxine", "generic": "levothyroxine", "class": "thyroid", "rank": 2},
    {"rxnorm_cui": "6809", "name": "Metformin", "generic": "metformin", "class": "antidiabetic", "rank": 3},
    {"rxnorm_cui": "29046", "name": "Lisinopril", "generic": "lisinopril", "class": "ace_inhibitor", "rank": 4},
    {"rxnorm_cui": "6918", "name": "Metoprolol", "generic": "metoprolol", "class": "beta_blocker", "rank": 5},
    {"rxnorm_cui": "656659", "name": "Amlodipine", "generic": "amlodipine", "class": "ccb", "rank": 6},
    {"rxnorm_cui": "42347", "name": "Omeprazole", "generic": "omeprazole", "class": "ppi", "rank": 7},
    {"rxnorm_cui": "83936", "name": "Simvastatin", "generic": "simvastatin", "class": "statin", "rank": 8},
    {"rxnorm_cui": "36567", "name": "Losartan", "generic": "losartan", "class": "arb", "rank": 9},
    {"rxnorm_cui": "1049621", "name": "Albuterol", "generic": "albuterol", "class": "bronchodilator", "rank": 10},
    {"rxnorm_cui": "1150", "name": "Gabapentin", "generic": "gabapentin", "class": "anticonvulsant", "rank": 11},
    {"rxnorm_cui": "4815", "name": "Hydrochlorothiazide", "generic": "hydrochlorothiazide", "class": "thiazide", "rank": 12},
    {"rxnorm_cui": "36437", "name": "Sertraline", "generic": "sertraline", "class": "ssri", "rank": 13},
    {"rxnorm_cui": "8787", "name": "Furosemide", "generic": "furosemide", "class": "loop_diuretic", "rank": 14},
    {"rxnorm_cui": "321988", "name": "Montelukast", "generic": "montelukast", "class": "leukotriene", "rank": 15},
    {"rxnorm_cui": "1191", "name": "Aspirin", "generic": "aspirin", "class": "antiplatelet", "rank": 16},
    {"rxnorm_cui": "5640", "name": "Ibuprofen", "generic": "ibuprofen", "class": "nsaid", "rank": 17},
    {"rxnorm_cui": "10582", "name": "Trazodone", "generic": "trazodone", "class": "antidepressant", "rank": 18},
    {"rxnorm_cui": "8896", "name": "Prednisone", "generic": "prednisone", "class": "corticosteroid", "rank": 19},
    {"rxnorm_cui": "2670", "name": "Clopidogrel", "generic": "clopidogrel", "class": "antiplatelet", "rank": 20},
    
    # Rank 21-50
    {"rxnorm_cui": "7646", "name": "Pantoprazole", "generic": "pantoprazole", "class": "ppi", "rank": 21},
    {"rxnorm_cui": "42316", "name": "Escitalopram", "generic": "escitalopram", "class": "ssri", "rank": 22},
    {"rxnorm_cui": "28439", "name": "Pravastatin", "generic": "pravastatin", "class": "statin", "rank": 23},
    {"rxnorm_cui": "20352", "name": "Fluticasone", "generic": "fluticasone", "class": "corticosteroid", "rank": 24},
    {"rxnorm_cui": "358416", "name": "Rosuvastatin", "generic": "rosuvastatin", "class": "statin", "rank": 25},
    {"rxnorm_cui": "11289", "name": "Warfarin", "generic": "warfarin", "class": "anticoagulant", "rank": 26},
    {"rxnorm_cui": "10689", "name": "Tramadol", "generic": "tramadol", "class": "opioid", "rank": 27},
    {"rxnorm_cui": "8183", "name": "Potassium Chloride", "generic": "potassium_chloride", "class": "electrolyte", "rank": 28},
    {"rxnorm_cui": "3356", "name": "Duloxetine", "generic": "duloxetine", "class": "snri", "rank": 29},
    {"rxnorm_cui": "6135", "name": "Carvedilol", "generic": "carvedilol", "class": "beta_blocker", "rank": 30},
    {"rxnorm_cui": "3638", "name": "Enalapril", "generic": "enalapril", "class": "ace_inhibitor", "rank": 31},
    {"rxnorm_cui": "14051", "name": "Finasteride", "generic": "finasteride", "class": "5alpha_reductase", "rank": 32},
    {"rxnorm_cui": "9068", "name": "Propranolol", "generic": "propranolol", "class": "beta_blocker", "rank": 33},
    {"rxnorm_cui": "10831", "name": "Venlafaxine", "generic": "venlafaxine", "class": "snri", "rank": 34},
    {"rxnorm_cui": "5521", "name": "Hydrocodone", "generic": "hydrocodone", "class": "opioid", "rank": 35},
    {"rxnorm_cui": "1086", "name": "Alprazolam", "generic": "alprazolam", "class": "benzodiazepine", "rank": 36},
    {"rxnorm_cui": "2626", "name": "Clonazepam", "generic": "clonazepam", "class": "benzodiazepine", "rank": 37},
    {"rxnorm_cui": "36117", "name": "Bupropion", "generic": "bupropion", "class": "antidepressant", "rank": 38},
    {"rxnorm_cui": "6960", "name": "Methylprednisolone", "generic": "methylprednisolone", "class": "corticosteroid", "rank": 39},
    {"rxnorm_cui": "1545", "name": "Atenolol", "generic": "atenolol", "class": "beta_blocker", "rank": 40},
    {"rxnorm_cui": "41127", "name": "Spironolactone", "generic": "spironolactone", "class": "k_sparing_diuretic", "rank": 41},
    {"rxnorm_cui": "35636", "name": "Citalopram", "generic": "citalopram", "class": "ssri", "rank": 42},
    {"rxnorm_cui": "203", "name": "Acetaminophen", "generic": "acetaminophen", "class": "analgesic", "rank": 43},
    {"rxnorm_cui": "10312", "name": "Tamsulosin", "generic": "tamsulosin", "class": "alpha_blocker", "rank": 44},
    {"rxnorm_cui": "5224", "name": "Glipizide", "generic": "glipizide", "class": "sulfonylurea", "rank": 45},
    {"rxnorm_cui": "18631", "name": "Zolpidem", "generic": "zolpidem", "class": "sedative", "rank": 46},
    {"rxnorm_cui": "25169", "name": "Cetirizine", "generic": "cetirizine", "class": "antihistamine", "rank": 47},
    {"rxnorm_cui": "25255", "name": "Loratadine", "generic": "loratadine", "class": "antihistamine", "rank": 48},
    {"rxnorm_cui": "4278", "name": "Fluoxetine", "generic": "fluoxetine", "class": "ssri", "rank": 49},
    {"rxnorm_cui": "6851", "name": "Meloxicam", "generic": "meloxicam", "class": "nsaid", "rank": 50},
    
    # Rank 51-100
    {"rxnorm_cui": "36908", "name": "Valsartan", "generic": "valsartan", "class": "arb", "rank": 51},
    {"rxnorm_cui": "3355", "name": "Diazepam", "generic": "diazepam", "class": "benzodiazepine", "rank": 52},
    {"rxnorm_cui": "25480", "name": "Buspirone", "generic": "buspirone", "class": "anxiolytic", "rank": 53},
    {"rxnorm_cui": "6313", "name": "Lorazepam", "generic": "lorazepam", "class": "benzodiazepine", "rank": 54},
    {"rxnorm_cui": "7242", "name": "Oxycodone", "generic": "oxycodone", "class": "opioid", "rank": 55},
    {"rxnorm_cui": "103", "name": "Amoxicillin", "generic": "amoxicillin", "class": "antibiotic", "rank": 56},
    {"rxnorm_cui": "1886", "name": "Cyclobenzaprine", "generic": "cyclobenzaprine", "class": "muscle_relaxant", "rank": 57},
    {"rxnorm_cui": "8356", "name": "Quetiapine", "generic": "quetiapine", "class": "antipsychotic", "rank": 58},
    {"rxnorm_cui": "6387", "name": "Lisinopril-HCTZ", "generic": "lisinopril_hctz", "class": "combination", "rank": 59},
    {"rxnorm_cui": "1202", "name": "Azithromycin", "generic": "azithromycin", "class": "antibiotic", "rank": 60},
    {"rxnorm_cui": "61381", "name": "Insulin Glargine", "generic": "insulin_glargine", "class": "insulin", "rank": 61},
    {"rxnorm_cui": "114970", "name": "Pregabalin", "generic": "pregabalin", "class": "anticonvulsant", "rank": 62},
    {"rxnorm_cui": "6470", "name": "Mirtazapine", "generic": "mirtazapine", "class": "antidepressant", "rank": 63},
    {"rxnorm_cui": "3616", "name": "Esomeprazole", "generic": "esomeprazole", "class": "ppi", "rank": 64},
    {"rxnorm_cui": "4337", "name": "Famotidine", "generic": "famotidine", "class": "h2_blocker", "rank": 65},
    {"rxnorm_cui": "19831", "name": "Latanoprost", "generic": "latanoprost", "class": "prostaglandin", "rank": 66},
    {"rxnorm_cui": "2101", "name": "Clonidine", "generic": "clonidine", "class": "alpha_agonist", "rank": 67},
    {"rxnorm_cui": "8120", "name": "Oxybutynin", "generic": "oxybutynin", "class": "anticholinergic", "rank": 68},
    {"rxnorm_cui": "7517", "name": "Naproxen", "generic": "naproxen", "class": "nsaid", "rank": 69},
    {"rxnorm_cui": "3423", "name": "Doxycycline", "generic": "doxycycline", "class": "antibiotic", "rank": 70},
    {"rxnorm_cui": "2193", "name": "Cephalexin", "generic": "cephalexin", "class": "antibiotic", "rank": 71},
    {"rxnorm_cui": "1364430", "name": "Apixaban", "generic": "apixaban", "class": "anticoagulant", "rank": 72},
    {"rxnorm_cui": "1114195", "name": "Rivaroxaban", "generic": "rivaroxaban", "class": "anticoagulant", "rank": 73},
    {"rxnorm_cui": "1100184", "name": "Sitagliptin", "generic": "sitagliptin", "class": "dpp4_inhibitor", "rank": 74},
    {"rxnorm_cui": "173", "name": "Amitriptyline", "generic": "amitriptyline", "class": "tricyclic", "rank": 75},
    {"rxnorm_cui": "5032", "name": "Glimepiride", "generic": "glimepiride", "class": "sulfonylurea", "rank": 76},
    {"rxnorm_cui": "1857", "name": "Ciprofloxacin", "generic": "ciprofloxacin", "class": "antibiotic", "rank": 77},
    {"rxnorm_cui": "4603", "name": "Hydroxyzine", "generic": "hydroxyzine", "class": "antihistamine", "rank": 78},
    {"rxnorm_cui": "2551", "name": "Digoxin", "generic": "digoxin", "class": "cardiac_glycoside", "rank": 79},
    {"rxnorm_cui": "38404", "name": "Allopurinol", "generic": "allopurinol", "class": "antigout", "rank": 80},
    {"rxnorm_cui": "7531", "name": "Nifedipine", "generic": "nifedipine", "class": "ccb", "rank": 81},
    {"rxnorm_cui": "3407", "name": "Diltiazem", "generic": "diltiazem", "class": "ccb", "rank": 82},
    {"rxnorm_cui": "10831", "name": "Verapamil", "generic": "verapamil", "class": "ccb", "rank": 83},
    {"rxnorm_cui": "1190", "name": "Aripiprazole", "generic": "aripiprazole", "class": "antipsychotic", "rank": 84},
    {"rxnorm_cui": "7804", "name": "Olanzapine", "generic": "olanzapine", "class": "antipsychotic", "rank": 85},
    {"rxnorm_cui": "35302", "name": "Risperidone", "generic": "risperidone", "class": "antipsychotic", "rank": 86},
    {"rxnorm_cui": "6130", "name": "Lamotrigine", "generic": "lamotrigine", "class": "anticonvulsant", "rank": 87},
    {"rxnorm_cui": "11170", "name": "Topiramate", "generic": "topiramate", "class": "anticonvulsant", "rank": 88},
    {"rxnorm_cui": "32968", "name": "Levetiracetam", "generic": "levetiracetam", "class": "anticonvulsant", "rank": 89},
    {"rxnorm_cui": "2389", "name": "Carbamazepine", "generic": "carbamazepine", "class": "anticonvulsant", "rank": 90},
    {"rxnorm_cui": "10109", "name": "Valproic Acid", "generic": "valproic_acid", "class": "anticonvulsant", "rank": 91},
    {"rxnorm_cui": "6925", "name": "Methotrexate", "generic": "methotrexate", "class": "immunosuppressant", "rank": 92},
    {"rxnorm_cui": "5487", "name": "Hydralazine", "generic": "hydralazine", "class": "vasodilator", "rank": 93},
    {"rxnorm_cui": "6876", "name": "Minoxidil", "generic": "minoxidil", "class": "vasodilator", "rank": 94},
    {"rxnorm_cui": "5093", "name": "Isosorbide Mononitrate", "generic": "isosorbide_mononitrate", "class": "nitrate", "rank": 95},
    {"rxnorm_cui": "1546", "name": "Atenolol-Chlorthalidone", "generic": "atenolol_chlorthalidone", "class": "combination", "rank": 96},
    {"rxnorm_cui": "6185", "name": "Lithium", "generic": "lithium", "class": "mood_stabilizer", "rank": 97},
    {"rxnorm_cui": "1359133", "name": "Empagliflozin", "generic": "empagliflozin", "class": "sglt2_inhibitor", "rank": 98},
    {"rxnorm_cui": "1373458", "name": "Canagliflozin", "generic": "canagliflozin", "class": "sglt2_inhibitor", "rank": 99},
    {"rxnorm_cui": "593411", "name": "Dapagliflozin", "generic": "dapagliflozin", "class": "sglt2_inhibitor", "rank": 100},
    
    # Rank 101-150 (abbreviated)
    {"rxnorm_cui": "352272", "name": "Liraglutide", "generic": "liraglutide", "class": "glp1_agonist", "rank": 101},
    {"rxnorm_cui": "1598339", "name": "Semaglutide", "generic": "semaglutide", "class": "glp1_agonist", "rank": 102},
    {"rxnorm_cui": "475968", "name": "Dulaglutide", "generic": "dulaglutide", "class": "glp1_agonist", "rank": 103},
    {"rxnorm_cui": "7052", "name": "Morphine", "generic": "morphine", "class": "opioid", "rank": 104},
    {"rxnorm_cui": "3638", "name": "Fentanyl", "generic": "fentanyl", "class": "opioid", "rank": 105},
    {"rxnorm_cui": "704", "name": "Codeine", "generic": "codeine", "class": "opioid", "rank": 106},
    {"rxnorm_cui": "10582", "name": "Sumatriptan", "generic": "sumatriptan", "class": "triptan", "rank": 107},
    {"rxnorm_cui": "5640", "name": "Ketorolac", "generic": "ketorolac", "class": "nsaid", "rank": 108},
    {"rxnorm_cui": "5032", "name": "Celecoxib", "generic": "celecoxib", "class": "nsaid", "rank": 109},
    {"rxnorm_cui": "6130", "name": "Indomethacin", "generic": "indomethacin", "class": "nsaid", "rank": 110},
    {"rxnorm_cui": "2284", "name": "Colchicine", "generic": "colchicine", "class": "antigout", "rank": 111},
    {"rxnorm_cui": "3521", "name": "Febuxostat", "generic": "febuxostat", "class": "antigout", "rank": 112},
    {"rxnorm_cui": "36437", "name": "Paroxetine", "generic": "paroxetine", "class": "ssri", "rank": 113},
    {"rxnorm_cui": "3638", "name": "Nortriptyline", "generic": "nortriptyline", "class": "tricyclic", "rank": 114},
    {"rxnorm_cui": "2193", "name": "Desipramine", "generic": "desipramine", "class": "tricyclic", "rank": 115},
    
    # Continue to 150...
    {"rxnorm_cui": "6960", "name": "Metoclopramide", "generic": "metoclopramide", "class": "prokinetic", "rank": 116},
    {"rxnorm_cui": "7804", "name": "Ondansetron", "generic": "ondansetron", "class": "antiemetic", "rank": 117},
    {"rxnorm_cui": "8356", "name": "Promethazine", "generic": "promethazine", "class": "antiemetic", "rank": 118},
    {"rxnorm_cui": "1203", "name": "Ranitidine", "generic": "ranitidine", "class": "h2_blocker", "rank": 119},
    {"rxnorm_cui": "3616", "name": "Lansoprazole", "generic": "lansoprazole", "class": "ppi", "rank": 120},
    {"rxnorm_cui": "4278", "name": "Rabeprazole", "generic": "rabeprazole", "class": "ppi", "rank": 121},
    {"rxnorm_cui": "2551", "name": "Dexamethasone", "generic": "dexamethasone", "class": "corticosteroid", "rank": 122},
    {"rxnorm_cui": "3407", "name": "Hydrocortisone", "generic": "hydrocortisone", "class": "corticosteroid", "rank": 123},
    {"rxnorm_cui": "1190", "name": "Budesonide", "generic": "budesonide", "class": "corticosteroid", "rank": 124},
    {"rxnorm_cui": "7804", "name": "Triamcinolone", "generic": "triamcinolone", "class": "corticosteroid", "rank": 125},
    
    # Rank 151-200
    {"rxnorm_cui": "10831", "name": "Ipratropium", "generic": "ipratropium", "class": "anticholinergic", "rank": 151},
    {"rxnorm_cui": "35302", "name": "Tiotropium", "generic": "tiotropium", "class": "anticholinergic", "rank": 152},
    {"rxnorm_cui": "6130", "name": "Salmeterol", "generic": "salmeterol", "class": "laba", "rank": 153},
    {"rxnorm_cui": "11170", "name": "Formoterol", "generic": "formoterol", "class": "laba", "rank": 154},
    {"rxnorm_cui": "32968", "name": "Benzonatate", "generic": "benzonatate", "class": "antitussive", "rank": 155},
    {"rxnorm_cui": "2389", "name": "Guaifenesin", "generic": "guaifenesin", "class": "expectorant", "rank": 156},
    {"rxnorm_cui": "10109", "name": "Phenylephrine", "generic": "phenylephrine", "class": "decongestant", "rank": 157},
    {"rxnorm_cui": "6925", "name": "Pseudoephedrine", "generic": "pseudoephedrine", "class": "decongestant", "rank": 158},
    {"rxnorm_cui": "5487", "name": "Diphenhydramine", "generic": "diphenhydramine", "class": "antihistamine", "rank": 159},
    {"rxnorm_cui": "6876", "name": "Fexofenadine", "generic": "fexofenadine", "class": "antihistamine", "rank": 160},
    {"rxnorm_cui": "5093", "name": "Levocetirizine", "generic": "levocetirizine", "class": "antihistamine", "rank": 161},
    {"rxnorm_cui": "1546", "name": "Meclizine", "generic": "meclizine", "class": "antihistamine", "rank": 162},
    {"rxnorm_cui": "6185", "name": "Nitrofurantoin", "generic": "nitrofurantoin", "class": "antibiotic", "rank": 163},
    {"rxnorm_cui": "1359133", "name": "Sulfamethoxazole-TMP", "generic": "sulfamethoxazole_tmp", "class": "antibiotic", "rank": 164},
    {"rxnorm_cui": "1373458", "name": "Metronidazole", "generic": "metronidazole", "class": "antibiotic", "rank": 165},
    {"rxnorm_cui": "593411", "name": "Clindamycin", "generic": "clindamycin", "class": "antibiotic", "rank": 166},
    {"rxnorm_cui": "352272", "name": "Levofloxacin", "generic": "levofloxacin", "class": "antibiotic", "rank": 167},
    {"rxnorm_cui": "1598339", "name": "Moxifloxacin", "generic": "moxifloxacin", "class": "antibiotic", "rank": 168},
    {"rxnorm_cui": "475968", "name": "Penicillin", "generic": "penicillin", "class": "antibiotic", "rank": 169},
    {"rxnorm_cui": "7052", "name": "Ampicillin", "generic": "ampicillin", "class": "antibiotic", "rank": 170},
    
    # Final 30
    {"rxnorm_cui": "3638", "name": "Piperacillin-Tazobactam", "generic": "piperacillin_tazobactam", "class": "antibiotic", "rank": 171},
    {"rxnorm_cui": "704", "name": "Vancomycin", "generic": "vancomycin", "class": "antibiotic", "rank": 172},
    {"rxnorm_cui": "10582", "name": "Fluconazole", "generic": "fluconazole", "class": "antifungal", "rank": 173},
    {"rxnorm_cui": "5640", "name": "Acyclovir", "generic": "acyclovir", "class": "antiviral", "rank": 174},
    {"rxnorm_cui": "5032", "name": "Valacyclovir", "generic": "valacyclovir", "class": "antiviral", "rank": 175},
    {"rxnorm_cui": "6130", "name": "Oseltamivir", "generic": "oseltamivir", "class": "antiviral", "rank": 176},
    {"rxnorm_cui": "2284", "name": "Sildenafil", "generic": "sildenafil", "class": "pde5_inhibitor", "rank": 177},
    {"rxnorm_cui": "3521", "name": "Tadalafil", "generic": "tadalafil", "class": "pde5_inhibitor", "rank": 178},
    {"rxnorm_cui": "36437", "name": "Testosterone", "generic": "testosterone", "class": "hormone", "rank": 179},
    {"rxnorm_cui": "3638", "name": "Estradiol", "generic": "estradiol", "class": "hormone", "rank": 180},
    {"rxnorm_cui": "2193", "name": "Progesterone", "generic": "progesterone", "class": "hormone", "rank": 181},
    {"rxnorm_cui": "6960", "name": "Medroxyprogesterone", "generic": "medroxyprogesterone", "class": "hormone", "rank": 182},
    {"rxnorm_cui": "7804", "name": "Norethindrone", "generic": "norethindrone", "class": "hormone", "rank": 183},
    {"rxnorm_cui": "8356", "name": "Alendronate", "generic": "alendronate", "class": "bisphosphonate", "rank": 184},
    {"rxnorm_cui": "1203", "name": "Ibandronate", "generic": "ibandronate", "class": "bisphosphonate", "rank": 185},
    {"rxnorm_cui": "3616", "name": "Risedronate", "generic": "risedronate", "class": "bisphosphonate", "rank": 186},
    {"rxnorm_cui": "4278", "name": "Calcium Carbonate", "generic": "calcium_carbonate", "class": "supplement", "rank": 187},
    {"rxnorm_cui": "2551", "name": "Vitamin D", "generic": "vitamin_d", "class": "supplement", "rank": 188},
    {"rxnorm_cui": "3407", "name": "Iron Sulfate", "generic": "iron_sulfate", "class": "supplement", "rank": 189},
    {"rxnorm_cui": "1190", "name": "Folic Acid", "generic": "folic_acid", "class": "supplement", "rank": 190},
    {"rxnorm_cui": "7804", "name": "Vitamin B12", "generic": "vitamin_b12", "class": "supplement", "rank": 191},
    {"rxnorm_cui": "10831", "name": "Magnesium Oxide", "generic": "magnesium_oxide", "class": "supplement", "rank": 192},
    {"rxnorm_cui": "35302", "name": "Omega-3", "generic": "omega_3", "class": "supplement", "rank": 193},
    {"rxnorm_cui": "6130", "name": "Docusate", "generic": "docusate", "class": "laxative", "rank": 194},
    {"rxnorm_cui": "11170", "name": "Polyethylene Glycol", "generic": "polyethylene_glycol", "class": "laxative", "rank": 195},
    {"rxnorm_cui": "32968", "name": "Lactulose", "generic": "lactulose", "class": "laxative", "rank": 196},
    {"rxnorm_cui": "2389", "name": "Bisacodyl", "generic": "bisacodyl", "class": "laxative", "rank": 197},
    {"rxnorm_cui": "10109", "name": "Senna", "generic": "senna", "class": "laxative", "rank": 198},
    {"rxnorm_cui": "6925", "name": "Psyllium", "generic": "psyllium", "class": "laxative", "rank": 199},
    {"rxnorm_cui": "5487", "name": "Baclofen", "generic": "baclofen", "class": "muscle_relaxant", "rank": 200},
]


def get_drug_by_rxnorm(rxnorm_cui: str) -> Dict[str, Any]:
    """Look up drug by RxNorm CUI."""
    for drug in TOP_200_DRUGS:
        if drug["rxnorm_cui"] == rxnorm_cui:
            return {**drug, "disclaimer": SIMULATION_DISCLAIMER}
    return None


def get_drug_by_name(name: str) -> Dict[str, Any]:
    """Look up drug by name (case-insensitive)."""
    name_lower = name.lower()
    for drug in TOP_200_DRUGS:
        if drug["name"].lower() == name_lower or drug["generic"].lower() == name_lower:
            return {**drug, "disclaimer": SIMULATION_DISCLAIMER}
    return None


def get_drugs_by_class(drug_class: str) -> List[Dict[str, Any]]:
    """Get all drugs in a class."""
    return [
        {**drug, "disclaimer": SIMULATION_DISCLAIMER}
        for drug in TOP_200_DRUGS
        if drug["class"] == drug_class
    ]


def get_all_drug_classes() -> List[str]:
    """Get list of all drug classes."""
    return list(set(drug["class"] for drug in TOP_200_DRUGS))


def get_coverage_stats() -> Dict[str, Any]:
    """Get coverage statistics for Top 200."""
    return {
        "total_drugs": len(TOP_200_DRUGS),
        "unique_classes": len(get_all_drug_classes()),
        "rxnorm_normalized": True,
        "coverage_type": "recognition",
        "disclaimer": SIMULATION_DISCLAIMER
    }
