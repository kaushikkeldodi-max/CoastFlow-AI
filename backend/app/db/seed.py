"""Seed script for CoastFlow AI — JNPT / Mumbai Demo Region.

Populates ports, warehouses, and contacts with realistic sample data.
Run from backend/ directory:
    python -m app.db.seed
"""

import asyncio
import logging
from typing import Dict

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import async_session_maker
from app.db.models import Contact, Port, Warehouse, make_point

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("coastflow.seed")

PORTS_DATA = [
    {
        "name": "Jawaharlal Nehru Port (JNPT / Nhava Sheva)",
        "lat": 18.9499,
        "lon": 72.9512,
        "total_berths": 16,
        "available_berths": 4,
    },
    {
        "name": "Mumbai Port (MbPA / Indira Dock)",
        "lat": 18.9388,
        "lon": 72.8453,
        "total_berths": 22,
        "available_berths": 7,
    },
    {
        "name": "NSICT / DP World Nhava Sheva",
        "lat": 18.9545,
        "lon": 72.9480,
        "total_berths": 4,
        "available_berths": 1,
    },
    {
        "name": "BMCT (Bharat Mumbai Container Terminals)",
        "lat": 18.9320,
        "lon": 72.9560,
        "total_berths": 6,
        "available_berths": 2,
    },
]

WAREHOUSES_DATA = [
    {
        "name": "JNPT Central Logistics Park (Uran)",
        "lat": 18.9285,
        "lon": 72.9610,
        "capacity": 50000.0,
        "current_utilization": 34200.0,
    },
    {
        "name": "CWC CFS Dronagiri (Nhava Sheva)",
        "lat": 18.9092,
        "lon": 72.9735,
        "capacity": 35000.0,
        "current_utilization": 27850.0,
    },
    {
        "name": "Panvel Multimodal Freight Hub",
        "lat": 18.9894,
        "lon": 73.1175,
        "capacity": 65000.0,
        "current_utilization": 41000.0,
    },
    {
        "name": "Taloja Cold-Chain & Hazmat Depot",
        "lat": 19.0762,
        "lon": 73.1024,
        "capacity": 25000.0,
        "current_utilization": 14500.0,
    },
    {
        "name": "Wadala Port Trust Inland Depot",
        "lat": 19.0176,
        "lon": 72.8662,
        "capacity": 30000.0,
        "current_utilization": 22100.0,
    },
]

CONTACTS_DATA = [
    {
        "name": "Capt. Rajeshwar Deshmukh",
        "role": "Harbour Master",
        "organization": "Jawaharlal Nehru Port Authority (JNPA)",
        "phone": "+91-22-2724-4001",
        "email": "r.deshmukh@jnport.gov.in",
        "port_name": "Jawaharlal Nehru Port (JNPT / Nhava Sheva)",
    },
    {
        "name": "Ananya Kulkarni",
        "role": "Terminal Operations Manager",
        "organization": "JNPT Container Terminal Operations",
        "phone": "+91-22-2724-4115",
        "email": "ananya.kulkarni@jnport.gov.in",
        "port_name": "Jawaharlal Nehru Port (JNPT / Nhava Sheva)",
    },
    {
        "name": "Vikramaditya Nair",
        "role": "Marine Traffic & Pilotage Controller",
        "organization": "Mumbai Port Authority (MbPA)",
        "phone": "+91-22-6656-4020",
        "email": "v.nair@mumbaiport.gov.in",
        "port_name": "Mumbai Port (MbPA / Indira Dock)",
    },
    {
        "name": "Cmdr. Siddharth Menon",
        "role": "Maritime Rescue & Coast Guard Liaison",
        "organization": "Indian Coast Guard MRCC Mumbai",
        "phone": "+91-22-2438-8065",
        "email": "mrcc.mumbai@indiancoastguard.nic.in",
        "port_name": "Mumbai Port (MbPA / Indira Dock)",
    },
    {
        "name": "Priya Chatterjee",
        "role": "Berth Planning & Yard Lead",
        "organization": "DP World Nhava Sheva (NSICT)",
        "phone": "+91-22-6793-2200",
        "email": "priya.chatterjee@dpworld-nsict.in",
        "port_name": "NSICT / DP World Nhava Sheva",
    },
    {
        "name": "Arjun Patil",
        "role": "Customs & Hazmat Clearance Officer",
        "organization": "BMCT / PSA Mumbai",
        "phone": "+91-22-2747-9810",
        "email": "arjun.patil@bmct.co.in",
        "port_name": "BMCT (Bharat Mumbai Container Terminals)",
    },
    {
        "name": "Meera Iyer",
        "role": "Inland CFS Dispatch Coordinator",
        "organization": "Central Warehousing Corporation (CWC) Dronagiri",
        "phone": "+91-22-2724-8890",
        "email": "meera.iyer@cewacor.nic.in",
        "port_name": "Jawaharlal Nehru Port (JNPT / Nhava Sheva)",
    },
]


async def seed_ports(session: AsyncSession) -> Dict[str, Port]:
    port_map: Dict[str, Port] = {}
    inserted = 0

    for item in PORTS_DATA:
        result = await session.execute(select(Port).where(Port.name == item["name"]))
        existing = result.scalar_one_or_none()
        if existing:
            port_map[item["name"]] = existing
            continue

        port = Port(
            name=item["name"],
            lat=item["lat"],
            lon=item["lon"],
            location=make_point(item["lon"], item["lat"]),
            total_berths=item["total_berths"],
            available_berths=item["available_berths"],
        )
        session.add(port)
        port_map[item["name"]] = port
        inserted += 1

    await session.flush()
    logger.info(f"Ports seeded: {inserted} inserted, {len(PORTS_DATA) - inserted} already existed.")
    return port_map


async def seed_warehouses(session: AsyncSession) -> None:
    inserted = 0
    for item in WAREHOUSES_DATA:
        result = await session.execute(
            select(Warehouse).where(Warehouse.name == item["name"])
        )
        if result.scalar_one_or_none():
            continue

        warehouse = Warehouse(
            name=item["name"],
            lat=item["lat"],
            lon=item["lon"],
            location=make_point(item["lon"], item["lat"]),
            capacity=item["capacity"],
            current_utilization=item["current_utilization"],
        )
        session.add(warehouse)
        inserted += 1

    await session.flush()
    logger.info(
        f"Warehouses seeded: {inserted} inserted, {len(WAREHOUSES_DATA) - inserted} already existed."
    )


async def seed_contacts(session: AsyncSession, port_map: Dict[str, Port]) -> None:
    inserted = 0
    for item in CONTACTS_DATA:
        result = await session.execute(
            select(Contact).where(Contact.email == item["email"])
        )
        if result.scalar_one_or_none():
            continue

        port = port_map.get(item["port_name"])
        contact = Contact(
            name=item["name"],
            role=item["role"],
            organization=item["organization"],
            phone=item["phone"],
            email=item["email"],
            port_id=port.id if port else None,
        )
        session.add(contact)
        inserted += 1

    await session.flush()
    logger.info(
        f"Contacts seeded: {inserted} inserted, {len(CONTACTS_DATA) - inserted} already existed."
    )


async def run_seed() -> None:
    logger.info("Starting database seed for JNPT / Mumbai region...")
    async with async_session_maker() as session:
        async with session.begin():
            port_map = await seed_ports(session)
            await seed_warehouses(session)
            await seed_contacts(session, port_map)
    logger.info("Database seed completed successfully.")


if __name__ == "__main__":
    asyncio.run(run_seed())

