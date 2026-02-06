"""
Clinical PDF Report Generator.
Generates comprehensive, doctor-ready health reports.
"""
import io
from datetime import datetime, date
from typing import Dict, List, Any, Optional
from pathlib import Path

from jinja2 import Template


class ReportGenerator:
    """
    Generates clinical PDF reports from patient health data.
    Uses WeasyPrint for high-quality PDF generation.
    """
    
    HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        @page {
            size: A4;
            margin: 20mm;
            @top-center { content: "Human Digital Twin - Clinical Report"; font-size: 10px; color: #666; }
            @bottom-center { content: "Page " counter(page) " of " counter(pages); font-size: 10px; color: #666; }
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, sans-serif;
            font-size: 11pt;
            line-height: 1.5;
            color: #333;
        }
        
        .header {
            text-align: center;
            border-bottom: 3px solid #2563eb;
            padding-bottom: 20px;
            margin-bottom: 30px;
        }
        
        .header h1 {
            color: #1e40af;
            margin: 0;
            font-size: 24pt;
        }
        
        .header .subtitle {
            color: #64748b;
            font-size: 12pt;
            margin-top: 5px;
        }
        
        .section {
            margin-bottom: 25px;
            page-break-inside: avoid;
        }
        
        .section-title {
            background: linear-gradient(135deg, #2563eb 0%, #1e40af 100%);
            color: white;
            padding: 10px 15px;
            font-size: 14pt;
            font-weight: bold;
            border-radius: 5px 5px 0 0;
            margin: 0;
        }
        
        .section-content {
            border: 1px solid #e2e8f0;
            border-top: none;
            padding: 15px;
            background: #f8fafc;
            border-radius: 0 0 5px 5px;
        }
        
        .patient-info {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 15px;
        }
        
        .info-item {
            background: white;
            padding: 10px;
            border-radius: 5px;
            border: 1px solid #e2e8f0;
        }
        
        .info-label {
            font-size: 9pt;
            color: #64748b;
            text-transform: uppercase;
        }
        
        .info-value {
            font-size: 12pt;
            font-weight: 600;
            color: #1e293b;
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 10px 0;
        }
        
        th, td {
            padding: 10px;
            text-align: left;
            border-bottom: 1px solid #e2e8f0;
        }
        
        th {
            background: #f1f5f9;
            font-weight: 600;
            color: #475569;
            font-size: 10pt;
        }
        
        tr:hover {
            background: #f8fafc;
        }
        
        .risk-badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-weight: 600;
            font-size: 10pt;
        }
        
        .risk-low { background: #dcfce7; color: #166534; }
        .risk-moderate { background: #fef3c7; color: #92400e; }
        .risk-high { background: #fee2e2; color: #991b1b; }
        .risk-critical { background: #991b1b; color: white; }
        
        .alert-box {
            padding: 12px 15px;
            border-radius: 5px;
            margin: 10px 0;
            display: flex;
            align-items: flex-start;
            gap: 10px;
        }
        
        .alert-warning { background: #fef3c7; border-left: 4px solid #f59e0b; }
        .alert-danger { background: #fee2e2; border-left: 4px solid #ef4444; }
        .alert-info { background: #dbeafe; border-left: 4px solid #3b82f6; }
        
        .health-score {
            text-align: center;
            padding: 20px;
        }
        
        .score-circle {
            width: 120px;
            height: 120px;
            border-radius: 50%;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 36pt;
            font-weight: bold;
            color: white;
        }
        
        .score-excellent { background: linear-gradient(135deg, #22c55e, #16a34a); }
        .score-good { background: linear-gradient(135deg, #3b82f6, #2563eb); }
        .score-moderate { background: linear-gradient(135deg, #f59e0b, #d97706); }
        .score-poor { background: linear-gradient(135deg, #ef4444, #dc2626); }
        
        .recommendation-list {
            list-style: none;
            padding: 0;
        }
        
        .recommendation-list li {
            padding: 10px 15px;
            margin: 5px 0;
            background: white;
            border-left: 4px solid #2563eb;
            border-radius: 0 5px 5px 0;
        }
        
        .signature-area {
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #e2e8f0;
            display: flex;
            justify-content: space-between;
        }
        
        .signature-line {
            width: 200px;
            border-top: 1px solid #333;
            padding-top: 5px;
            text-align: center;
            font-size: 10pt;
            color: #64748b;
        }
        
        .footer {
            margin-top: 30px;
            padding-top: 15px;
            border-top: 1px solid #e2e8f0;
            text-align: center;
            font-size: 9pt;
            color: #94a3b8;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>Digital Twin Health Report</h1>
        <div class="subtitle">Comprehensive Health Assessment</div>
        <div class="subtitle">Generated: {{ report_date }}</div>
    </div>
    
    <!-- Patient Information -->
    <div class="section">
        <h2 class="section-title">Patient Information</h2>
        <div class="section-content">
            <div class="patient-info">
                <div class="info-item">
                    <div class="info-label">Full Name</div>
                    <div class="info-value">{{ patient.name }}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Date of Birth</div>
                    <div class="info-value">{{ patient.dob }}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Age</div>
                    <div class="info-value">{{ patient.age }} years</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Gender</div>
                    <div class="info-value">{{ patient.gender }}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">Blood Type</div>
                    <div class="info-value">{{ patient.blood_type or 'Not recorded' }}</div>
                </div>
                <div class="info-item">
                    <div class="info-label">MRN</div>
                    <div class="info-value">{{ patient.mrn or 'N/A' }}</div>
                </div>
            </div>
        </div>
    </div>
    
    <!-- Overall Health Score -->
    <div class="section">
        <h2 class="section-title">Overall Health Assessment</h2>
        <div class="section-content">
            <div class="health-score">
                <div class="score-circle {{ score_class }}">{{ health_score }}</div>
                <p style="margin-top: 15px; font-size: 14pt; color: #475569;">{{ score_interpretation }}</p>
            </div>
        </div>
    </div>
    
    <!-- Allergies -->
    {% if allergies %}
    <div class="section">
        <h2 class="section-title">⚠️ Allergies & Alerts</h2>
        <div class="section-content">
            {% for allergy in allergies %}
            <div class="alert-box alert-danger">
                <strong>{{ allergy.allergen }}</strong> ({{ allergy.type }}) - {{ allergy.severity }}
                {% if allergy.reaction %}<br><small>Reaction: {{ allergy.reaction }}</small>{% endif %}
            </div>
            {% endfor %}
        </div>
    </div>
    {% endif %}
    
    <!-- Current Medications -->
    {% if medications %}
    <div class="section">
        <h2 class="section-title">💊 Current Medications</h2>
        <div class="section-content">
            <table>
                <thead>
                    <tr>
                        <th>Medication</th>
                        <th>Dosage</th>
                        <th>Frequency</th>
                        <th>Start Date</th>
                    </tr>
                </thead>
                <tbody>
                    {% for med in medications %}
                    <tr>
                        <td><strong>{{ med.name }}</strong></td>
                        <td>{{ med.dosage }}</td>
                        <td>{{ med.frequency }}</td>
                        <td>{{ med.start_date }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    {% endif %}
    
    <!-- Risk Assessments -->
    {% if risks %}
    <div class="section">
        <h2 class="section-title">📊 Risk Assessment</h2>
        <div class="section-content">
            <table>
                <thead>
                    <tr>
                        <th>Risk Type</th>
                        <th>Level</th>
                        <th>Probability</th>
                        <th>Key Factors</th>
                    </tr>
                </thead>
                <tbody>
                    {% for risk in risks %}
                    <tr>
                        <td><strong>{{ risk.type }}</strong></td>
                        <td><span class="risk-badge risk-{{ risk.level }}">{{ risk.level|upper }}</span></td>
                        <td>{{ (risk.probability * 100)|round(1) }}%</td>
                        <td>{{ risk.factors|join(', ') }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    {% endif %}
    
    <!-- Recent Lab Results -->
    {% if labs %}
    <div class="section">
        <h2 class="section-title">🔬 Recent Laboratory Results</h2>
        <div class="section-content">
            <table>
                <thead>
                    <tr>
                        <th>Test</th>
                        <th>Result</th>
                        <th>Reference Range</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    {% for lab in labs %}
                    <tr>
                        <td>{{ lab.name }}</td>
                        <td><strong>{{ lab.value }} {{ lab.unit }}</strong></td>
                        <td>{{ lab.reference_range }}</td>
                        <td>{{ lab.interpretation }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
    </div>
    {% endif %}
    
    <!-- Vital Signs -->
    {% if vitals %}
    <div class="section">
        <h2 class="section-title">❤️ Latest Vital Signs</h2>
        <div class="section-content">
            <div class="patient-info">
                {% for vital in vitals %}
                <div class="info-item">
                    <div class="info-label">{{ vital.type }}</div>
                    <div class="info-value">{{ vital.value }} {{ vital.unit }}</div>
                </div>
                {% endfor %}
            </div>
        </div>
    </div>
    {% endif %}
    
    <!-- Recommendations -->
    {% if recommendations %}
    <div class="section">
        <h2 class="section-title">📋 Recommendations</h2>
        <div class="section-content">
            <ul class="recommendation-list">
                {% for rec in recommendations %}
                <li>{{ rec }}</li>
                {% endfor %}
            </ul>
        </div>
    </div>
    {% endif %}
    
    <!-- Suggested Tests -->
    {% if suggested_tests %}
    <div class="section">
        <h2 class="section-title">🧪 Suggested Follow-up Tests</h2>
        <div class="section-content">
            <ul class="recommendation-list">
                {% for test in suggested_tests %}
                <li>{{ test }}</li>
                {% endfor %}
            </ul>
        </div>
    </div>
    {% endif %}
    
    <!-- Signature Area -->
    <div class="signature-area">
        <div class="signature-line">Patient Signature</div>
        <div class="signature-line">Healthcare Provider</div>
        <div class="signature-line">Date</div>
    </div>
    
    <div class="footer">
        <p>This report is generated by the Human Digital Twin AI Platform.</p>
        <p>This is an AI-assisted analysis and should be reviewed by a healthcare professional.</p>
        <p>Report ID: {{ report_id }} | Generated: {{ report_datetime }}</p>
    </div>
</body>
</html>
"""
    
    def __init__(self):
        self.template = Template(self.HTML_TEMPLATE)
    
    def generate_report_html(
        self,
        patient_data: Dict[str, Any],
        health_assessment: Optional[Dict[str, Any]] = None,
        allergies: Optional[List[Dict[str, Any]]] = None,
        medications: Optional[List[Dict[str, Any]]] = None,
        vitals: Optional[List[Dict[str, Any]]] = None,
        labs: Optional[List[Dict[str, Any]]] = None,
        recommendations: Optional[List[str]] = None,
        suggested_tests: Optional[List[str]] = None
    ) -> str:
        """
        Generate HTML report content.
        
        Args:
            patient_data: Patient demographics
            health_assessment: Risk assessment results
            allergies: Patient allergies
            medications: Current medications
            vitals: Recent vital signs
            labs: Recent lab results
            recommendations: AI recommendations
            suggested_tests: Suggested follow-up tests
        
        Returns:
            HTML string of the report
        """
        import uuid
        
        # Process health score
        health_score = health_assessment.get("overall_score", 75) if health_assessment else 75
        if health_score >= 85:
            score_class = "score-excellent"
        elif health_score >= 70:
            score_class = "score-good"
        elif health_score >= 50:
            score_class = "score-moderate"
        else:
            score_class = "score-poor"
        
        score_interpretation = health_assessment.get("score_interpretation", "Good health with minor concerns") if health_assessment else ""
        
        # Process risks
        risks = []
        if health_assessment and "risks" in health_assessment:
            for risk in health_assessment["risks"][:5]:
                risks.append({
                    "type": risk.get("display_name", risk.get("type", "Unknown")),
                    "level": risk.get("risk_level", "low"),
                    "probability": risk.get("probability", 0),
                    "factors": [f.get("factor", "") for f in risk.get("factors", [])[:3]]
                })
        
        # Render template
        html = self.template.render(
            report_date=datetime.now().strftime("%B %d, %Y"),
            report_datetime=datetime.now().isoformat(),
            report_id=str(uuid.uuid4())[:8].upper(),
            patient=patient_data,
            health_score=health_score,
            score_class=score_class,
            score_interpretation=score_interpretation,
            allergies=allergies or [],
            medications=medications or [],
            vitals=vitals or [],
            labs=labs or [],
            risks=risks,
            recommendations=recommendations or [],
            suggested_tests=suggested_tests or []
        )
        
        return html
    
    def generate_pdf(
        self,
        patient_data: Dict[str, Any],
        **kwargs
    ) -> bytes:
        """
        Generate PDF report.
        
        Returns:
            PDF bytes
        """
        try:
            from weasyprint import HTML
            
            html_content = self.generate_report_html(patient_data, **kwargs)
            pdf_bytes = HTML(string=html_content).write_pdf()
            return pdf_bytes
        except ImportError:
            # WeasyPrint not installed, return HTML for now
            html_content = self.generate_report_html(patient_data, **kwargs)
            return html_content.encode('utf-8')
    
    def save_report(
        self,
        output_path: str,
        patient_data: Dict[str, Any],
        **kwargs
    ) -> str:
        """
        Save report to file.
        
        Args:
            output_path: Path to save the report
            patient_data: Patient data
            **kwargs: Additional report data
        
        Returns:
            Path to saved file
        """
        path = Path(output_path)
        
        if path.suffix.lower() == '.pdf':
            content = self.generate_pdf(patient_data, **kwargs)
            mode = 'wb'
        else:
            content = self.generate_report_html(patient_data, **kwargs)
            mode = 'w'
            if isinstance(content, bytes):
                content = content.decode('utf-8')
        
        with open(path, mode) as f:
            f.write(content)
        
        return str(path)
