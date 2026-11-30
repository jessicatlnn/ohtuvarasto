import os
import secrets
import sqlite3
from pathlib import Path

from flask import (
    Blueprint,
    Flask,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

warehouse = Blueprint("warehouse", __name__)
MAX_STORAGE_NAME_LENGTH = 50


def get_database():
    if "database" not in g:
        g.database = sqlite3.connect(current_app.config["DATABASE"])
        g.database.row_factory = sqlite3.Row
    return g.database


def close_database(_error=None):
    connection = g.pop("database", None)
    if connection is not None:
        connection.close()


def balance_update(operation):
    if operation == "add":
        return (
            """
            UPDATE storages SET balance = balance + ?
            WHERE id = ? AND balance + ? <= capacity
            """,
            "Items added.",
            "There is not enough capacity for that quantity.",
        )
    return (
        """
        UPDATE storages SET balance = balance - ?
        WHERE id = ? AND balance >= ?
        """,
        "Items taken.",
        "There are not enough items in the storage.",
    )


def report_balance_update(database, cursor, storage_id, success, failure):
    if cursor.rowcount:
        database.commit()
        flash(success, "success")
    else:
        database.rollback()
        exists = database.execute(
            "SELECT 1 FROM storages WHERE id = ?", (storage_id,)
        ).fetchone()
        flash(failure if exists else "Storage not found.", "error")


def change_balance(storage_id, quantity, operation):
    database = get_database()
    query, success, failure = balance_update(operation)
    cursor = database.execute(query, (quantity, storage_id, quantity))
    report_balance_update(database, cursor, storage_id, success, failure)


def process_quantity(storage_id, operation):
    try:
        quantity = int(request.form.get("quantity", ""))
    except ValueError:
        quantity = 0

    if quantity <= 0:
        flash("Quantity must be a positive integer.", "error")
    else:
        change_balance(storage_id, quantity, operation)
    return redirect(url_for("warehouse.index"))


def storage_name():
    name = request.form.get("name", "").strip()
    if not name:
        flash("Enter a name for the storage.", "error")
        return None

    if len(name) > MAX_STORAGE_NAME_LENGTH:
        flash(
            "Storage names must be "
            f"{MAX_STORAGE_NAME_LENGTH} characters or fewer.",
            "error",
        )
        return None
    return name


def storage_form_data():
    name = storage_name()
    if not name:
        return None
    try:
        capacity = int(request.form.get("capacity", ""))
    except ValueError:
        capacity = 0
    if capacity <= 0:
        flash("Capacity must be a positive integer.", "error")
        return None
    return name, capacity


@warehouse.get("/")
def index():
    storages = get_database().execute(
        "SELECT id, name, capacity, balance FROM storages ORDER BY id"
    ).fetchall()
    return render_template("index.html", storages=storages)


@warehouse.post("/storages")
def create_storage():
    storage = storage_form_data()
    if storage:
        database = get_database()
        database.execute(
            "INSERT INTO storages (name, capacity) VALUES (?, ?)",
            storage,
        )
        database.commit()
        flash("Storage created.", "success")
    return redirect(url_for("warehouse.index"))


@warehouse.post("/storages/<int:storage_id>/add")
def add_items(storage_id):
    return process_quantity(storage_id, "add")


@warehouse.post("/storages/<int:storage_id>/take")
def take_items(storage_id):
    return process_quantity(storage_id, "take")


def initialize_database(database_path):
    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS storages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                capacity INTEGER NOT NULL CHECK (capacity > 0),
                balance INTEGER NOT NULL DEFAULT 0
                    CHECK (balance >= 0 AND balance <= capacity)
            )
            """
        )
    finally:
        connection.close()


def create_app(database_path=None):
    application = Flask(__name__)
    application.config["SECRET_KEY"] = (
        os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    )
    application.config["DATABASE"] = database_path or (
        Path(__file__).resolve().parent / "instance" / "warehouse.sqlite3"
    )
    Path(application.config["DATABASE"]).parent.mkdir(
        parents=True, exist_ok=True
    )
    initialize_database(application.config["DATABASE"])
    application.teardown_appcontext(close_database)
    application.register_blueprint(warehouse)
    return application


app = create_app()
