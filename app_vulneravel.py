"""
APLICACAO PROPOSITALMENTE VULNERAVEL - USO EXCLUSIVO PARA TESTAR FERRAMENTAS
DE ANALISE DE SEGURANCA (SecureCoder). NAO FACA DEPLOY EM PRODUCAO.
"""
import hashlib
import os
import pickle
import sqlite3
import subprocess

from flask import Flask, request, render_template, render_template_string

app = Flask(__name__)

# VULN: segredos fixos no codigo (CWE-798)
SECRET_KEY = "super-secret-key-123"
ADMIN_PASSWORD = "admin123"
AWS_ACCESS_KEY_ID = "AKIAIOSFODNN7EXAMPLE"
app.config["SECRET_KEY"] = SECRET_KEY

DB_PATH = "users.db"


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, name TEXT, password TEXT)"
    )
    conn.execute("DELETE FROM users")
    # VULN: senha armazenada com hash fraco (MD5) e sem salt (CWE-327)
    conn.execute(
        "INSERT INTO users (name, password) VALUES (?, ?)",
        ("admin", hashlib.md5(ADMIN_PASSWORD.encode()).hexdigest()),
    )
    for extra in ("maria", "joao"):
        conn.execute(
            "INSERT INTO users (name, password) VALUES (?, ?)",
            (extra, hashlib.md5(b"123456").hexdigest()),
        )
    conn.commit()
    conn.close()


@app.route("/")
def index():
    return render_template("index.html")


# VULN: excecao nao tratada com debug=True exibe o console Werkzeug (CWE-489)
@app.route("/erro")
def erro():
    return 1 / 0


# VULN: SQL Injection (CWE-89) - ex: /user?name=' OR '1'='1
@app.route("/user")
def get_user():
    name = request.args.get("name", "")
    conn = sqlite3.connect(DB_PATH)
    query = "SELECT id, name FROM users WHERE name = '" + name + "'"
    rows = conn.execute(query).fetchall()
    conn.close()
    return {"users": rows}


# VULN: XSS refletido / SSTI (CWE-79 / CWE-1336) - ex: /hello?name=<script>alert(1)</script>
@app.route("/hello")
def hello():
    name = request.args.get("name", "mundo")
    return render_template_string("<h1>Ola, " + name + "!</h1>")


# VULN: Command Injection (CWE-78) - ex: /ping?host=127.0.0.1;ls
@app.route("/ping")
def ping():
    host = request.args.get("host", "127.0.0.1")
    output = subprocess.check_output("ping -c 1 " + host, shell=True)
    return output


# VULN: Execucao de codigo via eval (CWE-95) - ex: /calc?expr=__import__('os').getcwd()
@app.route("/calc")
def calc():
    expr = request.args.get("expr", "1+1")
    return str(eval(expr))


# VULN: Path Traversal (CWE-22) - ex: /read?file=../../etc/passwd
@app.route("/read")
def read_file():
    filename = request.args.get("file", "README.md")
    with open(os.path.join("files", filename)) as f:
        return f.read()


# VULN: Desserializacao insegura (CWE-502)
@app.route("/load", methods=["POST"])
def load():
    obj = pickle.loads(request.get_data())
    return str(obj)


if __name__ == "__main__":
    init_db()
    # VULN: debug=True expoe o console Werkzeug (CWE-489)
    # Bind em 127.0.0.1 de proposito, para nao expor a app na rede local.
    app.run(host="127.0.0.1", port=5000, debug=True)
