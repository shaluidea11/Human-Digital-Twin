# Human Digital Twin Platform

AI-Powered Preventive Healthcare Simulation Platform

## Features
- Real-time vitals monitoring
- Wearable device integration (Google Fit, Samsung Health via CSV)
- Risk assessment and prediction
- Clinical interoperability (FHIR/HL7)

## Tech Stack
- **Backend:** FastAPI, SQLAlchemy, Python
- **Frontend:** Next.js, React, TypeScript, Tailwind CSS
- **Database:** SQLite (dev), PostgreSQL (prod)

## Quick Start

### Backend
```bash
cd human_digital_twin
pip install -r requirements.txt
python -m uvicorn orchestration_api.main:app --port 8000
```

### Frontend
```bash
cd human_digital_twin/dashboard-ui
npm install
npm run dev
```

## Environment Variables
Copy `.env.example` to `.env` and configure:
- `GOOGLE_CLIENT_ID` - Google OAuth client ID
- `GOOGLE_CLIENT_SECRET` - Google OAuth client secret
- `GOOGLE_REDIRECT_URI` - OAuth callback URL

## License
MIT
