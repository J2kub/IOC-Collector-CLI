from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.db import Base


class Source(Base):
    __tablename__ = "sources"

    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)

    urls = relationship("URLRecord", back_populates="source")
    ip_addresses = relationship("IPAddress", back_populates="source")


class URLRecord(Base):
    __tablename__ = "urls"

    id = Column(Integer, primary_key=True)
    value = Column(String, unique=True, nullable=False, index=True)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False)

    source = relationship("Source", back_populates="urls")


class IPAddress(Base):
    __tablename__ = "ip_addresses"

    id = Column(Integer, primary_key=True)
    value = Column(String, unique=True, nullable=False, index=True)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=False)

    source = relationship("Source", back_populates="ip_addresses")