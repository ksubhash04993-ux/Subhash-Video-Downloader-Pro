from flask import Flask, request, jsonify, session, send_file
import yt_dlp, os, sqlite3, uuid
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "subhash-secret-key"

DB = "users.db"
DOWNLOADS = "downloads"
COOKIES = "cookies/instagram.txt"

os.makedirs(DOWNLOADS, exist_ok=True)
os.makedirs("cookies", exist_ok=True)

# ---------- DB ----------
def get_db():
    return sqlite3.connect(DB)

with get_db() as db:
    db.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

# ---------- AUTH ----------
@app.route("/register", methods=["POST"])
def register():
    data = request.json
    try:
        with get_db() as db:
            db.execute(
                "INSERT INTO users(username,password) VALUES (?,?)",
                (data["username"], generate_password_hash(data["password"]))
            )
        return jsonify(success=True)
    except:
        return jsonify(error="User already exists")

@app.route("/login", methods=["POST"])
def login():
    data = request.json
    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE username=?",
        (data["username"],)
    ).fetchone()

    if user and check_password_hash(user[2], data["password"]):
        session["user"] = data["username"]
        return jsonify(success=True)
    return jsonify(error="Invalid credentials")

@app.route("/logout")
def logout():
    session.clear()
    return jsonify(success=True)

# ---------- DOWNLOAD ----------
@app.route("/download", methods=["POST"])
def download():
    if "user" not in session:
        return jsonify(error="Login required"), 401

    data = request.json
    url = data["url"]
    audio = data.get("audio", False)

    file_id = str(uuid.uuid4())
    out = f"{DOWNLOADS}/{file_id}.%(ext)s"

    ydl_opts = {
        "format": "bestaudio/best" if audio else "best[height<=720]",
        "outtmpl": out,
        "noplaylist": True
    }

    # Instagram private support
    if "instagram.com" in url:
        ydl_opts["cookiefile"] = COOKIES

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = f"{file_id}.{info['ext']}"

    return jsonify(success=True, file=filename)

@app.route("/file/<name>")
def file(name):
    return send_file(f"{DOWNLOADS}/{name}", as_attachment=True)

app.run(debug=True)
