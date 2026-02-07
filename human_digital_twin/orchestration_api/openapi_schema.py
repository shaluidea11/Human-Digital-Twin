"""
OpenAPI Schema - API contract documentation for Human Digital Twin.

Provides:
- Custom OpenAPI spec with comprehensive schemas
- Response format documentation
- Error response formats
- Authentication requirements (placeholder)

Design Principles:
- Complete: All endpoints documented
- Readable: Clear descriptions
- Extensible: Easy to add new endpoints
"""
from typing import Dict, Any
from datetime import datetime


def get_openapi_schema() -> Dict[str, Any]:
    """
    Generate complete OpenAPI schema for the API.
    
    Returns:
        OpenAPI 3.0 compliant schema dict
    """
    return {
        "openapi": "3.0.3",
        "info": {
            "title": "Human Digital Twin API",
            "description": "Living UI APIs for real-time health twin simulation and analysis",
            "version": "1.0.0",
            "contact": {
                "name": "API Support",
                "email": "support@humandigitaltwin.org"
            }
        },
        "servers": [
            {
                "url": "http://localhost:8000/api/v1",
                "description": "Development server"
            }
        ],
        "tags": [
            {"name": "twin", "description": "Digital Twin state management"},
            {"name": "simulation", "description": "What-if simulations"},
            {"name": "interactions", "description": "Drug/food/supplement interactions"},
            {"name": "risk", "description": "Risk assessments"},
            {"name": "explanations", "description": "Explanation overlays"},
        ],
        "paths": {
            # Twin endpoints
            "/living-ui/twin/{patient_id}/state": {
                "get": {
                    "tags": ["twin"],
                    "summary": "Get real-time twin state",
                    "description": "Returns current digital twin state with Living UI response format",
                    "operationId": "getTwinState",
                    "parameters": [
                        {"$ref": "#/components/parameters/PatientId"},
                    ],
                    "responses": {
                        "200": {"$ref": "#/components/responses/LivingUIResponse"},
                        "404": {"$ref": "#/components/responses/NotFound"},
                    }
                }
            },
            "/living-ui/twin/{patient_id}/timeline": {
                "get": {
                    "tags": ["twin"],
                    "summary": "Get timeline visualization data",
                    "description": "Returns time-series data for timeline charts",
                    "operationId": "getTwinTimeline",
                    "parameters": [
                        {"$ref": "#/components/parameters/PatientId"},
                        {
                            "name": "days",
                            "in": "query",
                            "schema": {"type": "integer", "default": 30}
                        },
                        {
                            "name": "metrics",
                            "in": "query",
                            "schema": {"type": "string"}
                        },
                    ],
                    "responses": {
                        "200": {"$ref": "#/components/responses/TimelineResponse"},
                    }
                }
            },
            "/living-ui/twin/{patient_id}/risk-radar": {
                "get": {
                    "tags": ["risk"],
                    "summary": "Get risk radar data",
                    "description": "Returns risk data for radar chart visualization",
                    "operationId": "getRiskRadar",
                    "parameters": [
                        {"$ref": "#/components/parameters/PatientId"},
                    ],
                    "responses": {
                        "200": {"$ref": "#/components/responses/RiskRadarResponse"},
                    }
                }
            },
            "/living-ui/twin/{patient_id}/what-if": {
                "post": {
                    "tags": ["simulation"],
                    "summary": "Run what-if simulation",
                    "description": "Simulate hypothetical changes and predict outcomes",
                    "operationId": "runWhatIfSimulation",
                    "parameters": [
                        {"$ref": "#/components/parameters/PatientId"},
                    ],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/WhatIfRequest"}
                            }
                        }
                    },
                    "responses": {
                        "200": {"$ref": "#/components/responses/SimulationResponse"},
                    }
                }
            },
            "/living-ui/explanation/{explanation_id}": {
                "get": {
                    "tags": ["explanations"],
                    "summary": "Get explanation overlay",
                    "description": "Returns explanation for a specific result",
                    "operationId": "getExplanation",
                    "parameters": [
                        {
                            "name": "explanation_id",
                            "in": "path",
                            "required": True,
                            "schema": {"type": "string", "format": "uuid"}
                        },
                        {
                            "name": "format",
                            "in": "query",
                            "schema": {
                                "type": "string",
                                "enum": ["compact", "full", "tooltip", "markdown"]
                            }
                        }
                    ],
                    "responses": {
                        "200": {"$ref": "#/components/responses/ExplanationResponse"},
                    }
                }
            },
            "/interactions/check": {
                "post": {
                    "tags": ["interactions"],
                    "summary": "Check for interactions",
                    "description": "Check drug-drug, drug-food, and drug-supplement interactions",
                    "operationId": "checkInteractions",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/InteractionCheckRequest"}
                            }
                        }
                    },
                    "responses": {
                        "200": {"$ref": "#/components/responses/InteractionResponse"},
                    }
                }
            },
        },
        "components": {
            "parameters": {
                "PatientId": {
                    "name": "patient_id",
                    "in": "path",
                    "required": True,
                    "description": "Patient identifier (UUID)",
                    "schema": {"type": "string", "format": "uuid"}
                }
            },
            "schemas": {
                # Base Living UI Response
                "LivingUIResponseBase": {
                    "type": "object",
                    "required": ["data", "interpretation", "trend_direction", "confidence", "explanation_id"],
                    "properties": {
                        "data": {
                            "type": "object",
                            "description": "Core response payload"
                        },
                        "interpretation": {
                            "type": "string",
                            "description": "Human-readable interpretation"
                        },
                        "trend_direction": {
                            "type": "string",
                            "enum": ["improving", "stable", "worsening", "unknown"],
                            "description": "Direction of trend"
                        },
                        "confidence": {
                            "type": "number",
                            "minimum": 0,
                            "maximum": 1,
                            "description": "Confidence score"
                        },
                        "explanation_id": {
                            "type": "string",
                            "format": "uuid",
                            "description": "Reference to explanation"
                        },
                        "timestamp": {
                            "type": "string",
                            "format": "date-time"
                        },
                        "disclaimers": {
                            "type": "array",
                            "items": {"type": "string"}
                        }
                    }
                },
                # Twin State
                "TwinState": {
                    "type": "object",
                    "properties": {
                        "patient_id": {"type": "string"},
                        "vitals": {"$ref": "#/components/schemas/Vitals"},
                        "medications": {
                            "type": "array",
                            "items": {"$ref": "#/components/schemas/Medication"}
                        },
                        "conditions": {"type": "array", "items": {"type": "string"}},
                        "risk_profile": {"$ref": "#/components/schemas/RiskProfile"},
                    }
                },
                "Vitals": {
                    "type": "object",
                    "properties": {
                        "heart_rate": {"type": "number"},
                        "systolic_bp": {"type": "number"},
                        "diastolic_bp": {"type": "number"},
                        "spo2": {"type": "number"},
                        "temperature": {"type": "number"},
                    }
                },
                "Medication": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "dose": {"type": "string"},
                        "frequency": {"type": "string"},
                    }
                },
                "RiskProfile": {
                    "type": "object",
                    "properties": {
                        "overall_risk": {"type": "number"},
                        "cardiovascular": {"type": "number"},
                        "diabetes": {"type": "number"},
                        "kidney": {"type": "number"},
                    }
                },
                # Timeline
                "TimelineDataPoint": {
                    "type": "object",
                    "properties": {
                        "timestamp": {"type": "string", "format": "date-time"},
                        "value": {"type": "number"},
                        "metric": {"type": "string"},
                        "confidence": {"type": "number"},
                    }
                },
                # Risk Radar
                "RiskRadarItem": {
                    "type": "object",
                    "properties": {
                        "risk_type": {"type": "string"},
                        "current_value": {"type": "number"},
                        "baseline_value": {"type": "number"},
                        "severity": {"type": "string"},
                    }
                },
                # What-If
                "WhatIfRequest": {
                    "type": "object",
                    "required": ["actions"],
                    "properties": {
                        "actions": {
                            "type": "array",
                            "items": {"$ref": "#/components/schemas/SimulationAction"}
                        },
                        "horizon_days": {"type": "integer", "default": 30},
                        "include_trajectory": {"type": "boolean", "default": True},
                    }
                },
                "SimulationAction": {
                    "type": "object",
                    "required": ["action_type", "parameters"],
                    "properties": {
                        "action_type": {
                            "type": "string",
                            "enum": [
                                "add_medication", "remove_medication",
                                "change_dose", "modify_lifestyle"
                            ]
                        },
                        "parameters": {"type": "object"},
                        "description": {"type": "string"},
                    }
                },
                # Interactions
                "InteractionCheckRequest": {
                    "type": "object",
                    "properties": {
                        "medications": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "foods": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "supplements": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "conditions": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                    }
                },
                "Interaction": {
                    "type": "object",
                    "properties": {
                        "type": {"type": "string"},
                        "severity": {
                            "type": "string",
                            "enum": ["minor", "moderate", "major", "contraindicated"]
                        },
                        "item1": {"type": "string"},
                        "item2": {"type": "string"},
                        "description": {"type": "string"},
                        "mechanism": {"type": "string"},
                        "recommendation": {"type": "string"},
                    }
                },
                # Error
                "Error": {
                    "type": "object",
                    "properties": {
                        "error": {"type": "string"},
                        "message": {"type": "string"},
                        "code": {"type": "string"},
                    }
                },
            },
            "responses": {
                "LivingUIResponse": {
                    "description": "Standard Living UI response",
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/LivingUIResponseBase"}
                        }
                    }
                },
                "TimelineResponse": {
                    "description": "Timeline visualization data",
                    "content": {
                        "application/json": {
                            "schema": {
                                "allOf": [
                                    {"$ref": "#/components/schemas/LivingUIResponseBase"},
                                    {
                                        "type": "object",
                                        "properties": {
                                            "data": {
                                                "type": "object",
                                                "properties": {
                                                    "data_points": {
                                                        "type": "array",
                                                        "items": {"$ref": "#/components/schemas/TimelineDataPoint"}
                                                    }
                                                }
                                            }
                                        }
                                    }
                                ]
                            }
                        }
                    }
                },
                "RiskRadarResponse": {
                    "description": "Risk radar data",
                    "content": {
                        "application/json": {
                            "schema": {
                                "allOf": [
                                    {"$ref": "#/components/schemas/LivingUIResponseBase"},
                                    {
                                        "type": "object",
                                        "properties": {
                                            "data": {
                                                "type": "object",
                                                "properties": {
                                                    "risks": {
                                                        "type": "array",
                                                        "items": {"$ref": "#/components/schemas/RiskRadarItem"}
                                                    }
                                                }
                                            }
                                        }
                                    }
                                ]
                            }
                        }
                    }
                },
                "SimulationResponse": {
                    "description": "Simulation result",
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/LivingUIResponseBase"}
                        }
                    }
                },
                "ExplanationResponse": {
                    "description": "Explanation overlay",
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "properties": {
                                    "explanation_id": {"type": "string"},
                                    "summary": {"type": "string"},
                                    "details": {"type": "string"},
                                    "factors": {"type": "array"},
                                    "confidence": {"type": "number"},
                                }
                            }
                        }
                    }
                },
                "InteractionResponse": {
                    "description": "Interaction check result",
                    "content": {
                        "application/json": {
                            "schema": {
                                "allOf": [
                                    {"$ref": "#/components/schemas/LivingUIResponseBase"},
                                    {
                                        "type": "object",
                                        "properties": {
                                            "data": {
                                                "type": "object",
                                                "properties": {
                                                    "interactions": {
                                                        "type": "array",
                                                        "items": {"$ref": "#/components/schemas/Interaction"}
                                                    },
                                                    "risk_score": {"type": "number"}
                                                }
                                            }
                                        }
                                    }
                                ]
                            }
                        }
                    }
                },
                "NotFound": {
                    "description": "Resource not found",
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/Error"}
                        }
                    }
                }
            }
        }
    }


def export_openapi_yaml(output_path: str = "openapi.yaml"):
    """Export OpenAPI schema to YAML file."""
    import yaml
    schema = get_openapi_schema()
    with open(output_path, "w") as f:
        yaml.dump(schema, f, default_flow_style=False, sort_keys=False)


def export_openapi_json(output_path: str = "openapi.json"):
    """Export OpenAPI schema to JSON file."""
    import json
    schema = get_openapi_schema()
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(schema, f, indent=2)
