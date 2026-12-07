from sqlalchemy import Boolean, Float, String, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    username: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))


class Bike(Base):
    __tablename__ = "bikes"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    bike_number: Mapped[str] = mapped_column(String(4), unique=True, index=True)
    status: Mapped[str] = mapped_column(
        String(20), default="available", server_default=text("'available'")
    )
    gps_code: Mapped[str | None] = mapped_column(String(120), unique=True)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)


class GPSDevice(Base):
    __tablename__ = "gps_devices"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    gps_code: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    latitude: Mapped[float | None] = mapped_column(Float)
    longitude: Mapped[float | None] = mapped_column(Float)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    api_token_hash: Mapped[str | None] = mapped_column(String(64))
