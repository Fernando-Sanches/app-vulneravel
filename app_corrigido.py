"""
APLICACAO PROPOSITALMENTE VULNERAVEL - USO EXCLUSIVO PARA TESTAR FERRAMENTAS
DE ANALISE DE SEGURANCA (SecureCoder). NAO FACA DEPLOY EM PRODUCAO.
"""
import ast
import hashlib
import operator
import os
import pickle
import sqlite3
import subprocess

from flask import Flask, request, render_template, render_template_string
from werkzeug.utils import secure_filename

app = Flask(__name__)

SECRET_KEY = os.environ.get("SECRET_KEY", "")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
AWS_ACCESS_KEY_ID = os.environ.get("AWS_ACCESS_KEY_ID", "")
app.config["SECRET_KEY"] = SECRET_KEY

DB_PATH = "users.db"

OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def safe_eval_node(node):
    if isinstance(node, ast.Expression):
        return safe_eval_node(node.body)
    elif isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    elif isinstance(node, ast.BinOp) and type(node.op) in OPERATORS:
        left = safe_eval_node(node.left)
        right = safe_eval_node(node.right)
        return OPERATORS[type(node.op)](left, right)
    elif isinstance(node, ast.UnaryOp) and type(node.op) in OPERATORS:
        operand = safe_eval_node(node.operand)
        return OPERATORS[type(node.op)](operand)
    else:
        raise ValueError("Unsupported expression")


def evaluate_math(expr):
    tree = ast.parse(expr, mode="eval")
    return safe_eval_node(tree)


def hash_password(password: str) -> str:
    salt = os.environ.get("PASSWORD_SALT", "default_salt").encode()
    return hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1).hex()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, password TEXT)"
    )
    conn.execute("DELETE FROM users")
    conn.execute(
        "INSERT INTO users (name, password) VALUES (?, ?)",
        ("admin", hash_password(ADMIN_PASSWORD)),
    )
    for extra in ("maria", "joao"):
        conn.execute(
            "INSERT INTO users (name, password) VALUES (?, ?)",
            (extra, hash_password("")),
        )
    conn.commit()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/erro")
def erro():
    return 1 / 0


@app.route("/user")
def get_user():
    name = request.args.get("name", "")
    conn = sqlite3.connect(DB_PATH)
    query = "SELECT id, name FROM users WHERE name = ?"
    rows = conn.execute(query, (name,)).fetchall()
    conn.close()
    return {"users": rows}


@app.route("/hello")
def hello():
    name = request.args.get("name", "mundo")
    return render_template_string("<h1>Ola, {{ name }}!</h1>", name=name)


@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    if not all(c.isalnum() or c in ".-" for c in host) or host.startswith("-"):
        return "Invalid host", 400
    try:
        output = subprocess.check_output(["ping", "-c", "1", host], shell=False)
        return output
    except subprocess.CalledProcessError as e:
        return e.output or "Ping failed", 500


@app.route("/calc")
def calc():
    expr = request.args.get("expr", "1+1")
    try:
        result = evaluate_math(expr)
        return str(result)
    except Exception:
        return "Invalid expression", 400


@app.route("/read")
def read_file():
    filename = request.args.get("file", "README.md")
    safe_filename = secure_filename(filename)
    base_dir = os.path.abspath("files")
    target_path = os.path.abspath(os.path.join(base_dir, safe_filename))
    if not target_path.startswith(base_dir + os.sep) and target_path != base_dir:
        return "Access denied", 403
    if not os.path.isfile(target_path):
        return "File not found", 404
    with open(target_path, "r", encoding="utf-8") as f:
        return f.read()


@app.route("/load", methods=["POST"])
def load():
    obj = pickle.loads(request.get_data())
    return str(obj)


if __name__ == "__main__":
    init_db()
    app.run(host="127.0.0.1", port=5000, debug=False)
