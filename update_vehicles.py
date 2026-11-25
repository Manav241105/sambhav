import asyncio
from database import AsyncSessionFactory
from models import VehicleMaster
from sqlalchemy import select

async def main():
    updates = {
        "VIN123XYZ": {"make": "Mahindra", "model": "Scorpio N Z8", "vin": "MH01CT3808"},
        "V-990-AB": {"make": "Mahindra", "model": "XUV700 AX7L 7Str Diesel At AWD", "vin": "MH01BT4852"},
        "EV-100-XYZ": {"make": "Mahindra", "model": "Thar LXT 4WD Diesel", "vin": "MH01AT9208"}
    }
    
    async with AsyncSessionFactory() as session:
        for vid, data in updates.items():
            result = await session.execute(select(VehicleMaster).where(VehicleMaster.vehicle_id == vid))
            v = result.scalars().first()
            if v:
                v.make = data["make"]
                v.model = data["model"]
                v.vin = data["vin"]
        await session.commit()
        print("Updated vehicles to match Mobile -> User profiles")

asyncio.run(main())
