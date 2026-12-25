from flask import Flask, g, render_template

from .config import Config
from .extensions import db


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    db.init_app(app)

    from . import models  # noqa: F401  (register models with SQLAlchemy)
    from .cli import register_cli
    from .routes.account import account_bp
    from .routes.auth import auth_bp
    from .routes.collections import collections_bp
    from .routes.main import main_bp
    from .routes.snippets import snippets_bp
    from .security import csrf_protect, generate_csrf_token, load_current_user

    app.before_request(load_current_user)
    app.before_request(csrf_protect)

    @app.context_processor
    def inject_globals():
        return {
            "current_user": getattr(g, "user", None),
            "csrf_token": generate_csrf_token,
        }

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(snippets_bp)
    app.register_blueprint(collections_bp)
    app.register_blueprint(account_bp)
    register_cli(app)

    @app.route("/health")
    def health():
        return {"status": "ok", "app": "SnippetVault"}

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def forbidden(error):
        return render_template("errors/403.html"), 403

    with app.app_context():
        db.create_all()

    return app
