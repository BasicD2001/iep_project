import os


class Config:
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{os.environ['MYSQL_USER']}:{os.environ['MYSQL_PASSWORD']}"
        f"@{os.environ['MYSQL_HOST']}:{os.environ.get('MYSQL_PORT', '3306')}"
        f"/{os.environ['MYSQL_DATABASE']}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]
    JWT_TOKEN_LOCATION = ["headers"]
    JWT_ACCESS_TOKEN_EXPIRES_SECONDS = int(os.environ.get("JWT_ACCESS_TOKEN_EXPIRES_SECONDS", 3600))

    ROLES_FIELD = os.environ.get("ROLES_FIELD", "role")
    EMPLOYEE_ROLE = os.environ.get("EMPLOYEE_ROLE", "employee")
    DIRECTOR_ROLE = os.environ.get("DIRECTOR_ROLE", "director")

    DIRECTOR_FORENAME = os.environ.get("DIRECTOR_FORENAME", "Scrooge")
    DIRECTOR_SURNAME = os.environ.get("DIRECTOR_SURNAME", "McDuck")
    DIRECTOR_EMAIL = os.environ.get("DIRECTOR_EMAIL", "onlymoney@gmail.com")
    DIRECTOR_PASSWORD = os.environ.get("DIRECTOR_PASSWORD", "evenmoremoney")
