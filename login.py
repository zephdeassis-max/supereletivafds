import os
import random
import sqlite3
from functools import wraps

from flask import (Flask, flash, g, redirect, render_template_string,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "troque-esta-chave-em-producao")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
DATABASE = "users.db"

# ---------- Cargos e niveis de acesso ----------
ROLES = ["Funcionário", "Gerente", "Administrador"]       # nivel 1, 2, 3
LEVEL = {r: i for i, r in enumerate(ROLES, 1)}
JOBS = ["Repositor", "Caixa", "Açougueiro"]
CATALOG = ["Arroz 5kg", "Feijão 1kg", "Leite integral", "Café 500g", "Açúcar 1kg",
           "Óleo de soja", "Macarrão", "Carne bovina kg", "Frango kg",
           "Pão francês kg", "Refrigerante 2L", "Sabão em pó"]
SEED = [("Funcionário", "funcionario@tododia.com", "Func@1234", "Funcionário"),
        ("Gerente", "gerente@tododia.com", "Gerente@123", "Gerente"),
        ("Administrador", "admin@tododia.com", "Admin@1234", "Administrador")]
TABS = [("perfil", "Perfil", "bi-person-fill", 1),
        ("produtos", "Produtos", "bi-cash-coin", 1),
        ("equipe", "Equipe", "bi-people-fill", 2),
        ("painel", "Painel do site", "bi-bar-chart-line-fill", 3)]
TITLES = dict(perfil="Meu perfil", produtos="Produtos registrados",
              equipe="Equipe", painel="Painel de acesso")


