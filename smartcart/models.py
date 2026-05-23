from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import db


class QuantityUnit(str, enum.Enum):
    GRAM = "g"
    KILOGRAM = "kg"
    MILLILITER = "ml"
    LITER = "l"
    UNIT = "units"


class Chain(str, enum.Enum):
    RAMI_LEVY = "rami_levy"
    KESHET_TEAMIM = "keshet_teamim"
    VICTORY = "victory"
    TIV_TAAM = "tiv_taam"
    HAZI_HINAM = "hazi_hinam"
    CARREFOUR = "carrefour"


CHAIN_LABELS_HE: dict[Chain, str] = {
    Chain.RAMI_LEVY: "רמי לוי",
    Chain.KESHET_TEAMIM: "קשת טעמים",
    Chain.VICTORY: "ויקטורי",
    Chain.TIV_TAAM: "טיב טעם",
    Chain.HAZI_HINAM: "חצי חינם",
    Chain.CARREFOUR: "קרפור",
}


class RunStatus(str, enum.Enum):
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class CartStatus(str, enum.Enum):
    DRAFT = "draft"
    COMPARED = "compared"
    CHECKED_OUT = "checked_out"


class Product(db.Model):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name_he: Mapped[str] = mapped_column(String(200), nullable=False)
    quantity_value: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    quantity_unit: Mapped[QuantityUnit] = mapped_column(
        Enum(QuantityUnit), nullable=False, default=QuantityUnit.UNIT
    )
    preferred_brand: Mapped[str | None] = mapped_column(String(120), nullable=True)
    want_cheapest: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_permanent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class WeeklyCart(db.Model):
    __tablename__ = "weekly_carts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    status: Mapped[CartStatus] = mapped_column(
        Enum(CartStatus), nullable=False, default=CartStatus.DRAFT
    )

    items: Mapped[list["WeeklyCartItem"]] = relationship(
        back_populates="cart", cascade="all, delete-orphan", lazy="selectin"
    )


class WeeklyCartItem(db.Model):
    __tablename__ = "weekly_cart_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    weekly_cart_id: Mapped[int] = mapped_column(
        ForeignKey("weekly_carts.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    included: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    override_quantity_value: Mapped[float | None] = mapped_column(Float, nullable=True)

    cart: Mapped[WeeklyCart] = relationship(back_populates="items")
    product: Mapped[Product] = relationship(lazy="joined")

    @property
    def effective_quantity(self) -> float:
        if self.override_quantity_value is not None:
            return self.override_quantity_value
        return self.product.quantity_value


class ComparisonRun(db.Model):
    __tablename__ = "comparison_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    weekly_cart_id: Mapped[int] = mapped_column(
        ForeignKey("weekly_carts.id", ondelete="CASCADE"), nullable=False
    )
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    status: Mapped[RunStatus] = mapped_column(
        Enum(RunStatus), nullable=False, default=RunStatus.RUNNING
    )


class ProductMatch(db.Model):
    __tablename__ = "product_matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comparison_run_id: Mapped[int] = mapped_column(
        ForeignKey("comparison_runs.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False
    )
    chain: Mapped[Chain] = mapped_column(Enum(Chain), nullable=False)
    found: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    matched_title_he: Mapped[str | None] = mapped_column(String(300), nullable=True)
    matched_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    matched_size_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    matched_size_unit: Mapped[QuantityUnit | None] = mapped_column(
        Enum(QuantityUnit), nullable=True
    )
    unit_price_nis: Mapped[float | None] = mapped_column(Float, nullable=True)
    extended_price_nis: Mapped[float | None] = mapped_column(Float, nullable=True)
    used_average_fallback: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class ChainTotal(db.Model):
    __tablename__ = "chain_totals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comparison_run_id: Mapped[int] = mapped_column(
        ForeignKey("comparison_runs.id", ondelete="CASCADE"), nullable=False
    )
    chain: Mapped[Chain] = mapped_column(Enum(Chain), nullable=False)
    total_nis: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    items_found_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    items_missing_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
