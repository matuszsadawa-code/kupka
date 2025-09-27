#!/usr/bin/env python3
"""
Database initialization script for Grid Futures Trader.
Creates all necessary tables using SQLAlchemy models.
"""

import sys
import os
import traceback
from pathlib import Path

# Add the app directory to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import create_engine, text
from app.infrastructure.persistence.models import Base
from app.infrastructure.persistence.models import *  # Import all models

def init_database():
    """Initialize the database with all tables."""
    try:
        # Use absolute path for database
        db_path = project_root / "grid_trader.db"
        database_url = f"sqlite:///{db_path}"
        
        print(f"🔄 Initializing database...")
        print(f"📁 Database path: {db_path}")
        print(f"📁 Database URL: {database_url}")
        print(f"📁 Database exists: {db_path.exists()}")
        
        # Create engine with absolute path
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            echo=True  # Show SQL statements
        )
        
        # Create all tables
        print("🔧 Creating tables...")
        Base.metadata.create_all(bind=engine)
        
        print("✅ Database initialized successfully!")
        
        # List created tables
        tables = list(Base.metadata.tables.keys())
        print(f"📋 Created tables: {', '.join(tables)}")
        
        # Test connection
        with engine.connect() as conn:
            result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table';"))
            db_tables = [row[0] for row in result.fetchall()]
            print(f"📊 Tables in database: {', '.join(db_tables)}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        print(f"Error type: {type(e).__name__}")
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = init_database()
    sys.exit(0 if success else 1)