from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

engine = create_engine("sqlite:///stroy_sklad.db", echo=False)
Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)


class Material(Base):
    __tablename__ = "materials"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    unit = Column(String, nullable=False)
    price = Column(Float, default=0.0)
    min_qty = Column(Float, default=0.0)
    qty = Column(Float, default=0.0)

    operations = relationship("Operation", back_populates="material")


class Site(Base):
    __tablename__ = "sites"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    address = Column(String, default="")
    foreman = Column(String, default="")

    operations = relationship("Operation", back_populates="site")


class Operation(Base):
    __tablename__ = "operations"

    id = Column(Integer, primary_key=True)
    op_type = Column(String, nullable=False)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    site_id = Column(Integer, ForeignKey("sites.id"), nullable=True)
    amount = Column(Float, nullable=False)
    supplier = Column(String, default="")
    note = Column(String, default="")
    created_at = Column(DateTime, default=datetime.now)

    material = relationship("Material", back_populates="operations")
    site = relationship("Site", back_populates="operations")


def init_db():
    Base.metadata.create_all(engine)