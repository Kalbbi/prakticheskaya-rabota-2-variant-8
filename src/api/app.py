from flask import Flask

from src.api.config import Config
from src.api.routes import api
from src.models.sqlite_storage import SQLiteStorage


def create_app(config_class=Config, storage=None):
    app = Flask(__name__)
    app.config.from_object(config_class)
    db = storage or SQLiteStorage(app.config["DATABASE_URL"])
    app.storage = db
    app.register_blueprint(api)
    return app


if __name__ == "__main__":  # pragma: no cover
    application = create_app()
    application.run(debug=True)
