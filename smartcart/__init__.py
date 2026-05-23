from __future__ import annotations

from flask import Flask

from .config import Config
from .db import db


def create_app(config: type[Config] | Config | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config or Config)

    db.init_app(app)

    from .routes.lists import lists_bp
    from .routes.compare import compare_bp
    from .routes.checkout import checkout_bp

    app.register_blueprint(lists_bp)
    app.register_blueprint(compare_bp, url_prefix="/compare")
    app.register_blueprint(checkout_bp, url_prefix="/checkout")

    with app.app_context():
        db.create_all()

    return app
