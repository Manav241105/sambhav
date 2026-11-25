import asyncio
from database import AsyncSessionFactory
from models import VehicleMaster
from sqlalchemy import select

async def main():
    async with AsyncSessionFactory() as session:
        result = await session.execute(select(VehicleMaster).where(VehicleMaster.vehicle_id == "VIN123XYZ"))
        v = result.scalars().first()
        if v:
            v.make = "Mahindra"
            v.model = "Scorpio"
            await session.commit()
            print("Successfully updated VIN123XYZ to Mahindra Scorpio")

asyncio.run(main())
