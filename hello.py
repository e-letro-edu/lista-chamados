from flask import Flask, request, jsonify, render_template, g
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path("chamados.db")
ALLOWED_STATUS = {"criado", "atendimento", "fechado"}

app = Flask(__name__)

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row  # dict-like row
    return g.db

@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS chamados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            descricao TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('criado','atendimento','fechado')),
            created_at TEXT NOT NULL
        );
        """
    )
    db.commit()

# -----------------------------
# Rotas
# -----------------------------
@app.route("/")
def home():
    init_db()
    db = get_db()
    # Busca todos para renderizar no Kanban/lista
    rows = db.execute(
        "SELECT id, titulo, descricao, status, created_at FROM chamados ORDER BY id DESC"
    ).fetchall()
    chamados = [dict(r) for r in rows]

    # Se quiser mock inicial (apenas na primeira execução, quando tabela estiver vazia)
    if not chamados:
        seed = [
            {"titulo": "Chamado 1", "descricao": "chamado legal e tal", "status": "criado"},
            {"titulo": "Chamado 2", "descricao": "chamado legal e tal", "status": "fechado"},
            {"titulo": "Chamado 3", "descricao": "chamado legal e tal", "status": "atendimento"},
            {"titulo": "Chamado 4", "descricao": "chamado legal e tal", "status": "atendimento"},
            {"titulo": "Chamado 5", "descricao": "chamado legal e tal", "status": "criado"},
        ]
        now = datetime.utcnow().isoformat()
        db.executemany(
            "INSERT INTO chamados (titulo, descricao, status, created_at) VALUES (?, ?, ?, ?)",
            [(c["titulo"], c["descricao"], c["status"], now) for c in seed],
        )
        db.commit()
        rows = db.execute(
            "SELECT id, titulo, descricao, status, created_at FROM chamados ORDER BY id DESC"
        ).fetchall()
        chamados = [dict(r) for r in rows]

    return render_template("home.html", chamados=chamados)

@app.route("/chamado/create", methods=["POST"])
def create_chamado():
    """
    Espera JSON:
    {
      "titulo": "string",
      "descricao": "string",
      "status": "criado" | "atendimento" | "fechado"   // opcional, default: "criado"
    }
    """
    init_db()

    # Garante JSON
    if not request.is_json:
        return jsonify(message="Content-Type deve ser application/json", statusCode=415), 415

    data = request.get_json(silent=True)
    if data is None:
        return jsonify(message="JSON inválido", statusCode=400), 400

    print(data)
    # Validação
    titulo = (data.get("titulo") or "").strip()
    descricao = (data.get("descricao") or "").strip()
    status = (data.get("status") or "criado").strip().lower()

    errors = {}
    if not titulo:
        errors["titulo"] = "Obrigatório."
    if not descricao:
        errors["descricao"] = "Obrigatório."
    if status not in ALLOWED_STATUS:
        errors["status"] = f"Deve ser um destes: {', '.join(sorted(ALLOWED_STATUS))}."

    if errors:
        return jsonify(message="Falha de validação", statusCode=422, errors=errors), 422

    # Inserção
    db = get_db()
    now = datetime.utcnow().isoformat()
    cur = db.execute(
        "INSERT INTO chamados (titulo, descricao, status, created_at) VALUES (?, ?, ?, ?)",
        (titulo, descricao, status, now),
    )
    db.commit()
    new_id = cur.lastrowid

    created = {
        "id": new_id,
        "titulo": titulo,
        "descricao": descricao,
        "status": status,
        "created_at": now,
    }

    # Retorna 201 com o recurso criado
    resp = jsonify(message="Created", statusCode=201, data=created)
    resp.status_code = 201
    # (Opcional) Location header para um endpoint futuro de GET /chamado/<id>
    resp.headers["Location"] = f"/chamado/{new_id}"
    return resp

# (Opcional) Endpoint para listar em JSON
@app.route("/chamados", methods=["GET"])
def list_chamados_json():
    init_db()
    rows = get_db().execute(
        "SELECT id, titulo, descricao, status, created_at FROM chamados ORDER BY id DESC"
    ).fetchall()
    return jsonify(
        message="Success",
        statusCode=200,
        data=[dict(r) for r in rows],
    ), 200

if __name__ == "__main__":
    # Executa em modo dev
    app.run(debug=True)