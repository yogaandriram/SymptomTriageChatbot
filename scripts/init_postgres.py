import asyncio
import sys
import os

# Add the root directory to sys.path to import app
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.client import engine
from app.db.models import Base

async def init_db():
    print("Initializing PostgreSQL Database Schema...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("PostgreSQL initialization complete.")

if __name__ == "__main__":
    asyncio.run(init_db())
