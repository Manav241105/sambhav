import asyncio
import random
from datetime import datetime, timedelta

from database import AsyncSessionFactory, init_db
from models import VehicleMaster, Booking, TelemetryTimeseries, AgentAlerts


# ── Master vehicle profiles for the demo ─────────────────────────────────────
VEHICLES = [
    {
        "vehicle_id":       "V-990-AB",
        "customer_id":      "CUST-002",
        "make":             "Mahindra",
        "model":            "XUV700 AX7L 7Str Diesel At AWD",
        "year":             2023,
        "vin":              "MH01BT4852",
        "number_plate":     "MH 01 BT 4852",
        "customer_username":"Manav",
        "customer_email":   "manav@autopredict.ai",
    },
    {
        "vehicle_id":       "EV-100-XYZ",
        "customer_id":      "CUST-003",
        "make":             "Mahindra",
        "model":            "Thar LXT 4WD Diesel",
        "year":             2022,
        "vin":              "MH01AT9208",
        "number_plate":     "MH 01 AT 9208",
        "customer_username":"Akshat",
        "customer_email":   "akshat@autopredict.ai",
    },
    {
        "vehicle_id":       "VIN123XYZ",
        "customer_id":      "CUST-001",
        "make":             "Mahindra",
        "model":            "Scorpio N Z8",
        "year":             2023,
        "vin":              "MH01CT3808",
        "number_plate":     "MH 01 CT 3808",
        "customer_username":"Hitansh",
        "customer_email":   "hitansh@autopredict.ai",
    },
]


async def seed_data():
    print("0/4 Initializing database tables...")
    await init_db()

    async with AsyncSessionFactory() as session:
        from sqlalchemy import select

        # Idempotency guard
        result = await session.execute(select(VehicleMaster))
        if result.scalars().first():
            print("❌ Database already has data! Skipping seed. (Drop & recreate if you need a fresh seed.)")
            return

        print("1/4 Seeding Vehicles...")
        vehicle_objs = []
        for v in VEHICLES:
            vehicle_objs.append(VehicleMaster(**v))
        session.add_all(vehicle_objs)
        await session.commit()
        print(f"   ✅ {len(vehicle_objs)} vehicles seeded.")

        print("2/4 Seeding Bookings...")
        now = datetime.now()
        bays  = ["BAY-1", "BAY-2", "BAY-3", "BAY-4"]
        techs = ["Rajesh Kumar", "Alice Rodriguez", "Bob Chen"]
        services = ["Brake Replacement", "Battery Service", "Engine Check", "General Service", "Coolant Flush"]

        bookings = []
        for i, v in enumerate(VEHICLES):
            bookings.append(Booking(
                booking_id=f"BK-{now.strftime('%Y%m%d')}-{i+1:03d}",
                vehicle_id=v["vehicle_id"],
                customer_name=v["customer_username"],
                slot_time_iso=now + timedelta(days=i),
                technician_name=techs[i % len(techs)],
                bay=bays[i % len(bays)],
                service_component=services[i % len(services)],
                status="CONFIRMED" if i > 0 else "COMPLETED",
                priority=f"P{random.randint(1, 3)}",
            ))
        session.add_all(bookings)
        await session.commit()
        print(f"   ✅ {len(bookings)} bookings seeded.")

        print("3/4 Seeding Telemetry...")
        telemetry = []
        for v in VEHICLES:
            for j in range(10):
                telemetry.append(TelemetryTimeseries(
                    vehicle_id=v["vehicle_id"],
                    timestamp=now - timedelta(minutes=j * 10),
                    speed_mph=random.uniform(0, 65),
                    rpm=random.randint(800, 3500),
                    coolant_temp_c=random.uniform(85, 110),
                    battery_voltage=random.uniform(11.8, 14.4),
                    engine_load_pct=random.uniform(15, 85),
                ))
        session.add_all(telemetry)
        await session.commit()
        print(f"   ✅ {len(telemetry)} telemetry rows seeded.")

        print("4/4 Seeding Alerts...")
        alerts = [
            AgentAlerts(vehicle_id="V-990-AB",   component="battery",       priority="P1", message="Critical voltage drop predicted in 3 days"),
            AgentAlerts(vehicle_id="VIN123XYZ",  component="brake_pads",    priority="P2", message="Brake pad wear reaching 85% limit"),
            AgentAlerts(vehicle_id="EV-100-XYZ", component="coolant_system",priority="P2", message="Unusual coolant temperature fluctuations"),
        ]
        session.add_all(alerts)
        await session.commit()
        print(f"   ✅ {len(alerts)} alerts seeded.")

        print("\n✅ Database successfully populated with Mahindra vehicle data!")


if __name__ == "__main__":
    asyncio.run(seed_data())
