"""Modelo de datos (SQLAlchemy). SQLite en local, PostgreSQL en producción."""

from __future__ import annotations

import json
import secrets
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, String, Text, UniqueConstraint, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker


def ahora() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    telefono: Mapped[Optional[str]] = mapped_column(String(20), unique=True)
    email_alias: Mapped[str] = mapped_column(String(32), unique=True, default=lambda: secrets.token_hex(4))
    nif: Mapped[Optional[str]] = mapped_column(String(15))
    plan: Mapped[str] = mapped_column(String(10), default="gratis")
    stripe_cliente_id: Mapped[Optional[str]] = mapped_column(String(40))
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)

    gastos: Mapped[list["Gasto"]] = relationship(back_populates="usuario")


class Gasto(Base):
    __tablename__ = "gastos"
    __table_args__ = (UniqueConstraint("usuario_id", "huella", name="gasto_unico_por_usuario"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), index=True)
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    origen: Mapped[str] = mapped_column(String(10))  # whatsapp | email
    archivo: Mapped[str] = mapped_column(String(255))
    huella: Mapped[str] = mapped_column(String(64))  # sha256 del archivo: evita duplicados
    estado: Mapped[str] = mapped_column(String(12))  # ok | dudoso | respondido | descartado | error
    extra: Mapped[bool] = mapped_column(Boolean, default=False)  # por encima del límite del plan

    fecha: Mapped[Optional[str]] = mapped_column(String(10))
    trimestre: Mapped[Optional[str]] = mapped_column(String(7), index=True)
    proveedor: Mapped[Optional[str]] = mapped_column(String(200))
    nif_emisor: Mapped[Optional[str]] = mapped_column(String(15))
    nif_receptor: Mapped[Optional[str]] = mapped_column(String(15))
    tipo_documento: Mapped[Optional[str]] = mapped_column(String(30))
    categoria: Mapped[Optional[str]] = mapped_column(String(30))
    concepto: Mapped[Optional[str]] = mapped_column(String(200))
    base_total: Mapped[Optional[float]] = mapped_column(Float)
    cuota_total: Mapped[Optional[float]] = mapped_column(Float)
    total: Mapped[Optional[float]] = mapped_column(Float)
    iva_deducible: Mapped[bool] = mapped_column(Boolean, default=False)
    cuota_deducible: Mapped[float] = mapped_column(Float, default=0.0)

    motivos: Mapped[list] = mapped_column(JSON, default=list)
    preguntas: Mapped[list] = mapped_column(JSON, default=list)
    nota_usuario: Mapped[Optional[str]] = mapped_column(Text)
    datos_ia: Mapped[Optional[dict]] = mapped_column(JSON)
    modelo: Mapped[Optional[str]] = mapped_column(String(40))
    coste_usd: Mapped[float] = mapped_column(Float, default=0.0)

    usuario: Mapped[Usuario] = relationship(back_populates="gastos")

    def motivos_texto(self) -> str:
        return "; ".join(self.motivos or [])


def crear_sesiones(url: str) -> sessionmaker:
    argumentos = {"check_same_thread": False} if url.startswith("sqlite") else {}
    motor = create_engine(url, connect_args=argumentos, json_serializer=lambda o: json.dumps(o, ensure_ascii=False))
    Base.metadata.create_all(motor)  # en producción, migraciones con Alembic
    return sessionmaker(bind=motor, expire_on_commit=False)
