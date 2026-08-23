# db.py
#
# All database access lives here, behind small, purpose-built functions.
# Every query uses %s placeholders with a separate params tuple — the
# database driver escapes/parameterizes these itself, so user input is
# never concatenated into SQL strings.

import os
import mysql.connector
from flask import g


def get_db():
    """
    One connection per request, stored on Flask's `g`. Reused for the whole
    request, closed automatically in close_db() via teardown_appcontext.
    """
    if "db" not in g:
        g.db = mysql.connector.connect(
            host=os.environ.get("MYSQL_HOST", "localhost"),
            port=int(os.environ.get("MYSQL_PORT", "3306")),
            user=os.environ.get("MYSQL_USER", "root"),
            password=os.environ.get("MYSQL_PASSWORD", ""),
            database=os.environ.get("MYSQL_DB", "cardiorisk"),
            autocommit=False,
        )
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_app(app):
    app.teardown_appcontext(close_db)


# ---------------------------------------------------------------- users --

def create_user(name, email, password_hash):
    db = get_db()
    cur = db.cursor()
    cur.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
        (name, email, password_hash),
    )
    db.commit()
    user_id = cur.lastrowid
    cur.close()
    return user_id


def get_user_by_email(email):
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM users WHERE email = %s", (email,))
    row = cur.fetchone()
    cur.close()
    return row


def get_user_by_id(user_id):
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
    row = cur.fetchone()
    cur.close()
    return row


# ----------------------------------------------------------- predictions --

# Column order used for the INSERT — must match FEATURE_NAMES in feature_meta.py
_FEATURE_COLUMNS = [
    "age", "sex", "cp", "trestbps", "chol", "fbs",
    "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal",
]


def save_prediction(user_id, form_values, prediction, probability, model_name):
    db = get_db()
    cur = db.cursor()

    columns = ["user_id"] + _FEATURE_COLUMNS + ["prediction", "probability", "model_name"]
    placeholders = ", ".join(["%s"] * len(columns))
    values = [user_id] + [form_values[c] for c in _FEATURE_COLUMNS] + [prediction, probability, model_name]

    query = f"INSERT INTO predictions ({', '.join(columns)}) VALUES ({placeholders})"
    cur.execute(query, values)
    db.commit()
    pred_id = cur.lastrowid
    cur.close()
    return pred_id


def count_predictions_for_user(user_id):
    db = get_db()
    cur = db.cursor()
    cur.execute("SELECT COUNT(*) FROM predictions WHERE user_id = %s", (user_id,))
    (count,) = cur.fetchone()
    cur.close()
    return count


def get_predictions_by_user(user_id, limit=None):
    db = get_db()
    cur = db.cursor(dictionary=True)
    query = "SELECT * FROM predictions WHERE user_id = %s ORDER BY created_at DESC"
    params = [user_id]
    if limit is not None:
        query += " LIMIT %s"
        params.append(limit)
    cur.execute(query, params)
    rows = cur.fetchall()
    cur.close()
    return rows


def get_prediction_by_id_for_user(pred_id, user_id):
    """
    Ownership is enforced right in the WHERE clause — a user can only ever
    fetch a row that is both the requested id AND belongs to them.
    """
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute(
        "SELECT * FROM predictions WHERE id = %s AND user_id = %s",
        (pred_id, user_id),
    )
    row = cur.fetchone()
    cur.close()
    return row


def delete_prediction_for_user(pred_id, user_id):
    """
    Same ownership check on delete. Returns True if a row was actually
    deleted, False if it didn't exist or didn't belong to this user.
    """
    db = get_db()
    cur = db.cursor()
    cur.execute(
        "DELETE FROM predictions WHERE id = %s AND user_id = %s",
        (pred_id, user_id),
    )
    db.commit()
    deleted = cur.rowcount > 0
    cur.close()
    return deleted