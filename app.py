import os, re
from functools import wraps
from flask import Flask, request, redirect, session, Response, render_template_string, abort
from flask_sqlalchemy import SQLAlchemy
from markupsafe import escape
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY") or os.urandom(32).hex(),
    SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///mizan.db").replace("postgres://", "postgresql://", 1),
    SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")),
    MAX_CONTENT_LENGTH=1 << 20,
)
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(200), unique=True, nullable=False)
    pw = db.Column(db.String(300), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

with app.app_context():
    db.create_all()
    ae, ap = (os.environ.get("ADMIN_EMAIL") or "").strip().lower(), os.environ.get("ADMIN_PASSWORD") or ""
    if ae and ap and not User.query.filter_by(email=ae).first():
        db.session.add(User(email=ae, pw=generate_password_hash(ap), is_admin=True)); db.session.commit()

EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
def me():
    return db.session.get(User, session["uid"]) if "uid" in session else None
def need(admin=False):
    def deco(f):
        @wraps(f)
        def w(*a, **k):
            u = me()
            if not u: return redirect("/login")
            if admin and not u.is_admin: abort(403)
            return f(*a, **k)
        return w
    return deco

PAGE = """<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{{t}} — ميزان</title>
<link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;800&display=swap" rel="stylesheet">
<style>
:root{--bg:#f2f4f6;--card:#fff;--ink:#16202e;--mute:#5d6b7c;--line:#dde3ea;--acc:#0e6b5c;--bad:#b4472f}
@media(prefers-color-scheme:dark){:root{--bg:#0f1620;--card:#18222f;--ink:#e8edf3;--mute:#98a6b6;--line:#2a3646;--acc:#4fc3ab;--bad:#f08a6e}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:Tajawal,system-ui,sans-serif;line-height:1.7;display:grid;place-items:center;min-height:100vh;padding:16px}
.c{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:24px;width:100%;max-width:{{w}}}
h1{margin:0 0 4px;font-size:2rem}p{color:var(--mute);margin:0 0 16px}label{display:block;font-weight:500;margin:12px 0 4px}
input{font:inherit;width:100%;padding:10px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink)}
button{font:inherit;font-weight:500;width:100%;margin-top:16px;padding:11px;border:0;border-radius:8px;background:var(--acc);color:#fff;cursor:pointer}
.e{color:var(--bad);font-weight:500}.o{color:var(--acc);font-weight:500}a{color:var(--acc)}
table{width:100%;border-collapse:collapse}td,th{padding:8px;text-align:start;border-bottom:1px solid var(--line)}
td button{width:auto;margin:0;padding:4px 10px;background:var(--bad)}
</style></head><body><div class="c">{{body|safe}}</div></body></html>"""

def page(t, body, w="380px"):
    return render_template_string(PAGE, t=t, body=body, w=w)

def form(title, sub, action, btn, link, msg="", cls="e", extra=""):
    return page(title, f"""<h1>ميزان</h1><p>{sub}</p>{f'<p class="{cls}">{msg}</p>' if msg else ''}
<form method="post" action="{action}"><label for="email">البريد الإلكتروني</label>
<input id="email" name="email" type="email" required autocomplete="email">
<label for="password">كلمة المرور</label><input id="password" name="password" type="password" required minlength="8" autocomplete="{'new-password' if action=='/register' else 'current-password'}">
{extra}<button>{btn}</button></form><p style="margin-top:16px">{link}</p>""")

@app.route("/")
@need()
def home():
    u = me()
    bar = (f'<div style="display:flex;gap:12px;align-items:center;justify-content:space-between;padding:10px 16px;border-bottom:1px solid var(--line);background:var(--card);font-size:.9rem">'
           f'<span>{escape(u.email)}</span><span style="display:flex;gap:12px;align-items:center">'
           + ('<a href="/admin" style="color:var(--acc)">المستخدمون</a>' if u.is_admin else '')
           + '<form method="post" action="/logout" style="margin:0"><button style="font:inherit;cursor:pointer;border:1px solid var(--line);background:transparent;color:inherit;border-radius:6px;padding:4px 10px">خروج</button></form></span></div>')
    html = open(os.path.join(app.root_path, "static", "dashboard.html"), encoding="utf-8").read().replace("<main>", bar + "<main>", 1)
    return Response(html, mimetype="text/html", headers={"Cache-Control": "no-store"})

@app.route("/login", methods=["GET", "POST"])
def login():
    link = 'ليس لديك حساب؟ <a href="/register">أنشئ حسابًا</a>'
    if request.method == "POST":
        u = User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
        if u and check_password_hash(u.pw, request.form.get("password", "")):
            session.clear(); session["uid"] = u.id; return redirect("/")
        return form("دخول", "سجّل دخولك للمتابعة", "/login", "دخول", link, "البريد أو كلمة المرور غير صحيحة."), 401
    ok = "تم إنشاء الحساب. سجّل دخولك الآن." if request.args.get("ok") else ""
    return form("دخول", "سجّل دخولك للمتابعة", "/login", "دخول", link, ok, "o")

@app.route("/register", methods=["GET", "POST"])
def register():
    link = 'لديك حساب؟ <a href="/login">سجّل الدخول</a>'
    if request.method == "POST":
        e, p = request.form.get("email", "").strip().lower(), request.form.get("password", "")
        err = ("بريد إلكتروني غير صالح." if not EMAIL.match(e) or len(e) > 200 else
               "كلمة المرور يجب ألا تقل عن 8 أحرف." if len(p) < 8 else
               "هذا البريد مسجل مسبقًا." if User.query.filter_by(email=e).first() else "")
        if err: return form("حساب جديد", "أنشئ حسابًا جديدًا", "/register", "إنشاء الحساب", link, err), 400
        db.session.add(User(email=e, pw=generate_password_hash(p))); db.session.commit()
        return redirect("/login?ok=1")
    return form("حساب جديد", "أنشئ حسابًا جديدًا", "/register", "إنشاء الحساب", link)

@app.post("/logout")
def logout():
    session.clear(); return redirect("/login")

@app.route("/admin")
@need(admin=True)
def admin():
    rows = "".join(f'<tr><td>{escape(u.email)}</td><td>{"مدير" if u.is_admin else "مستخدم"}</td><td>'
                   + ("" if u.is_admin else f'<form method="post" action="/admin/delete/{u.id}"><button>حذف</button></form>') + "</td></tr>"
                   for u in User.query.order_by(User.id))
    return page("المستخدمون", f'<h1>المستخدمون</h1><p><a href="/">العودة للوحة</a></p><table><tr><th>البريد</th><th>الدور</th><th></th></tr>{rows}</table>', "640px")

@app.post("/admin/delete/<int:uid>")
@need(admin=True)
def delete(uid):
    u = db.session.get(User, uid)
    if u and not u.is_admin: db.session.delete(u); db.session.commit()
    return redirect("/admin")

@app.get("/health")
def health():
    return "ok"
