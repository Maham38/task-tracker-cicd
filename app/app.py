"""Task Tracker: a small Flask web app that stores tasks in MySQL."""
import os
import time

import pymysql
from flask import Flask, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "taskuser"),
    "password": os.getenv("DB_PASSWORD", "taskpass"),
    "database": os.getenv("DB_NAME", "taskdb"),
    "cursorclass": pymysql.cursors.DictCursor,
    "autocommit": True,
}


def get_connection():
    return pymysql.connect(**DB_CONFIG)


def init_db(retries=40, delay=3):
    """Wait for the MySQL container, then create the tasks table."""
    for attempt in range(1, retries + 1):
        try:
            conn = get_connection()
            with conn.cursor() as cur:
                cur.execute(
                    "CREATE TABLE IF NOT EXISTS tasks ("
                    "id INT AUTO_INCREMENT PRIMARY KEY, "
                    "title VARCHAR(255) NOT NULL, "
                    "created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)"
                )
            conn.close()
            print("Database ready.")
            return
        except pymysql.MySQLError as exc:
            print(f"Database not ready (attempt {attempt}/{retries}): {exc}")
            time.sleep(delay)
    raise RuntimeError("Could not connect to the database server")


@app.route("/")
def index():
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("SELECT id, title, created_at FROM tasks ORDER BY id DESC")
        tasks = cur.fetchall()
    conn.close()
    return render_template("index.html", tasks=tasks)


@app.route("/add", methods=["POST"])
def add_task():
    title = request.form.get("title", "").strip()
    if title:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("INSERT INTO tasks (title) VALUES (%s)", (title,))
        conn.close()
    return redirect(url_for("index"))


@app.route("/delete/<int:task_id>", methods=["POST"])
def delete_task(task_id):
    conn = get_connection()
    with conn.cursor() as cur:
        cur.execute("DELETE FROM tasks WHERE id = %s", (task_id,))
    conn.close()
    return redirect(url_for("index"))


@app.route("/health")
def health():
    """Used by the pipeline to confirm the app can reach its database."""
    try:
        conn = get_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM tasks")
            total = cur.fetchone()["total"]
        conn.close()
        return jsonify(status="ok", database="connected", tasks=total)
    except pymysql.MySQLError as exc:
        return jsonify(status="error", database=str(exc)), 500


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000)
