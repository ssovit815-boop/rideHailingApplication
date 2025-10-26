import os
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

def test_connection():
    # Try both possible database URL formats
    urls_to_try = [
        os.getenv("DATABASE_URL"),
        "postgresql+psycopg2://postgres:postgres@localhost/ridehailing",
        "postgresql://postgres:postgres@localhost:5432/ridehailing"
    ]
    
    for url in urls_to_try:
        if not url:
            continue
            
        print(f"\nTrying to connect to: {url}")
        try:
            engine = create_engine(url)
            with engine.connect() as conn:
                print("✅ Successfully connected to the database!")
                # Try to get database version
                result = conn.execute("SELECT version();")
                print("Database version:", result.scalar())
                return True
        except Exception as e:
            print(f"❌ Connection failed: {str(e)}")
    
    print("\nAll connection attempts failed. Please check:")
    print("1. Is the database server running?")
    print("2. Are the database credentials correct?")
    print("3. Is the database host and port accessible?")
    print("4. Does the database exist and do you have permissions?")
    return False

if __name__ == "__main__":
    test_connection()
