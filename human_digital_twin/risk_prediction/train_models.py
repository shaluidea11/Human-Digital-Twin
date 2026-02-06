"""
AI Risk Model Training Script.
Trains machine learning models for health risk prediction using synthetic data.
"""
import os
import sys
import json
import pickle
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Tuple

import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
from sklearn.pipeline import Pipeline

# Ensure parent directory is in path
sys.path.insert(0, str(Path(__file__).parent.parent))

MODELS_DIR = Path(__file__).parent / "trained_models"
MODELS_DIR.mkdir(exist_ok=True)


def generate_synthetic_diabetes_data(n_samples: int = 5000) -> Tuple[np.ndarray, np.ndarray]:
    """
    Generate synthetic diabetes risk training data.
    Based on Pima Indians Diabetes Dataset patterns and clinical guidelines.
    Generates balanced classes explicitly.
    """
    np.random.seed(42)
    
    # Generate half positive, half negative samples for balance
    n_positive = n_samples // 2
    n_negative = n_samples - n_positive
    
    data = []
    labels = []
    
    # Generate POSITIVE cases (high diabetes risk)
    for _ in range(n_positive):
        # Higher risk factor values
        age = np.random.randint(45, 80)
        bmi = np.random.normal(32, 5)  # Higher BMI
        bmi = max(25, min(50, bmi))
        
        fasting_glucose = np.random.normal(130, 25)  # Elevated
        fasting_glucose = max(100, min(250, fasting_glucose))
        
        hba1c = np.random.normal(6.5, 1.0)  # Elevated
        hba1c = max(5.5, min(14.0, hba1c))
        
        family_history = np.random.choice([0, 1], p=[0.4, 0.6])  # More likely
        hypertension = np.random.choice([0, 1], p=[0.5, 0.5])  # More likely
        physical_activity = np.random.randint(0, 3)  # Less activity
        
        data.append([age, bmi, fasting_glucose, hba1c, family_history, hypertension, physical_activity])
        labels.append(1)
    
    # Generate NEGATIVE cases (low diabetes risk)
    for _ in range(n_negative):
        # Lower risk factor values
        age = np.random.randint(20, 55)
        bmi = np.random.normal(23, 3)  # Normal BMI
        bmi = max(18, min(28, bmi))
        
        fasting_glucose = np.random.normal(90, 10)  # Normal
        fasting_glucose = max(70, min(100, fasting_glucose))
        
        hba1c = np.random.normal(5.2, 0.3)  # Normal
        hba1c = max(4.0, min(5.7, hba1c))
        
        family_history = np.random.choice([0, 1], p=[0.85, 0.15])  # Less likely
        hypertension = np.random.choice([0, 1], p=[0.9, 0.1])  # Less likely
        physical_activity = np.random.randint(4, 8)  # More activity
        
        data.append([age, bmi, fasting_glucose, hba1c, family_history, hypertension, physical_activity])
        labels.append(0)
    
    # Shuffle the data
    combined = list(zip(data, labels))
    np.random.shuffle(combined)
    data, labels = zip(*combined)
    
    return np.array(data), np.array(labels)


