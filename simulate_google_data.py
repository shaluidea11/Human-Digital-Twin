"""
Simulate Google Fit Data Injection
Run this script to populate the database with mock wearable data
so you can see the dashboard charts working.
"""
import asyncio
import random
from datetime import datetime, timedelta
from sqlalchemy import select
from human_digital_twin.shared.database import AsyncSessionLocal
from human_digital_twin.shared.models import WearableConnection, VitalsStream, Patient

async def simulate():
    async with AsyncSessionLocal() as db:
        print("=" * 50)
        print("Google Fit Simulation Script")
        print("=" * 50)
        
        # 1. Get or create patient
        print("\n[1/3] Checking Patient...")
        patient = (await db.execute(select(Patient))).scalar_one_or_none()
        if not patient:
            print("  -> No patient found. Creating default.")
            patient = Patient(
                first_name="Default", 
                last_name="User", 
                date_of_birth=datetime(1990, 1, 1)
            )
            db.add(patient)
            await db.commit()
            await db.refresh(patient)
        print(f"  -> Using: {patient.first_name} {patient.last_name}")

        # 2. Create or verify Google connection
        print("\n[2/3] Setting up Google Fit connection...")
        conn = (await db.execute(select(WearableConnection).where(
            WearableConnection.patient_id == patient.id,
            WearableConnection.provider == 'google'
        ))).scalar_one_or_none()

        if not conn:
            print("  -> Creating SIMULATED Google connection...")
            conn = WearableConnection(
                patient_id=patient.id,
                provider='google',
                access_token='simulated_token_for_demo',
                refresh_token='simulated_refresh',
                expires_at=datetime.utcnow() + timedelta(days=365),
                is_active=True
            )
            db.add(conn)
            await db.commit()
            print("  -> Done! Connection created.")
        else:
            print("  -> Connection already exists.")
            if not conn.is_active:
                conn.is_active = True
                await db.commit()
                print("  -> Activated existing connection.")

        # 3. Inject vitals data (last 60 minutes)
        print("\n[3/3] Injecting 60 minutes of heart rate data...")
        base_time = datetime.utcnow() - timedelta(minutes=60)
        
        for i in range(60):
            t = base_time + timedelta(minutes=i)
            # Realistic heart rate with slight variation
            base_hr = 72
            variation = random.randint(-5, 8)
            hr = base_hr + variation + (5 if i % 15 < 5 else 0)  # Periodic bump
            
            v = VitalsStream(
                patient_id=patient.id,
                time=t,
                heart_rate=hr,
                steps=random.randint(50, 200),
                calories=round(random.uniform(3.0, 8.0), 2),
                source='google_fit_simulation',
                raw_data={"simulated": True, "minute": i}
            )
            db.add(v)
        
        await db.commit()
        print("  -> Injected 60 data points!")

        print("\n" + "=" * 50)
        print("SUCCESS! Mock data is now in the database.")
        print("Open your dashboard to see the charts update.")
        print("=" * 50)

if __name__ == "__main__":
    asyncio.run(simulate())
