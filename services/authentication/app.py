import time
from datetime import timedelta

from flask import Flask, jsonify, request
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    get_jwt,
    get_jwt_identity,
    jwt_required,
)
from sqlalchemy.exc import IntegrityError, OperationalError
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from models import User, db
from validation import ValidationError, is_valid_email, require_field


def _wait_for_database(app, attempts=60, delay_seconds=2):
    with app.app_context():
        for attempt in range(1, attempts + 1):
            try:
                db.engine.connect().close()
                return
            except OperationalError:
                if attempt == attempts:
                    raise
                time.sleep(delay_seconds)


def _seed_director(app):
    # Every gunicorn worker (and every replica) runs this at startup, so two
    # processes can race on both schema creation and the director insert.
    # Whichever loses either race is left with a "table already
    # exists"/duplicate-key/deadlock error from the database, which just
    # means a sibling process already did the job -- safe to ignore.
    with app.app_context():
        try:
            db.create_all()
        except (IntegrityError, OperationalError):
            db.session.rollback()

        if User.query.filter_by(email=app.config["DIRECTOR_EMAIL"]).first() is not None:
            return

        director = User(
            forename=app.config["DIRECTOR_FORENAME"],
            surname=app.config["DIRECTOR_SURNAME"],
            email=app.config["DIRECTOR_EMAIL"],
            password_hash=generate_password_hash(app.config["DIRECTOR_PASSWORD"]),
            role=app.config["DIRECTOR_ROLE"],
        )
        db.session.add(director)
        try:
            db.session.commit()
        except (IntegrityError, OperationalError):
            db.session.rollback()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(
        seconds=app.config["JWT_ACCESS_TOKEN_EXPIRES_SECONDS"]
    )

    db.init_app(app)
    JWTManager(app)

    _wait_for_database(app)
    _seed_director(app)

    register_routes(app)
    return app


def register_routes(app):
    @app.get("/health")
    def health():
        return "", 200

    @app.post("/register")
    def register():
        body = request.get_json(silent=True) or {}
        try:
            forename = require_field(body, "forename")
            surname = require_field(body, "surname")
            email = require_field(body, "email")
            password = require_field(body, "password")

            if not is_valid_email(email):
                raise ValidationError("Invalid email.")
            if len(password) < 8:
                raise ValidationError("Invalid password.")
            if User.query.filter_by(email=email).first() is not None:
                raise ValidationError("Email already exists.")
        except ValidationError as error:
            return jsonify(message=str(error)), 400

        user = User(
            forename=forename,
            surname=surname,
            email=email,
            password_hash=generate_password_hash(password),
            role=app.config["EMPLOYEE_ROLE"],
        )
        db.session.add(user)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify(message="Email already exists."), 400
        return "", 200

    @app.post("/login")
    def login():
        body = request.get_json(silent=True) or {}
        try:
            email = require_field(body, "email")
            password = require_field(body, "password")

            if not is_valid_email(email):
                raise ValidationError("Invalid email.")

            user = User.query.filter_by(email=email).first()
            if user is None or not check_password_hash(user.password_hash, password):
                raise ValidationError("Invalid credentials.")
        except ValidationError as error:
            return jsonify(message=str(error)), 400

        additional_claims = {
            "forename": user.forename,
            "surname": user.surname,
            app.config["ROLES_FIELD"]: user.role,
        }
        access_token = create_access_token(identity=user.email, additional_claims=additional_claims)
        return jsonify(accessToken=access_token), 200

    @app.post("/delete")
    @jwt_required()
    def delete():
        email = get_jwt_identity()
        user = User.query.filter_by(email=email).first()
        if user is None:
            return jsonify(message="Unknown user."), 400

        db.session.delete(user)
        db.session.commit()
        return "", 200


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