def generate_synthetic_cardiovascular_data(n_samples: int = 5000) -> Tuple[np.ndarray, np.ndarray]:
    """
    Generate synthetic cardiovascular risk training data.
    Based on Framingham Risk Score patterns. Generates balanced classes.
    """
    np.random.seed(43)
    
    n_positive = n_samples // 2
    n_negative = n_samples - n_positive
    
    data = []
    labels = []
    
    # Generate POSITIVE cases (high CVD risk)
    for _ in range(n_positive):
        age = np.random.randint(55, 80)  # Older
        gender = np.random.choice([0, 1], p=[0.4, 0.6])  # More males
        systolic_bp = np.random.normal(150, 15)  # Elevated
        systolic_bp = max(130, min(200, systolic_bp))
        total_cholesterol = np.random.normal(250, 30)  # High
        total_cholesterol = max(200, min(350, total_cholesterol))
        hdl = np.random.normal(35, 8)  # Low HDL
        hdl = max(20, min(50, hdl))
        ldl = np.random.normal(170, 25)  # High LDL
        ldl = max(130, min(250, ldl))
        is_smoker = np.random.choice([0, 1], p=[0.5, 0.5])  # More smokers
        has_diabetes = np.random.choice([0, 1], p=[0.6, 0.4])  # More diabetes
        
        data.append([age, gender, systolic_bp, total_cholesterol, hdl, ldl, is_smoker, has_diabetes])
        labels.append(1)
    
    # Generate NEGATIVE cases (low CVD risk)
    for _ in range(n_negative):
        age = np.random.randint(30, 55)  # Younger
        gender = np.random.choice([0, 1])
        systolic_bp = np.random.normal(115, 10)  # Normal
        systolic_bp = max(90, min(125, systolic_bp))
        total_cholesterol = np.random.normal(180, 20)  # Normal
        total_cholesterol = max(130, min(200, total_cholesterol))
        hdl = np.random.normal(60, 10)  # Good HDL
        hdl = max(45, min(90, hdl))
        ldl = np.random.normal(100, 15)  # Normal LDL
        ldl = max(60, min(130, ldl))
        is_smoker = np.random.choice([0, 1], p=[0.9, 0.1])  # Few smokers
        has_diabetes = np.random.choice([0, 1], p=[0.95, 0.05])  # Few diabetics
        
        data.append([age, gender, systolic_bp, total_cholesterol, hdl, ldl, is_smoker, has_diabetes])
        labels.append(0)
    
    combined = list(zip(data, labels))
    np.random.shuffle(combined)
    data, labels = zip(*combined)
    
    return np.array(data), np.array(labels)


def generate_synthetic_deficiency_data(n_samples: int = 3000) -> Tuple[np.ndarray, np.ndarray]:
    """
    Generate synthetic vitamin D deficiency training data. Generates balanced classes.
    """
    np.random.seed(44)
    
    n_positive = n_samples // 2
    n_negative = n_samples - n_positive
    
    data = []
    labels = []
    
    # Generate POSITIVE cases (vitamin D deficient)
    for _ in range(n_positive):
        age = np.random.randint(40, 80)
        bmi = np.random.normal(32, 5)  # Higher BMI
        bmi = max(25, min(50, bmi))
        sun_exposure = np.random.randint(0, 2)  # Low sun
        diet_quality = np.random.randint(0, 2)  # Poor diet
        latitude_factor = np.random.choice([1, 2], p=[0.4, 0.6])  # Higher latitude
        vitamin_d_level = np.random.normal(20, 6)  # Deficient (<30)
        vitamin_d_level = max(5, min(29, vitamin_d_level))
        
        data.append([age, bmi, sun_exposure, diet_quality, vitamin_d_level, latitude_factor])
        labels.append(1)
    
    # Generate NEGATIVE cases (sufficient vitamin D)
    for _ in range(n_negative):
        age = np.random.randint(18, 60)
        bmi = np.random.normal(24, 3)  # Normal BMI
        bmi = max(18, min(28, bmi))
        sun_exposure = np.random.randint(2, 5)  # Good sun
        diet_quality = np.random.randint(2, 5)  # Good diet
        latitude_factor = np.random.choice([0, 1], p=[0.6, 0.4])  # Lower latitude
        vitamin_d_level = np.random.normal(50, 12)  # Sufficient (>30)
        vitamin_d_level = max(30, min(100, vitamin_d_level))
        
        data.append([age, bmi, sun_exposure, diet_quality, vitamin_d_level, latitude_factor])
        labels.append(0)
    
    combined = list(zip(data, labels))
    np.random.shuffle(combined)
    data, labels = zip(*combined)
    
    return np.array(data), np.array(labels)


