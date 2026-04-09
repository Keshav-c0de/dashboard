from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from dotenv import load_dotenv
import os

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./test.db")
SQL_ECHO = os.getenv("SQL_ECHO", "false").lower() == "true"

class Base(DeclarativeBase):
    pass

class Company_table(Base):
    __tablename__ = "companies"
    id : Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name : Mapped[str] = mapped_column(nullable=False)
    website : Mapped[str] = mapped_column(nullable=False)
    summary : Mapped[str] = mapped_column(nullable=True)
    ICP : Mapped[str] = mapped_column(nullable=True)


engine = create_async_engine(DATABASE_URL, echo=SQL_ECHO)
async_session_maker = async_sessionmaker(engine, expire_on_commit= False)

async def create_db_and_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_async_session():
    async with async_session_maker() as session:
        yield session
        