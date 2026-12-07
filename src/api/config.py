
class Config:
    SECRET_KEY = "development-secret-key"

    API_USERNAME = "admin"
    API_PASSWORD = "argon2-password"

    TESTING = False

    DATABASE_URL = "sqlite:///argon2_api.db"


class TestConfig(Config):
    TESTING = True
    DATABASE_URL = "sqlite:///:memory:"
