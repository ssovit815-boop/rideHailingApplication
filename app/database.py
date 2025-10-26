from sqlalchemy import create_engine, inspect, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
import os
from dotenv import load_dotenv
from sqlalchemy.exc import OperationalError, ProgrammingError
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()

# Database URL from environment or use the provided Neon URL
DEFAULT_DB_URL = "postgresql+psycopg2://neondb_owner:npg_poEZx0jnOXe4@ep-old-unit-abcokzko-pooler.eu-west-2.aws.neon.tech/neondb?sslmode=require"
DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_DB_URL)

# Create engine with connection pooling
engine = create_engine(
    DATABASE_URL,
    pool_size=5,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=300,  # Recycle connections after 5 minutes (Neon's connection limit)
    pool_pre_ping=True,  # Enable connection health checks
    connect_args={
        'connect_timeout': 10,  # 10 second connection timeout
        'keepalives': 1,        # Enable keepalive
        'keepalives_idle': 30,  # Send keepalive every 30 seconds
        'keepalives_interval': 10,  # Resend unacknowledged keepalives every 10 seconds
        'keepalives_count': 5,  # Consider connection dead after 5 failed keepalives
    }
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def create_tables(dry_run: bool = False):
    """
    Create all tables defined in models if they don't exist.
    
    Args:
        dry_run: If True, only logs what would be done without making changes
    
    Returns:
        bool: True if successful, False otherwise
    """
    from sqlalchemy import text, exc
    from sqlalchemy.schema import CreateTable, DropTable
    
    # Import models to ensure they are registered with SQLAlchemy
    from app import models  # noqa: F401
    
    logger.info("🚀 Starting database initialization...")
    
    if dry_run:
        logger.info("🔍 Dry run mode - no changes will be made to the database")
    
    # Use a single connection and transaction for the entire operation
    with engine.connect() as conn:
        # Set a statement timeout (30 seconds)
        conn.execute(text("SET statement_timeout = 30000"))
        
        # Begin a transaction if one isn't already started
        transaction = conn.begin() if not conn.in_transaction() else None
        
        try:
            logger.info("🔧 Checking/creating enum types...")
            # Create enum types first if they don't exist
            enum_types = [
                ("ridestatus", ["'requested'" , "'driver_assigned'", "'driver_arrived'", 
                              "'in_progress'", "'completed'", "'cancelled'"]),
                ("driverstatus", ["'offline'", "'available'", "'in_ride'", "'unavailable'"]),
                ("paymentstatus", ["'pending'", "'completed'", "'failed'", "'refunded'"])
                ]
                
            for enum_name, values in enum_types:
                check_sql = text(
                    "SELECT 1 FROM pg_type WHERE typname = :enum_name"
                )
                if not conn.execute(check_sql, {"enum_name": enum_name}).scalar():
                    values_str = ", ".join(values)
                    create_sql = f"CREATE TYPE {enum_name} AS ENUM ({values_str})"
                    logger.info(f"  - Creating enum type: {enum_name}")
                    if not dry_run:
                        conn.execute(text(create_sql))
                else:
                    logger.debug(f"  - Enum type {enum_name} already exists")

            # Define tables in dependency order
            tables_in_order = [
                'users',
                'drivers',
                'rides',
                'payments',
                'driver_location_history'
            ]

            # Create tables in dependency order
            logger.info("🔨 Checking/creating tables...")
            for table_name in tables_in_order:
                table = Base.metadata.tables[table_name]
                if not engine.dialect.has_table(conn, table_name):
                    logger.info(f"  - Creating table: {table_name}")
                    if not dry_run:
                        conn.execute(CreateTable(table, if_not_exists=True))
                else:
                    logger.debug(f"  - Table {table_name} already exists")

            # Create indexes after tables are created
            logger.info("📊 Checking/creating indexes...")
            for table in Base.metadata.tables.values():
                for index in table.indexes:
                    check_index_sql = text("""
                        SELECT 1 FROM pg_indexes 
                        WHERE tablename = :table AND indexname = :index
                    """)

                    if not conn.execute(
                        check_index_sql,
                        {"table": table.name, "index": index.name}
                    ).scalar():
                        columns = ", ".join(col.name for col in index.columns)
                        logger.info(f"  - Creating index {index.name} on {table.name}({columns})")
                        if not dry_run:
                            create_index_sql = text(
                                f"CREATE INDEX {index.name} ON {table.name} ({columns})"
                            )
                            conn.execute(create_index_sql)
                    else:
                        logger.debug(f"  - Index {index.name} on {table.name} already exists")

            logger.info("✅ Database initialization completed successfully")
            # Only commit if we started the transaction
            if transaction is not None:
                transaction.commit()
            return True
                
        except Exception as e:
            logger.error(f"Error creating database tables: {str(e)}")
            # Only rollback if we started the transaction
            if 'transaction' in locals() and transaction is not None:
                transaction.rollback()
            raise

def check_database_connection():
    # Check if the database is accessible with detailed error reporting
    try:
        with engine.connect() as connection:
            # Test with a simple query
            result = connection.execute(text("SELECT 1"))
            if result.scalar() == 1:
                logger.info("✅ Database connection successful")
                return True
            return False
    except Exception as e:
        # Log more specific error details
        if "password authentication failed" in str(e).lower():
            logger.error("Authentication failed. Please check your database credentials.")
        elif "could not connect to server" in str(e).lower():
            logger.error("Could not connect to the database server. Is it running?")
        elif "does not exist" in str(e).lower():
            logger.error("The specified database does not exist.")
        return False

# Flag to track if tables have been created
tables_created = False

def get_db():
    """Dependency for getting database session"""
    global tables_created
    db = SessionLocal()
    try:
        # Verify connection
        if not check_database_connection():
            raise RuntimeError("Could not connect to the database")
            
        # Create tables only once
        if not tables_created:
            create_tables()
            tables_created = True
        
        yield db
    except Exception as e:
        logger.error(f"Database error: {str(e)}")
        if db.in_transaction():
            db.rollback()
        raise
    finally:
        db.close()

@contextmanager
def get_db_session():
    """Context manager for database sessions with automatic rollback on error"""
    global tables_created
    db = SessionLocal()
    try:
        # Verify connection
        if not check_database_connection():
            raise RuntimeError("Could not connect to the database")
            
        # Create tables only once
        if not tables_created:
            create_tables()
            tables_created = True
            
        yield db
        if db.in_transaction():
            db.commit()
    except Exception as e:
        logger.error(f"Database session error: {str(e)}")
        if db.in_transaction():
            db.rollback()
        raise
    finally:
        db.close()

# Initialize database tables when this module is imported
# This ensures tables are created when the application starts
if os.getenv("AUTO_CREATE_TABLES", "true").lower() == "true":
    try:
        if check_database_connection():
            create_tables()
        else:
            logger.warning("Skipping automatic table creation: Could not connect to the database")
    except Exception as e:
        logger.error(f"Error during automatic table creation: {str(e)}")
