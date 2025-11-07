import os
from flask import Flask, render_template, request, redirect, url_for, flash
import psycopg2
import psycopg2.extras

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY")

DB_HOST = os.environ.get("POSTGRES_HOST")
DB_PORT = int(os.environ.get("POSTGRES_PORT"))
DB_NAME = os.environ.get("POSTGRES_DB")
DB_USER = os.environ.get("POSTGRES_USER")
DB_PASS = os.environ.get("POSTGRES_PASSWORD")

def get_conn():
    return psycopg2.connect(
        host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS
    )

def init_db():
    with get_conn() as conn, conn.cursor() as cur:
        # Adjust this schema if your original app used different columns.
        cur.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id SERIAL PRIMARY KEY,
                title VARCHAR(255) NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
        """)
        conn.commit()

@app.route("/", methods=["GET"])
def index():
    with get_conn() as conn:
        cur = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        cur.execute("SELECT id, title, created_at FROM items ORDER BY id DESC;")
        rows = cur.fetchall()
    # If your template uses a different name (e.g., 'students'), change 'items=rows'.
    return render_template("index.html", items=rows)

@app.route("/add", methods=["POST"])
def add():
    title = request.form.get("title", "").strip()
    if not title:
        flash("Title is required", "error")
        return redirect(url_for("index"))
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("INSERT INTO items (title) VALUES (%s);", (title,))
        conn.commit()
    flash("Item added!", "success")
    return redirect(url_for("index"))

@app.route("/delete/<int:item_id>", methods=["POST"])
def delete(item_id):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("DELETE FROM items WHERE id = %s;", (item_id,))
        conn.commit()
    flash("Item deleted", "info")
    return redirect(url_for("index"))
@app.route("/health", methods=["GET"])
def health():
    try:
        # Quick DB check
        with get_conn() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1;")
            result = cur.fetchone()
        if result and result[0] == 1:
            return {"status": "ok", "database": "connected"}, 200
        else:
            return {"status": "degraded", "database": "unknown"}, 500
    except Exception as e:
        return {"status": "error", "database": "unavailable", "error": str(e)}, 500


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
