"""
Risk Predictor - Orchestrates all risk prediction models.
"""
from datetime import datetime, timedelta
from typing import Dict, Any, List

from .diabetes_model import DiabetesRiskModel, RiskResult
from .cardiovascular_model import CardiovascularRiskModel
from .deficiency_model import DeficiencyRiskModel

from human_digital_twin.explanations.builder import ExplanationBuilder, explain_risk_prediction


class RiskPredictor:
    """
    Orchestrates all risk prediction models and generates comprehensive
    health risk assessments.
    """
    
    def __init__(self):
        self.diabetes_model = DiabetesRiskModel()
        self.cardiovascular_model = CardiovascularRiskModel()
        self.deficiency_model = DeficiencyRiskModel()
    
    async def assess_all_risks(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Run all risk assessments for a patient.
        
        Returns comprehensive risk profile with overall health score.
        """
        risks = []
        all_recommendations = []
        suggested_tests = []
        
        # Diabetes risk
        diabetes_risk = self.diabetes_model.predict(patient_data)
        diabetes_explanation = self._build_risk_explanation(
            risk_type="diabetes",
            display_name="Type 2 Diabetes",
            result=diabetes_risk,
            model_name=self.diabetes_model.model_name,
            model_version=self.diabetes_model.model_version,
            patient_data=patient_data
        )
        risks.append({
            "type": "diabetes",
            "display_name": "Type 2 Diabetes",
            "risk_level": diabetes_risk.risk_level,
            "probability": diabetes_risk.probability,
            "factors": diabetes_risk.factors,
            "recommendations": diabetes_risk.recommendations,
            "explanation": diabetes_explanation.to_dict()
        })
        all_recommendations.extend(diabetes_risk.recommendations)
        
        # Add suggested tests if high risk
        if diabetes_risk.probability > 0.3:
            suggested_tests.extend(["HbA1c", "Fasting Glucose", "Oral Glucose Tolerance Test"])
        
        # Cardiovascular risk
        cvd_risk = self.cardiovascular_model.predict(patient_data)
        cvd_explanation = self._build_risk_explanation(
            risk_type="cardiovascular",
            display_name="Cardiovascular Disease (10-year)",
            result=cvd_risk,
            model_name=self.cardiovascular_model.model_name,
            model_version=self.cardiovascular_model.model_version,
            patient_data=patient_data
        )
        risks.append({
            "type": "cardiovascular",
            "display_name": "Cardiovascular Disease (10-year)",
            "risk_level": cvd_risk.risk_level,
            "probability": cvd_risk.probability,
            "factors": cvd_risk.factors,
            "recommendations": cvd_risk.recommendations,
            "explanation": cvd_explanation.to_dict()
        })
        all_recommendations.extend(cvd_risk.recommendations)
        
        if cvd_risk.probability > 0.2:
            suggested_tests.extend(["Lipid Panel", "hs-CRP", "Coronary Calcium Score"])
        
        # Deficiency risks
        deficiency_risks = self.deficiency_model.predict(patient_data)
        for def_risk in deficiency_risks[:5]:  # Top 5 deficiency risks
            nutrient_name = def_risk.risk_type.replace("deficiency_", "").replace("_", " ").title()
            risks.append({
                "type": def_risk.risk_type,
                "display_name": f"{nutrient_name} Deficiency",
                "risk_level": def_risk.risk_level,
                "probability": def_risk.probability,
                "factors": def_risk.factors,
                "recommendations": def_risk.recommendations
            })
            all_recommendations.extend(def_risk.recommendations)
            
            # Suggest tests for high-risk deficiencies
            if def_risk.probability > 0.3:
                suggested_tests.append(f"{nutrient_name} Level")
        
        # Calculate overall health score (0-100)
        overall_score = self._calculate_health_score(risks)
        
        # Deduplicate recommendations
        unique_recommendations = list(dict.fromkeys(all_recommendations))
        unique_tests = list(dict.fromkeys(suggested_tests))
        
        return {
            "assessed_at": datetime.utcnow().isoformat(),
            "valid_until": (datetime.utcnow() + timedelta(days=30)).isoformat(),
            "overall_score": overall_score,
            "score_interpretation": self._interpret_score(overall_score),
            "risks": risks,
            "recommendations": unique_recommendations[:10],  # Top 10
            "suggested_tests": unique_tests[:8]  # Top 8
        }
    
    def _calculate_health_score(self, risks: List[Dict]) -> int:
        """
        Calculate overall health score from risk assessments.
        100 = optimal health, 0 = critical risks.
        """
        if not risks:
            return 75  # Default
        
        # Weight different risk types
        weights = {
            "diabetes": 0.25,
            "cardiovascular": 0.30,
        }
        
        total_weight = 0
        weighted_risk = 0
        
        for risk in risks:
            risk_type = risk["type"]
            probability = risk["probability"]
            
            # Get weight (deficiencies have lower weight)
            weight = weights.get(risk_type, 0.10)
            
            weighted_risk += probability * weight
            total_weight += weight
        
        if total_weight == 0:
            return 75
        
        average_risk = weighted_risk / total_weight
        score = int(100 * (1 - average_risk))
        
        return max(0, min(100, score))
    
    def _interpret_score(self, score: int) -> str:
        """Interpret the health score."""
        if score >= 85:
            return "Excellent health profile with minimal risk factors"
        elif score >= 70:
            return "Good health with some areas for improvement"
        elif score >= 50:
            return "Moderate health concerns requiring attention"
        elif score >= 30:
            return "Elevated health risks requiring medical consultation"
        else:
            return "Critical health concerns requiring immediate attention"
    
    async def predict_diabetes_risk(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get diabetes risk assessment only."""
        result = self.diabetes_model.predict(patient_data)
        return {
            "risk_type": "diabetes",
            "risk_level": result.risk_level,
            "probability": result.probability,
            "factors": result.factors,
            "recommendations": result.recommendations,
            "model_name": self.diabetes_model.model_name,
            "model_version": self.diabetes_model.model_version
        }
    
    async def predict_cardiovascular_risk(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get cardiovascular risk assessment only."""
        result = self.cardiovascular_model.predict(patient_data)
        return {
            "risk_type": "cardiovascular",
            "risk_level": result.risk_level,
            "probability": result.probability,
            "ten_year_risk_percent": round(result.probability * 100, 1),
            "factors": result.factors,
            "recommendations": result.recommendations,
            "model_name": self.cardiovascular_model.model_name,
            "model_version": self.cardiovascular_model.model_version
        }
    
    async def predict_deficiency_risks(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get deficiency risk assessments."""
        results = self.deficiency_model.predict(patient_data)
        return {
            "deficiencies": [
                {
                    "nutrient": r.risk_type.replace("deficiency_", "").replace("_", " ").title(),
                    "risk_level": r.risk_level,
                    "probability": r.probability,
                    "factors": r.factors,
                    "recommendations": r.recommendations
                }
                for r in results
            ],
            "model_name": self.deficiency_model.model_name,
            "model_version": self.deficiency_model.model_version
        }
    
    def _build_risk_explanation(
        self,
        risk_type: str,
        display_name: str,
        result,  # RiskResult
        model_name: str,
        model_version: str,
        patient_data: Dict[str, Any]
    ):
        """
        Build a causal explanation tree for a risk prediction.
        
        Returns:
            CausalExplanationTree with full provenance
        """
        import uuid
        risk_id = str(uuid.uuid4())
        
        builder = (
            ExplanationBuilder.for_risk(risk_id)
            .with_trigger(
                "Risk Assessment Performed",
                f"Automatic {display_name} risk assessment based on patient data",
                metadata={
                    "risk_type": risk_type,
                    "assessment_type": "comprehensive"
                }
            )
        )
        
        # Build mechanism based on risk level
        if result.risk_level == "high":
            mechanism_desc = f"High risk identified based on {len(result.factors)} contributing factors. Key concerns: {', '.join(result.factors[:3])}"
            confidence = 0.85
        elif result.risk_level == "moderate":
            mechanism_desc = f"Moderate risk identified. Contributing factors: {', '.join(result.factors[:3])}"
            confidence = 0.75
        else:
            mechanism_desc = f"Low risk identified. Some factors noted: {', '.join(result.factors[:2]) if result.factors else 'None significant'}"
            confidence = 0.9
        
        builder.with_mechanism(
            f"{display_name} Risk Assessment",
            mechanism_desc,
            confidence=confidence,
            mechanism_type="clinical"
        )
        
        # Add evidence from patient data
        from human_digital_twin.explanations.builder import DataPoint
        
        # Extract key patient data as evidence
        data_points = []
        key_fields = ['age', 'bmi', 'blood_pressure', 'cholesterol', 'glucose', 'hba1c', 'smoking', 'family_history']
        for field in key_fields:
            if field in patient_data:
                value = patient_data[field]
                if isinstance(value, dict):
                    data_points.append(DataPoint(name=field, value=str(value)))
                else:
                    data_points.append(DataPoint(name=field, value=value))
        
        if data_points:
            builder.add_evidence(
                title="Patient Data Used",
                description="Clinical data used in risk calculation",
                data_points=data_points,
                source="Patient Record"
            )
        
        # Add risk factors as evidence
        if result.factors:
            builder.add_evidence(
                title="Risk Factors Identified",
                description=f"{len(result.factors)} factors contributing to risk score",
                data_points=[DataPoint(name=f"factor_{i+1}", value=f) for i, f in enumerate(result.factors)],
                source=model_name
            )
        
        # Add recommendations as evidence
        if result.recommendations:
            builder.add_evidence(
                title="Recommendations",
                description="Suggested interventions to reduce risk",
                data_points=[DataPoint(name=f"rec_{i+1}", value=r) for i, r in enumerate(result.recommendations)],
                source=model_name
            )
        
        # Add affected model
        builder.add_affected_model(
            model_name=model_name,
            version=model_version,
            contribution=1.0,
            model_type="ml",
            description=f"Machine learning model for {display_name} risk prediction"
        )
        
        # Set uncertainty based on probability
        prob = result.probability
        builder.with_uncertainty(
            lower_bound=max(0, prob - 0.1),
            upper_bound=min(1, prob + 0.1),
            confidence_interval=0.95
        )
        
        builder.with_confidence(confidence)
        
        return builder.build()
