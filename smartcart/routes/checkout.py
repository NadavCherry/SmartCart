from __future__ import annotations

from flask import Blueprint, render_template

checkout_bp = Blueprint("checkout", __name__)


@checkout_bp.route("/")
def index():
    # Phase 4 will replace this with the auto-checkout flow.
    return render_template("placeholder.html", title="מילוי עגלה אוטומטי", phase=4)