def train_and_save_model(
    X: np.ndarray, 
    y: np.ndarray, 
    model_name: str,
    feature_names: list
) -> Dict[str, Any]:
    """Train model and save to disk."""
    
    print(f"\n{'='*60}")
    print(f"Training {model_name} Model")
    print(f"{'='*60}")
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    print(f"Training samples: {len(X_train)}, Test samples: {len(X_test)}")
    print(f"Class distribution: {np.bincount(y)}")
    
    # Create pipeline with scaling + classifier
    models = {
        "gradient_boosting": Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", GradientBoostingClassifier(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=5,
                random_state=42
            ))
        ]),
        "random_forest": Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42
            ))
        ]),
        "logistic_regression": Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", LogisticRegression(random_state=42, max_iter=1000))
        ])
    }
    
    best_model = None
    best_auc = 0
    best_model_name = ""
    results = {}
    
    for name, model in models.items():
        print(f"\n  Training {name}...")
        
        # Cross-validation
        cv_scores = cross_val_score(model, X_train, y_train, cv=5, scoring='roc_auc')
        print(f"    CV AUC: {cv_scores.mean():.4f} (+/- {cv_scores.std()*2:.4f})")
        
        # Fit on full training data
        model.fit(X_train, y_train)
        
        # Evaluate on test set
        y_pred = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]
        
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred)
        recall = recall_score(y_test, y_pred)
        f1 = f1_score(y_test, y_pred)
        auc = roc_auc_score(y_test, y_proba)
        
        results[name] = {
            "accuracy": round(accuracy, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "auc": round(auc, 4),
            "cv_auc_mean": round(cv_scores.mean(), 4),
            "cv_auc_std": round(cv_scores.std(), 4)
        }
        
        print(f"    Test Accuracy: {accuracy:.4f}")
        print(f"    Test AUC: {auc:.4f}")
        
        if auc > best_auc:
            best_auc = auc
            best_model = model
            best_model_name = name
    
    print(f"\n  Best Model: {best_model_name} (AUC: {best_auc:.4f})")
    
    # Save model
    model_path = MODELS_DIR / f"{model_name}_model.pkl"
    with open(model_path, "wb") as f:
        pickle.dump({
            "model": best_model,
            "model_type": best_model_name,
            "feature_names": feature_names,
            "metrics": results[best_model_name],
            "trained_at": datetime.now().isoformat(),
            "version": "1.0.0"
        }, f)
    
    print(f"  Model saved to: {model_path}")
    
    return {
        "model_name": model_name,
        "best_model_type": best_model_name,
        "metrics": results[best_model_name],
        "all_results": results,
        "model_path": str(model_path)
    }


def main():
    """Train all risk prediction models."""
    print("\n" + "="*60)
    print("  HUMAN DIGITAL TWIN - AI MODEL TRAINING")
    print("="*60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    all_results = {}
    
    # 1. Train Diabetes Risk Model
    print("\n[1/3] Generating Diabetes training data...")
    X_diabetes, y_diabetes = generate_synthetic_diabetes_data(5000)
    results = train_and_save_model(
        X_diabetes, y_diabetes,
        "diabetes_risk",
        ["age", "bmi", "fasting_glucose", "hba1c", "family_history", "hypertension", "physical_activity"]
    )
    all_results["diabetes"] = results
    
    # 2. Train Cardiovascular Risk Model
    print("\n[2/3] Generating Cardiovascular training data...")
    X_cardio, y_cardio = generate_synthetic_cardiovascular_data(5000)
    results = train_and_save_model(
        X_cardio, y_cardio,
        "cardiovascular_risk",
        ["age", "gender", "systolic_bp", "total_cholesterol", "hdl", "ldl", "is_smoker", "has_diabetes"]
    )
    all_results["cardiovascular"] = results
    
    # 3. Train Deficiency Risk Model (Vitamin D as example)
    print("\n[3/3] Generating Vitamin D Deficiency training data...")
    X_deficiency, y_deficiency = generate_synthetic_deficiency_data(3000)
    results = train_and_save_model(
        X_deficiency, y_deficiency,
        "vitamin_d_deficiency",
        ["age", "bmi", "sun_exposure", "diet_quality", "vitamin_d_level", "latitude_factor"]
    )
    all_results["vitamin_d_deficiency"] = results
    
    # Save summary
    summary_path = MODELS_DIR / "training_summary.json"
    with open(summary_path, "w") as f:
        json.dump({
            "trained_at": datetime.now().isoformat(),
            "models": all_results
        }, f, indent=2)
    
    print("\n" + "="*60)
    print("  TRAINING COMPLETE")
    print("="*60)
    print(f"\nModels saved to: {MODELS_DIR}")
    print(f"Summary saved to: {summary_path}")
    
    print("\n📊 Model Performance Summary:")
    for name, result in all_results.items():
        metrics = result["metrics"]
        print(f"\n  {name.upper()}:")
        print(f"    Model Type: {result['best_model_type']}")
        print(f"    AUC: {metrics['auc']:.4f}")
        print(f"    Accuracy: {metrics['accuracy']:.4f}")
        print(f"    F1 Score: {metrics['f1']:.4f}")
    
    print(f"\n✅ All models trained successfully!")
    return all_results


if __name__ == "__main__":
    main()
