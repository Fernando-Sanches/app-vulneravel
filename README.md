# Projeto Site - Flask propositalmente vulneravel

> **AVISO:** esta aplicacao contem vulnerabilidades **intencionais** para testar
> ferramentas de analise de seguranca (SecureCoder). Nunca faca deploy em producao
> nem exponha na internet.

## Como rodar

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
mkdir -p files && echo "arquivo de teste" > files/README.md
python app.py
```

A app sobe em http://127.0.0.1:5000

## Vulnerabilidades incluidas

| Rota / local | Vulnerabilidade | CWE |
|---|---|---|
| `app.py` (topo) | Segredos fixos no codigo | CWE-798 |
| `init_db()` | Hash fraco MD5 sem salt | CWE-327 |
| `/user?name=` | SQL Injection | CWE-89 |
| `/hello?name=` | XSS / Template Injection | CWE-79 / CWE-1336 |
| `/ping?host=` | Command Injection | CWE-78 |
| `/calc?expr=` | Execucao de codigo via `eval` | CWE-95 |
| `/read?file=` | Path Traversal | CWE-22 |
| `/load` (POST) | Desserializacao insegura (`pickle`) | CWE-502 |
| `app.run(debug=True)` | Debug habilitado | CWE-489 |
| `requirements.txt` | Dependencias desatualizadas com CVEs | CWE-1104 |

## Enviar para o GitHub

```bash
git init
git add .
git commit -m "App Flask vulneravel para teste do SecureCoder"
git branch -M main
git remote add origin https://github.com/<seu-usuario>/<seu-repo>.git
git push -u origin main
```
