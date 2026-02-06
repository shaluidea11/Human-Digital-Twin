import asyncio
from sqlalchemy import select
from human_digital_twin.shared.database import AsyncSessionLocal
from human_digital_twin.shared.models import WearableConnection, Patient

async def check_data():
    async with AsyncSessionLocal() as db:
        print("Checking Patients...")
        patients = await db.execute(select(Patient))
        p_list = patients.scalars().all()
        print(f"Found {len(p_list)} patients.")
        for p in p_list:
            print(f" - {p.first_name} {p.last_name} ({p.id})")

        print("\nChecking Wearable Connections...")
        conns = await db.execute(select(WearableConnection))
        c_list = conns.scalars().all()
        print(f"Found {len(c_list)} connections.")
        for c in c_list:
            print(f" - Provider: {c.provider}, Active: {c.is_active}, User: {c.patient_id}")
            print(f"   Last Sync: {c.last_sync_at}")
            print(f"   Tokens present: {'Yes' if c.access_token else 'No'}")
            
        print("\nChecking Vitals Stream...")
        from human_digital_twin.shared.models import VitalsStream
        vitals = await db.execute(select(VitalsStream).limit(5))
        v_list = vitals.scalars().all()
        print(f"Found {len(v_list)} entries (showing max 5).")
        for v in v_list:
             print(f" - Time: {v.time}, HR: {v.heart_rate}, Source: {v.source}")

if __name__ == "__main__":
    asyncio.run(check_data())
