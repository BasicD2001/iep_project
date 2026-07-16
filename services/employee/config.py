import os


class Config:
    MONGO_URI = os.environ["MONGO_URI"]
    MONGO_DATABASE = os.environ.get("MONGO_DATABASE", "iep_fund")
    REDIS_HOST = os.environ["REDIS_HOST"]
    REDIS_PORT = int(os.environ.get("REDIS_PORT", 6379))

    JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]
    JWT_TOKEN_LOCATION = ["headers"]

    ROLES_FIELD = os.environ.get("ROLES_FIELD", "role")
    EMPLOYEE_ROLE = os.environ.get("EMPLOYEE_ROLE", "employee")
