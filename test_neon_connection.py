import sys
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

def test_neon_connection():
    try:
        # Using the same connection string from database.py
        db_url = "postgresql+psycopg2://neondb_owner:npg_poEZx0jnOXe4@ep-old-unit-abcokzko-pooler.eu-west-2.aws.neon.tech/neondb?sslmode=require"
        
        print("🔍 Testing connection to Neon database...")
        engine = create_engine(db_url)
        
        with engine.connect() as conn:
            print("✅ Successfully connected to Neon database!")
            
            # Test a simple query
            result = conn.execute(text("SELECT version();"))
            print("📊 Database version:", result.scalar())
            
            # Check if tables exist
            result = conn.execute(text("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public';
            """))
            tables = [row[0] for row in result]
            print("📋 Existing tables:", tables or "No tables found")
            
        return True
    except SQLAlchemyError as e:
        print(f"❌ Error connecting to Neon database: {str(e)}")
        return False
    except Exception as e:
        print(f"❌ Unexpected error: {str(e)}")
        return False

if __name__ == "__main__":
    success = test_neon_connection()
    sys.exit(0 if success else 1)
