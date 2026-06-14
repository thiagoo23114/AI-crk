import os
import secrets
from flask import Flask, request, jsonify, render_template, session, redirect, url_for
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
import database
import memory_manager

# Load environment
env_path = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=env_path)

app = Flask(__name__, template_folder="templates", static_folder="static")

# Security Configuration
SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(24)
app.secret_key = SECRET_KEY

# Set cookie security flags
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
)

ACCESS_PASSWORD = os.getenv("ACCESS_PASSWORD")


def is_gmail_email(email):
    return isinstance(email, str) and email.lower().strip().endswith("@gmail.com")

@app.before_request
def check_login():
    # Allow access to index page, login endpoint, status checks, and static files
    allowed_routes = ["/", "/login", "/register", "/api/status"]
    if request.path in allowed_routes or request.path.startswith("/static/"):
        return None
        
    # Protect all other routes (especially API)
    if not session.get("logged_in"):
        if request.path.startswith("/api/"):
            return jsonify({"error": "No autorizado. Por favor inicie sesión.", "authenticated": False}), 401
        return redirect(url_for("index_page"))

@app.route("/")
def index_page():
    return render_template("index.html")

@app.route("/register", methods=["POST"])
def register():
    data = request.json or {}
    email = (data.get("email") or "").strip()
    password = (data.get("password") or "").strip()

    if not email or not password:
        return jsonify({"success": False, "error": "Correo y contraseña son obligatorios."}), 400

    if not is_gmail_email(email):
        return jsonify({"success": False, "error": "Solo se aceptan cuentas de Gmail para este portal."}), 400

    if len(password) < 8:
        return jsonify({"success": False, "error": "La contraseña debe tener al menos 8 caracteres."}), 400

    if database.get_user_by_email(email):
        return jsonify({"success": False, "error": "Este correo ya está registrado."}), 409

    password_hash = generate_password_hash(password)
    database.create_user(email, password_hash)

    return jsonify({
        "success": True,
        "message": "Cuenta creada correctamente.",
        "user": {"email": email.lower()}
    }), 201


@app.route("/login", methods=["POST"])
def login():
    data = request.json or {}
    email = (data.get("email") or "").strip().lower()
    password = (data.get("password") or "").strip()

    if not email or not password:
        return jsonify({"success": False, "error": "Ingresa tu correo Gmail y tu contraseña."}), 400

    user = database.get_user_by_email(email)
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"success": False, "error": "Correo o contraseña incorrectos."}), 401

    session["logged_in"] = True
    session["user_email"] = email
    session.permanent = True
    return jsonify({"success": True, "message": "Autenticación exitosa.", "user": {"email": email}})

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Sesión cerrada."})

@app.route("/api/status", methods=["GET"])
def auth_status():
    return jsonify({
        "authenticated": bool(session.get("logged_in")),
        "user_email": session.get("user_email")
    })

@app.route("/api/characters", methods=["GET"])
def get_characters():
    return jsonify({
        "characters": memory_manager.CHARACTERS_LIST
    })

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json or {}
    character_id = data.get("character_id")
    message = data.get("message", "").strip()
    
    if not character_id or not message:
        return jsonify({"error": "Faltan parámetros requeridos (character_id, message)."}), 400
        
    if character_id not in memory_manager.CHARACTERS_MAP:
        return jsonify({"error": "Personaje no válido."}), 400
        
    # Generate chat response
    response_text = memory_manager.generate_response(character_id, message)
    
    return jsonify({
        "response": response_text
    })

@app.route("/api/memory", methods=["GET"])
def get_memory():
    character_id = request.args.get("character_id")
    
    if character_id:
        if character_id not in memory_manager.CHARACTERS_MAP:
            return jsonify({"error": "Personaje no válido."}), 400
        # Return memories for specific character
        mems = database.get_memories(character_id)
        return jsonify({"memories": mems})
    else:
        # Return all structured memories
        all_mems = database.get_all_memories_structured()
        return jsonify({"memories": all_mems})

@app.route("/api/chat/history", methods=["GET"])
def get_chat_history():
    character_id = request.args.get("character_id")
    if not character_id or character_id not in memory_manager.CHARACTERS_MAP:
        return jsonify({"error": "Personaje no válido."}), 400
        
    history = database.get_history(character_id, limit=30)
    return jsonify({"history": history})

@app.route("/api/clear", methods=["POST"])
def clear_all_data():
    database.clear_data()
    return jsonify({"success": True, "message": "Historiales y memorias limpiados exitosamente."})

if __name__ == "__main__":
    print("Iniciando servidor en puerto 5000. Autenticación con cuentas Gmail registradas.")
    app.run(host="127.0.0.1", port=5000, debug=True)
