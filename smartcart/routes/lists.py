from __future__ import annotations

from flask import Blueprint, abort, redirect, render_template, request, url_for
from sqlalchemy import select

from ..db import db
from ..models import (
    CartStatus,
    Product,
    QuantityUnit,
    WeeklyCart,
    WeeklyCartItem,
)

lists_bp = Blueprint("lists", __name__)


def _parse_product_form(form) -> dict:
    name = (form.get("name_he") or "").strip()
    if not name:
        abort(400, "name_he is required")

    try:
        qty = float(form.get("quantity_value") or 1)
    except ValueError:
        abort(400, "quantity_value must be numeric")

    unit_raw = (form.get("quantity_unit") or "units").strip()
    try:
        unit = QuantityUnit(unit_raw)
    except ValueError:
        abort(400, f"invalid unit: {unit_raw}")

    brand = (form.get("preferred_brand") or "").strip() or None
    want_cheapest = form.get("want_cheapest") in ("on", "true", "1", "yes")
    notes = (form.get("notes") or "").strip() or None

    if brand and want_cheapest:
        # User says "this brand OR cheapest" — if both are set, brand wins.
        # Most natural interpretation: clear the cheapest flag when a brand is picked.
        want_cheapest = False

    return {
        "name_he": name,
        "quantity_value": qty,
        "quantity_unit": unit,
        "preferred_brand": brand,
        "want_cheapest": want_cheapest,
        "notes": notes,
    }


# ---------- Permanent list ----------

@lists_bp.route("/")
def index():
    return redirect(url_for("lists.permanent"))


@lists_bp.route("/permanent")
def permanent():
    products = db.session.scalars(
        select(Product).where(Product.is_permanent.is_(True)).order_by(Product.id)
    ).all()
    return render_template(
        "permanent_list.html",
        products=products,
        units=list(QuantityUnit),
    )


@lists_bp.post("/permanent")
def permanent_create():
    data = _parse_product_form(request.form)
    product = Product(is_permanent=True, **data)
    db.session.add(product)
    db.session.commit()
    if request.headers.get("HX-Request"):
        return render_template(
            "_product_row.html", p=product, units=list(QuantityUnit), context="permanent"
        )
    return redirect(url_for("lists.permanent"))


@lists_bp.post("/permanent/<int:product_id>")
def permanent_update(product_id: int):
    product = db.session.get(Product, product_id) or abort(404)
    if not product.is_permanent:
        abort(404)
    data = _parse_product_form(request.form)
    for k, v in data.items():
        setattr(product, k, v)
    db.session.commit()
    if request.headers.get("HX-Request"):
        return render_template(
            "_product_row.html", p=product, units=list(QuantityUnit), context="permanent"
        )
    return redirect(url_for("lists.permanent"))


@lists_bp.post("/permanent/<int:product_id>/delete")
def permanent_delete(product_id: int):
    product = db.session.get(Product, product_id) or abort(404)
    db.session.delete(product)
    db.session.commit()
    if request.headers.get("HX-Request"):
        return ""
    return redirect(url_for("lists.permanent"))


# ---------- Weekly cart ----------

def _active_cart() -> WeeklyCart:
    """Return the most recent draft cart, creating one (pre-populated from permanent) if none."""
    cart = db.session.scalars(
        select(WeeklyCart)
        .where(WeeklyCart.status == CartStatus.DRAFT)
        .order_by(WeeklyCart.id.desc())
        .limit(1)
    ).first()
    if cart is not None:
        return cart

    cart = WeeklyCart()
    db.session.add(cart)
    db.session.flush()

    permanent_products = db.session.scalars(
        select(Product).where(Product.is_permanent.is_(True))
    ).all()
    for p in permanent_products:
        db.session.add(WeeklyCartItem(weekly_cart_id=cart.id, product_id=p.id, included=True))

    db.session.commit()
    return cart


@lists_bp.route("/weekly")
def weekly():
    cart = _active_cart()
    permanent_items = [i for i in cart.items if i.product.is_permanent]
    oneoff_items = [i for i in cart.items if not i.product.is_permanent]
    return render_template(
        "weekly_list.html",
        cart=cart,
        permanent_items=permanent_items,
        oneoff_items=oneoff_items,
        units=list(QuantityUnit),
    )


@lists_bp.post("/weekly/new")
def weekly_new():
    """Mark the current draft as abandoned (delete it) and start a fresh one."""
    current = db.session.scalars(
        select(WeeklyCart).where(WeeklyCart.status == CartStatus.DRAFT)
    ).all()
    for c in current:
        db.session.delete(c)
    db.session.commit()
    _active_cart()  # creates a new one
    return redirect(url_for("lists.weekly"))


@lists_bp.post("/weekly/items/<int:item_id>/toggle")
def weekly_toggle(item_id: int):
    item = db.session.get(WeeklyCartItem, item_id) or abort(404)
    item.included = not item.included
    db.session.commit()
    if request.headers.get("HX-Request"):
        return render_template("_weekly_row.html", i=item, units=list(QuantityUnit))
    return redirect(url_for("lists.weekly"))


@lists_bp.post("/weekly/items/<int:item_id>/quantity")
def weekly_set_quantity(item_id: int):
    item = db.session.get(WeeklyCartItem, item_id) or abort(404)
    raw = request.form.get("override_quantity_value", "").strip()
    if raw == "":
        item.override_quantity_value = None
    else:
        try:
            item.override_quantity_value = float(raw)
        except ValueError:
            abort(400)
    db.session.commit()
    if request.headers.get("HX-Request"):
        return render_template("_weekly_row.html", i=item, units=list(QuantityUnit))
    return redirect(url_for("lists.weekly"))


@lists_bp.post("/weekly/oneoff")
def weekly_add_oneoff():
    cart = _active_cart()
    data = _parse_product_form(request.form)
    product = Product(is_permanent=False, **data)
    db.session.add(product)
    db.session.flush()
    item = WeeklyCartItem(weekly_cart_id=cart.id, product_id=product.id, included=True)
    db.session.add(item)
    db.session.commit()
    if request.headers.get("HX-Request"):
        return render_template("_weekly_row.html", i=item, units=list(QuantityUnit))
    return redirect(url_for("lists.weekly"))


@lists_bp.post("/weekly/items/<int:item_id>/delete")
def weekly_delete_item(item_id: int):
    item = db.session.get(WeeklyCartItem, item_id) or abort(404)
    product = item.product
    db.session.delete(item)
    # If it was a one-off (only existed for this week), delete the product too.
    if not product.is_permanent:
        db.session.delete(product)
    db.session.commit()
    if request.headers.get("HX-Request"):
        return ""
    return redirect(url_for("lists.weekly"))
