import os 
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker , declarative_base
from dotenv import load_dotenv

from sqlalchemy.dialects.postgresql import insert

load_dotenv()

database_url=os.getenv("DATABASE_URL")
engine =create_engine(database_url)
sessionlocal=sessionmaker(autoflush=False,
                          autocommit=False,
                          bind=engine)
base=declarative_base()

def get_db():
    db=sessionlocal()
    try:
        yield db
    finally:
        db.close()


