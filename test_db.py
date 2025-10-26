import sys
from sqlalchemy import create_engine, text

def test_connection():
    try:
        # Use the same connection string as in your database.py
        DATABASE_URL = "postgresql+psycopg2://neondb_owner:npg_poEZx0jnOXe4@ep-old-unit-abcokzko-pooler.eu-west-2.aws.neon.tech/neondb?sslmode=require"
        
        print("Attempting to connect to database...")
        engine = create_engine(DATABASE_URL)
        
        with engine.connect() as connection:
            print("Successfully connected to the database!")
            # Try a simple query
            result = connection.execute(text("SELECT version();"))
            print("Database version:", result.scalar())
            return True
            
    except Exception as e:
        print("Error connecting to the database:", str(e))
        return False

if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)
