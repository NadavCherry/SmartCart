from __future__ import annotations

from flask import Blueprint, render_template

compare_bp = Blueprint("compare", __name__)


@compare_bp.route("/")
def index():
    # Phase 2 will replace this with the real comparison kickoff.
    return render_template("placeholder.html", title="השוואת מחירים", phase=2)
