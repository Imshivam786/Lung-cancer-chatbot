"""
Migration Script: Create all database tables
Run this to initialize the database schema
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path to import modules
sys.path.append(str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from connection import Base
from models.case_info import CaseInfo
from models.document_chunk import DocumentChunk
from models.chat_message import ChatMessage
from config import get_settings


async def create_tables():
    """Create all tables in the database"""
    settings = get_settings()
    engine = create_async_engine(settings.async_database_url, echo=True)
    
    try:
        async with engine.begin() as conn:
            # Step 1: Enable pgvector extension
            print("📦 Enabling pgvector extension...")
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            print("✅ pgvector extension enabled")
            
            # Step 2: Create all tables
            print("\n📋 Creating tables...")
            await conn.run_sync(Base.metadata.create_all)
            print("✅ All tables created successfully!")
            
            # Step 3: Verify tables
            print("\n🔍 Verifying tables...")
            result = await conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                ORDER BY table_name
            """))
            tables = [row[0] for row in result]
            
            print("📊 Tables in database:")
            for table in tables:
                print(f"   ✓ {table}")
                
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise
    finally:
        await engine.dispose()


async def drop_and_recreate():
    """Drop all tables and recreate (USE WITH CAUTION!)"""
    settings = get_settings()
    engine = create_async_engine(settings.async_database_url, echo=True)
    
    try:
        async with engine.begin() as conn:
            print("⚠️  WARNING: Dropping all tables...")
            await conn.run_sync(Base.metadata.drop_all)
            print("✅ All tables dropped")
            
            print("\n📦 Enabling pgvector extension...")
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            
            print("\n📋 Recreating tables...")
            await conn.run_sync(Base.metadata.create_all)
            print("✅ All tables recreated successfully!")
            
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        raise
    finally:
        await engine.dispose()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Database table migration script")
    parser.add_argument(
        "--reset", 
        action="store_true", 
        help="Drop and recreate all tables (WARNING: deletes all data)"
    )
    args = parser.parse_args()
    
    if args.reset:
        confirm = input("⚠️  This will DELETE ALL DATA. Type 'yes' to confirm: ")
        if confirm.lower() == 'yes':
            asyncio.run(drop_and_recreate())
        else:
            print("❌ Operation cancelled")
    else:
        asyncio.run(create_tables())