def brl(v):
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ---------- Banco de dados ----------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db():
    with sqlite3.connect(DATABASE) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL)""")
        cols = [c[1] for c in db.execute("PRAGMA table_info(users)")]  # migra bancos antigos
        if "role" not in cols:
            db.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'Funcionário'")
        if "job" not in cols:
            db.execute("ALTER TABLE users ADD COLUMN job TEXT")
        for name, email, pw, role in SEED:
            if not db.execute("SELECT 1 FROM users WHERE email=?", (email,)).fetchone():
                db.execute("INSERT INTO users (name,email,password_hash,role,job) VALUES (?,?,?,?,?)",
                           (name, email, generate_password_hash(pw), role, random.choice(JOBS)))
        for (uid,) in db.execute("SELECT id FROM users WHERE job IS NULL").fetchall():
            db.execute("UPDATE users SET job=? WHERE id=?", (random.choice(JOBS), uid))


def login_required(view):
    @wraps(view)
    def wrapped(*a, **k):
        if "user_id" not in session or "role" not in session:
            return redirect(url_for("login"))
        return view(*a, **k)
    return wrapped


# ---------- CSS e JS compartilhados ----------
CSS = """
*{box-sizing:border-box}
:root{--o:#ff981b;--o2:#ff7a00;--d:#2b2118;--g:#8a8178}
body{margin:0;font-family:'Segoe UI',system-ui,sans-serif;color:var(--d)}
@keyframes up{from{opacity:0;transform:translateY(26px)}}
@keyframes fl{50%{transform:translate(34px,-26px) scale(1.07)}}
@keyframes grow{from{transform:scaleY(0)}}
@keyframes draw{from{stroke-dashoffset:600}}
@keyframes pop{from{opacity:0;transform:scale(.6) rotate(-120deg)}}
@keyframes wid{from{width:0}}
.up{animation:up .75s cubic-bezier(.2,.8,.2,1) backwards;animation-delay:calc(var(--i,0)*.08s)}
.page{transition:opacity .35s ease,transform .35s ease}
body.leave .page{opacity:0;transform:translateY(-18px) scale(.97)}
.auth{min-height:100vh;display:grid;place-items:center;position:relative;overflow:hidden;color:#fff;
 background:linear-gradient(135deg,#ffa23a,#ff7a00)}
.blob{position:absolute;background:rgba(255,255,255,.12);animation:fl 14s ease-in-out infinite}
.b1{width:640px;height:560px;top:-270px;left:-130px;border-radius:60% 40% 55% 45%}
.b2{width:540px;height:520px;right:-190px;bottom:-210px;border-radius:45% 55% 40% 60%;animation-delay:-5s}
.b3{width:380px;height:380px;left:-150px;bottom:-130px;border-radius:50%;animation-delay:-9s;box-shadow:0 0 0 50px rgba(255,255,255,.06),0 0 0 100px rgba(255,255,255,.04)}
.box{position:relative;width:min(320px,86vw);text-align:center;padding:30px 0}
.logo{font-size:66px;line-height:1}
.box h1{font-size:14px;letter-spacing:4px;text-transform:uppercase;font-weight:300;margin:8px 0 32px}
.f{position:relative;margin:14px 0}
.f i{position:absolute;left:13px;top:50%;transform:translateY(-50%);font-size:14px;opacity:.9;pointer-events:none}
.f input,.f select{width:100%;padding:12px 12px 12px 40px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.65);
 border-radius:3px;color:#fff;font-size:12px;letter-spacing:1px;outline:0;appearance:none;transition:.25s}
.f input::placeholder{color:rgba(255,255,255,.75);text-transform:uppercase;letter-spacing:1.5px}
.f input:focus,.f select:focus{background:rgba(255,255,255,.2);border-color:#fff;box-shadow:0 0 0 4px rgba(255,255,255,.15)}
.f select{text-transform:uppercase;letter-spacing:1.5px;cursor:pointer}
.f select option{color:#333;text-transform:none;letter-spacing:0}
.btn{width:100%;margin-top:26px;padding:13px;border:0;border-radius:3px;background:#fff;color:var(--o2);font-weight:700;
 letter-spacing:3px;font-size:12px;cursor:pointer;box-shadow:0 8px 20px #0003;transition:.25s}
.btn:hover{transform:translateY(-2px);box-shadow:0 12px 26px #0004}
.lk{display:block;text-align:right;margin-top:14px;color:#fff;font-size:12px;text-decoration:none;opacity:.9}
.lk:hover{text-decoration:underline}
.msg{background:rgba(255,255,255,.22);border-radius:4px;padding:10px;font-size:13px;margin-bottom:10px}
.dash{display:flex;min-height:100vh;background:#f7f5f2}
aside{width:250px;background:linear-gradient(180deg,#ffa23a,#ff7a00);color:#fff;padding:32px 20px;display:flex;flex-direction:column;position:sticky;top:0;height:100vh}
.av{width:84px;height:84px;margin:0 auto 12px;border-radius:50%;background:#fff;color:var(--o2);display:grid;place-items:center;font-size:50px;box-shadow:0 8px 24px #0003;animation:pop .9s ease backwards}
aside h3{margin:0;text-align:center}
aside small{display:block;text-align:center;opacity:.85;font-size:12px;margin-top:4px;word-break:break-all}
.role{align-self:center;margin:12px 0 28px;background:rgba(255,255,255,.22);padding:4px 14px;border-radius:99px;font-size:12px}
nav a{display:flex;gap:12px;align-items:center;padding:12px 14px;border-radius:10px;color:#fff;text-decoration:none;margin-bottom:6px;transition:.25s}
nav a:hover{background:rgba(255,255,255,.18);transform:translateX(4px)}
nav a.on{background:#fff;color:var(--o2);font-weight:600}
aside form{margin-top:auto}
.out{width:100%;padding:11px;border:1px solid rgba(255,255,255,.7);background:transparent;color:#fff;border-radius:10px;cursor:pointer;transition:.25s}
.out:hover{background:#fff;color:var(--o2)}
main{flex:1;padding:36px 40px;min-width:0}
.top{display:flex;justify-content:space-between;align-items:center;margin-bottom:26px}
.top h1{margin:0;font-size:26px}
.pill{background:#e8f8ee;color:#1a9a4c;padding:6px 14px;border-radius:99px;font-size:13px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:20px;margin-bottom:20px}
.ch{display:grid;grid-template-columns:2fr 1fr;gap:20px;margin-bottom:20px}
.c{background:#fff;border-radius:16px;padding:22px;box-shadow:0 4px 18px #2b211810;transition:transform .3s,box-shadow .3s}
.c:hover{transform:translateY(-4px);box-shadow:0 10px 28px #2b211822}
.c small{color:var(--g);font-size:13px}
.c .n{display:block;font-size:28px;font-weight:700;margin-top:6px}
.c .ic{float:right;font-size:22px;color:var(--o)}
.dk{background:var(--d);color:#fff}.dk small{color:#cdbfae}
.st{height:6px;background:#f0ebe5;border-radius:9px;margin-top:10px;overflow:hidden}
.st i{display:block;height:100%;background:var(--o);border-radius:9px;animation:wid 1.2s ease backwards}
table{width:100%;border-collapse:collapse;margin-top:8px}
th,td{text-align:left;padding:11px 8px;border-bottom:1px solid #f0ebe5;font-size:14px}
th{color:var(--g);font-weight:500}
.bars{display:flex;align-items:flex-end;gap:12px;height:180px;border-bottom:1px solid #eee;margin-top:14px}
.bg{flex:1;display:flex;align-items:flex-end;gap:3px;height:100%}
.bg i{flex:1;border-radius:5px 5px 0 0;transform-origin:bottom;animation:grow 1s cubic-bezier(.2,.8,.2,1) backwards;animation-delay:calc(var(--i)*.1s)}
.lab{display:flex;gap:12px;font-size:12px;color:var(--g);margin-top:6px}.lab span{flex:1;text-align:center}
.lg{float:right;font-size:12px;color:var(--g)}.lg b{display:inline-block;width:9px;height:9px;border-radius:3px;margin:0 4px 0 10px}
.don{width:150px;height:150px;border-radius:50%;margin:24px auto 8px;display:grid;place-items:center;animation:pop 1.2s ease backwards}
.don::before{content:attr(data-p);width:106px;height:106px;border-radius:50%;background:#fff;display:grid;place-items:center;font-size:26px;font-weight:700}
.ln{stroke-dasharray:600;animation:draw 2s ease backwards}
@media(max-width:820px){.dash{flex-direction:column}aside{width:auto;height:auto;position:static}.ch{grid-template-columns:1fr!important}main{padding:24px 18px}}
"""

JS = """
function go(fn){document.body.classList.add('leave');setTimeout(fn,350)}
document.addEventListener('click',function(e){var a=e.target.closest('a.t');
 if(!a||e.ctrlKey||e.metaKey)return;e.preventDefault();go(function(){location.href=a.href})});
document.addEventListener('submit',function(e){var f=e.target;e.preventDefault();go(function(){f.submit()})});
window.addEventListener('pageshow',function(e){if(e.persisted)document.body.classList.remove('leave')});
document.querySelectorAll('[data-n]').forEach(function(el){var t=+el.dataset.n,p=el.dataset.p||'',s=performance.now();
 (function f(n){var k=Math.min((n-s)/1200,1);el.textContent=p+Math.round(t*(1-Math.pow(1-k,3))).toLocaleString('pt-BR');
 if(k<1)requestAnimationFrame(f)})(s)});
"""

HEAD = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Mercado Todo Dia - {{ title }}</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.1/font/bootstrap-icons.css">
<style>{{ css|safe }}</style></head>"""

# ---------- Login e Cadastro ----------
PAGE = HEAD + """
<body class="auth">
<span class="blob b1"></span><span class="blob b2"></span><span class="blob b3"></span>
<div class="box page">
  <div class="logo up"><i class="bi bi-cart4"></i></div>
  <h1 class="up" style="--i:1">Mercado Todo Dia</h1>
  {% for m in get_flashed_messages() %}<div class="msg up">{{ m }}</div>{% endfor %}
  <form method="post">
    {% if page == "register" %}
    <div class="f up" style="--i:2"><i class="bi bi-person"></i><input name="name" placeholder="Nome" maxlength="50" required></div>
    {% endif %}
    <div class="f up" style="--i:3"><i class="bi bi-envelope"></i><input type="email" name="email" placeholder="E-mail" required></div>
    <div class="f up" style="--i:4"><i class="bi bi-lock"></i><input type="password" name="password" placeholder="Senha" minlength="8" required></div>
    <div class="f up" style="--i:5"><i class="bi bi-briefcase"></i>
      <select name="role" required>
        <option value="" disabled selected>{{ "Cargo que você vai exercer" if page == "register" else "Seu cargo no site" }}</option>
        {% for r in roles %}<option>{{ r }}</option>{% endfor %}
      </select></div>
    <button class="btn up" style="--i:6">{{ title }}</button>
  </form>
  {% if page == "login" %}<a class="lk t up" style="--i:7" href="{{ url_for('register') }}">Criar conta</a>
  {% else %}<a class="lk t up" style="--i:7" href="{{ url_for('login') }}">Já tenho conta</a>{% endif %}
</div>
<script>{{ js|safe }}</script></body></html>
"""

# ---------- Dashboard ----------
HOME = HEAD + """
<body class="dash">
<aside>
  <div class="av"><i class="bi bi-person-fill"></i></div>
  <h3>{{ name }}</h3><small>{{ email }}</small><span class="role">{{ role }}</span>
  <nav>{% for k, l, ic, lv in tabs %}
    <a class="t {{ 'on' if k == tab }}" href="{{ url_for('dashboard', tab=k) }}"><i class="bi {{ ic }}"></i>{{ l }}</a>
  {% endfor %}</nav>
  <form method="post" action="{{ url_for('logout') }}"><button class="out"><i class="bi bi-box-arrow-right"></i> Sair</button></form>
</aside>
<main class="page">
  <div class="top up"><h1>{{ title }}</h1><span class="pill"><i class="bi bi-info-circle"></i> Sistema ativo</span></div>

{% if tab == 'perfil' %}
  <div class="grid">
    <div class="c up" style="--i:1"><i class="bi bi-person-badge ic"></i><small>Nome</small><span class="n" style="font-size:22px">{{ name }}</span></div>
    {% if role == 'Funcionário' %}
    <div class="c up" style="--i:2"><i class="bi bi-briefcase ic"></i><small>Cargo</small><span class="n" style="font-size:22px">{{ job }}</span></div>
    {% endif %}
    <div class="c up" style="--i:3"><i class="bi bi-shield-check ic"></i><small>Nível de acesso</small><span class="n" style="font-size:22px">{{ role }}</span></div>
    <div class="c up" style="--i:4"><i class="bi bi-envelope ic"></i><small>E-mail</small><span class="n" style="font-size:16px;word-break:break-all">{{ email }}</span></div>
  </div>
  <div class="c dk up" style="--i:5"><h3 style="margin:0 0 6px">Seu painel de trabalho</h3>
    <small>Aqui você encontra as ferramentas disponíveis para sua função.</small></div>

{% elif tab == 'produtos' %}
  <div class="grid">{% for p in products %}
    <div class="c up" style="--i:{{ loop.index }}"><i class="bi bi-box-seam ic"></i><small>{{ p.n }}</small>
      <span class="n">{{ p.p }}</span><small>Estoque: {{ p.s }} un.</small><div class="st"><i style="width:{{ p.pc }}%"></i></div></div>
  {% endfor %}</div>

{% elif tab == 'equipe' %}
  <div class="c up"><small>Funcionários registrados e seus cargos</small>
    <table><tr><th>Nome</th><th>E-mail</th><th>Cargo</th><th>Acesso</th></tr>
    {% for u in users %}<tr><td>{{ u.name }}</td><td>{{ u.email }}</td><td>{{ u.job if u.role == 'Funcionário' else '-' }}</td><td>{{ u.role }}</td></tr>{% endfor %}
    </table></div>

{% elif tab == 'painel' %}
  <div class="grid">
    <div class="c dk up" style="--i:1"><i class="bi bi-currency-dollar ic"></i><small>Faturamento</small><span class="n" data-n="{{ s.fat }}" data-p="R$ ">0</span></div>
    <div class="c up" style="--i:2"><i class="bi bi-share ic"></i><small>Acessos ao site</small><span class="n" data-n="{{ s.acc }}">0</span></div>
    <div class="c up" style="--i:3"><i class="bi bi-bag-check ic"></i><small>Pedidos</small><span class="n" data-n="{{ s.ped }}">0</span></div>
    <div class="c up" style="--i:4"><i class="bi bi-star-fill ic"></i><small>Avaliação</small><span class="n">{{ s.rate }}</span></div>
  </div>
  <div class="ch">
    <div class="c up" style="--i:5"><small>Acessos por mês</small>
      <span class="lg"><b style="background:var(--o)"></b>2025<b style="background:var(--d)"></b>2026</span>
      <div class="bars">{% for m, a, b in bars %}<div class="bg">
        <i style="height:{{ a }}%;background:var(--o);--i:{{ loop.index }}"></i><i style="height:{{ b }}%;background:var(--d);--i:{{ loop.index }}"></i></div>{% endfor %}</div>
      <div class="lab">{% for m, a, b in bars %}<span>{{ m }}</span>{% endfor %}</div></div>
    <div class="c up" style="--i:6"><small>Meta do mês</small>
      <div class="don" data-p="{{ pct }}%" style="background:conic-gradient(var(--o) 0 {{ pct }}%,var(--d) {{ pct }}% 100%)"></div></div>
  </div>
  <div class="ch" style="grid-template-columns:1fr 1fr">
    <div class="c up" style="--i:7"><small>Tendência de acessos</small>
      <svg viewBox="0 0 300 100" preserveAspectRatio="none" width="100%" height="190" style="margin-top:12px">
        <path d="{{ area }}" fill="rgba(255,152,27,.22)"/>
        <path class="ln" d="{{ line }}" pathLength="600" fill="none" stroke="#ff981b" stroke-width="2.5" vector-effect="non-scaling-stroke"/></svg></div>
    <div class="c up" style="--i:8"><small>Desempenho por funcionário (valores fictícios)</small>
      <table><tr><th>Nome</th><th>Acessos</th><th>Vendas</th><th>Nota</th></tr>
      {% for r in rows %}<tr><td>{{ r.name }}</td><td>{{ r.acc }}</td><td>{{ r.sales }}</td><td>{{ r.rate }}</td></tr>{% endfor %}
      </table></div>
  </div>
{% endif %}
</main>
<script>{{ js|safe }}</script></body></html>
"""


@app.context_processor
def inject():
    return dict(css=CSS, js=JS, roles=ROLES)


# ---------- Rotas ----------
@app.route("/")
def index():
    return redirect(url_for("dashboard"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        role = request.form.get("role", "")

        if not name:
            flash("Informe seu nome.")
        elif len(name) > 50:
            flash("O nome deve ter no máximo 50 caracteres.")
        elif len(password) < 8:
            flash("A senha deve ter pelo menos 8 caracteres.")
        elif role not in ROLES:
            flash("Selecione um cargo.")
        else:
            try:
                db = get_db()
                db.execute(
                    "INSERT INTO users (name, email, password_hash, role, job) VALUES (?, ?, ?, ?, ?)",
                    (name, email, generate_password_hash(password), role, random.choice(JOBS)),
                )
                db.commit()
                flash("Conta criada! Faça login.")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("Este e-mail já está cadastrado.")
    return render_template_string(PAGE, page="register", title="Cadastro")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]
        role = request.form.get("role", "")

        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password) and user["role"] == role:
            session.clear()
            session.update(user_id=user["id"], name=user["name"], email=user["email"],
                           role=user["role"], job=user["job"])
            return redirect(url_for("dashboard"))
        flash("E-mail, senha ou cargo inválidos.")
    return render_template_string(PAGE, page="login", title="Login")


@app.route("/dashboard")
@login_required
def dashboard():
    tabs = [t for t in TABS if t[3] <= LEVEL[session["role"]]]
    tab = request.args.get("tab", "perfil")
    if tab not in [t[0] for t in tabs]:          # sem permissao -> volta ao perfil
        return redirect(url_for("dashboard"))
    ctx = dict(tabs=tabs, tab=tab, title=TITLES[tab], name=session["name"],
               email=session["email"], role=session["role"], job=session["job"])

    if tab == "produtos":
        prods = []
        for n in random.sample(CATALOG, 8):       # produtos aleatorios
            s = random.randint(5, 200)
            prods.append(dict(n=n, p=brl(random.uniform(3, 60)), s=s, pc=s * 100 // 200))
        ctx["products"] = prods

    if tab in ("equipe", "painel"):
        users = get_db().execute("SELECT name, email, role, job FROM users ORDER BY id").fetchall()
        ctx["users"] = users

    if tab == "painel":                            # valores ficticios
        pts = [f"{i * 300 / 11:.1f},{100 - random.randint(20, 90)}" for i in range(12)]
        line = "M" + " L".join(pts)
        ctx.update(
            s=dict(fat=random.randint(40000, 90000), acc=random.randint(3000, 9000),
                   ped=random.randint(300, 1200), rate=f"{random.uniform(4, 5):.1f}".replace(".", ",")),
            bars=[(m, random.randint(25, 95), random.randint(25, 95))
                  for m in ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun"]],
            pct=random.randint(30, 80), line=line, area=line + " L300,100 L0,100 Z",
            rows=[dict(name=u["name"], acc=random.randint(20, 400),
                       sales=brl(random.uniform(2000, 25000)),
                       rate=f"{random.uniform(3.5, 5):.1f}".replace(".", ","))
                  for u in ctx["users"]],
        )
    return render_template_string(HOME, **ctx)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


init_db()

if __name__ == "__main__":
    app.run(debug=True)
