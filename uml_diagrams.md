# AI Twin Project - UML Diagrams

This document contains Mermaid diagrams that visualize the core structure and workflow of the Human Digital Twin project.

## 1. Class Diagram / Entity-Relationship Diagram

This diagram represents the core SQLAlchemy databases models inside `human_digital_twin/shared/models.py`. It shows how the central `Patient` entity connects to various health concepts.

```mermaid
erDiagram
    PATIENT ||--o{ ALLERGY : has
    PATIENT ||--o{ MEDICATION : takes
    PATIENT ||--o{ VITAL_SIGN : records
    PATIENT ||--o{ LAB_RESULT : has
    PATIENT ||--o{ RISK_ASSESSMENT : undergoes
    PATIENT ||--o{ SUPPLEMENT : takes
    PATIENT ||--o| DIETARY_PREFERENCE : follows
    PATIENT ||--o{ WEARABLE_CONNECTION : connects
    PATIENT ||--o{ VITALS_STREAM : streams

    PATIENT {
        uuid id PK
        string first_name
        string last_name
        date date_of_birth
        string gender
        string blood_type
        decimal height_cm
        decimal weight_kg
    }
    ALLERGY {
        uuid id PK
        string allergen
        string allergy_type
        string severity
    }
    MEDICATION {
        uuid id PK
        string name
        string dosage
        string frequency
        date start_date
        date end_date
    }
    VITAL_SIGN {
        uuid id PK
        string vital_type
        decimal value
        string unit
        datetime recorded_at
    }
    LAB_RESULT {
        uuid id PK
        string test_name
        decimal value
        string unit
        datetime collected_at
    }
    RISK_ASSESSMENT {
        uuid id PK
        string risk_type
        string risk_level
        decimal probability
    }
    SUPPLEMENT {
        uuid id PK
        string name
        string dosage
        string frequency
    }
    DIETARY_PREFERENCE {
        uuid id PK
        string diet_type
        json restrictions
        json preferences
    }
    WEARABLE_CONNECTION {
        uuid id PK
        string provider
        string access_token
        datetime expires_at
    }
    VITALS_STREAM {
        uuid id PK
        datetime time
        int heart_rate
        int steps
        decimal calories
        int sleep_minutes
    }
```

## 2. High-Level Architecture Diagram

This diagram showcases the integration of Next.js frontend, FastAPI, the Intelligence layer, Simulation modules, and Databases.

```mermaid
graph TD
    classDef frontend fill:#3498db,stroke:#2980b9,color:#fff;
    classDef api fill:#e67e22,stroke:#d35400,color:#fff;
    classDef intelligence fill:#9b59b6,stroke:#8e44ad,color:#fff;
    classDef simulation fill:#2ecc71,stroke:#27ae60,color:#fff;
    classDef ext fill:#95a5a6,stroke:#7f8c8d,color:#fff;
    classDef db fill:#f1c40f,stroke:#f39c12,color:#000;

    User([User / Patient]) --> UI["Next.js Dashboard UI"]:::frontend
    UI --> API["FastAPI Orchestration API"]:::api

    API --> Wearables["Wearable Sync Engine"]:::ext
    API --> EHR["EHR Integration"]:::ext
    API --> IRIL["IRIL (Intelligence Layer)"]:::intelligence
    API --> SimOrch["Simulation Orchestrator"]:::simulation

    IRIL --> Risk["Risk Prediction"]:::intelligence
    IRIL --> Nutrition["Nutrition AI"]:::intelligence
    IRIL --> Interaction["Unified Interaction Engine"]:::intelligence

    SimOrch --> BioSim["Biological Simulation"]:::simulation
    SimOrch --> SimMode["Simulation Mode"]:::simulation
    SimOrch --> StateMgr["Twin State Manager"]:::simulation

    Wearables --> Provider[("Google Fit / Apple Health")]:::ext
    EHR --> FHIR[("FHIR Server")]:::ext
    
    StateMgr --> DB[("PostgreSQL Database")]:::db
    Risk --> DB
    BioSim --> DB
```

## 3. Data Flow / Sequence Diagram

This diagram visualizes how wearable data is ingested, processed by the Intelligence Layer, and exposed to the end-user via the Orchestrator.

```mermaid
sequenceDiagram
    actor U as User
    participant WE as Wearable Sync Engine
    participant DB as Main SQL Database
    participant IR as Intelligence Layer (IRIL)
    participant SO as Simulation Orchestrator
    participant UI as Next.js Dashboard

    Note over WE,Provider: 1. Data Ingestion
    WE->>Provider (Google Fit): Fetch recent vitals data
    Provider (Google Fit)-->>WE: JSON Data Streams
    WE->>DB: Store telemetry in VitalsStream
    
    Note over IR,DB: 2. AI Intelligence Processing
    IR->>DB: Fetch recent Vitals & historical Patient Data
    IR->>IR: Run AI Risk Prediction Models
    IR->>IR: Analyze Dietary & Interaction Data
    IR->>SO: Push evaluated risks & insights
    
    Note over SO,DB: 3. Digital Twin Simulation
    SO->>SO: Merge inputs with TwinState
    SO->>DB: Save updated Digital Twin State

    Note over U,UI: 4. User Interaction
    U->>UI: View Twin Dashboard
    UI->>SO: GET /api/v1/simulation/state
    SO-->>UI: Return composed Live Twin metrics
    UI-->>U: Display 3D/Interactive Live Twin
```

## 4. Interaction Engine Module Diagram

Specific view of how medication, supplements, and biometrics affect each other through the `interaction_engine`.

```mermaid
graph LR
    classDef engines fill:#e74c3c,stroke:#c0392b,color:#fff;
    classDef data fill:#bdc3c7,stroke:#95a5a6,color:#000;
    
    M["Medication Data"]:::data --> UIE["Unified Interaction Engine"]:::engines
    S["Supplement Data"]:::data --> UIE
    N["Nutrition / Diet"]:::data --> UIE
    V["Vitals / Biometrics"]:::data --> UIE

    UIE --> C1{"Check Conflicts"}
    C1 --> |Drug-Drug| A[Alerts Component]
    C1 --> |Drug-Supplement| A
    C1 --> |Diet-Drug| A

    UIE --> RR["Risk Recalculator"]:::engines
    RR --> RS["Risk Scores"]:::data
```
