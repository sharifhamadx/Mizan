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

# لوحة التحليل مدمجة داخل هذا الملف، فلا حاجة لمجلد static
DASHBOARD = '<!DOCTYPE html>\n<html lang="ar" dir="rtl">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n<title>ميزان — لوحة التحليل المالي</title>\n<meta name="claude:search" content="ميزان لوحة تحليل مالي بالعربية. ترفع كشف حساب بصيغة Excel أو CSV فتصنف المصروفات تلقائيًا وتعرض الإيرادات والمصروفات حسب البند والشهر وتنبه إلى التكرار والمبالغ الغريبة. تعمل داخل المتصفح بواجهة هادئة تشبه دفتر الحسابات. تشبه أدوات المحاسبة الخفيفة ولوحات المصروفات.">\n<link href="https://fonts.googleapis.com/css2?family=Tajawal:wght@400;500;800&display=swap" rel="stylesheet">\n<script src="https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js"></script>\n<style>\n:root{--bg:#f2f4f6;--card:#fff;--ink:#16202e;--mute:#5d6b7c;--line:#dde3ea;--acc:#0e6b5c;--acc2:#e3f1ee;--out:#b4472f;--warn:#fdf0d8;--warnt:#7a4a05;box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}\n@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0f1620;--card:#18222f;--ink:#e8edf3;--mute:#98a6b6;--line:#2a3646;--acc:#4fc3ab;--acc2:#16322e;--out:#f08a6e;--warn:#3a2c0e;--warnt:#f2c879}}\n:root[data-theme="dark"]{--bg:#0f1620;--card:#18222f;--ink:#e8edf3;--mute:#98a6b6;--line:#2a3646;--acc:#4fc3ab;--acc2:#16322e;--out:#f08a6e;--warn:#3a2c0e;--warnt:#f2c879}\nhtml{scroll-padding-top:env(safe-area-inset-top,0px)}\n*{box-sizing:border-box}\nbody{margin:0;background:var(--bg);color:var(--ink);font-family:\'Tajawal\',system-ui,\'Segoe UI\',Tahoma,sans-serif;line-height:1.7}\nmain{max-width:860px;margin:0 auto;padding:20px 16px 48px}\nh1{font-size:2.4rem;font-weight:800;margin:8px 0 0;letter-spacing:-.5px}\nh2{font-size:1.1rem;font-weight:800;margin:0 0 12px}\n.sub{color:var(--mute);margin:0 0 20px;max-width:46ch}\n.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin-bottom:14px}\nbutton,.btn{font:inherit;font-weight:500;border:1px solid var(--acc);background:var(--acc);color:#fff;padding:10px 16px;border-radius:8px;cursor:pointer;display:inline-block}\nbutton.ghost,.btn.ghost{background:transparent;color:var(--acc)}\nbutton:focus-visible,select:focus-visible,input:focus-visible+.btn{outline:3px solid var(--acc);outline-offset:2px}\ninput[type=file]{position:absolute;opacity:0;width:1px;height:1px}\n.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}\n.hint{color:var(--mute);font-size:.9rem;margin:10px 0 0}\n#msg{color:var(--out);margin:10px 0 0;font-weight:500}\n#res{display:none}\n.hero{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}\n.k{border-inline-start:4px solid var(--line);padding:4px 12px}\n.k b{display:block;font-size:1.6rem;font-weight:800}\n.k span{color:var(--mute);font-size:.9rem}\n.k.net{border-color:var(--acc)}.k.net b{color:var(--acc)}.k.o{border-color:var(--out)}.k.o b{color:var(--out)}\n.bar{display:grid;grid-template-columns:120px 1fr 90px;gap:10px;align-items:center;margin:8px 0;font-size:.95rem}\n.tr{background:var(--acc2);border-radius:6px;height:14px;overflow:hidden}\n.tr i{display:block;height:100%;background:var(--acc);border-radius:6px}\n.tr i.o{background:var(--out)}\n.bar em{font-style:normal;text-align:start;font-weight:500}\n.mrow{margin:12px 0}.mrow>div:first-child{font-weight:500;margin-bottom:4px}\n.mrow .bar{grid-template-columns:50px 1fr 90px;margin:3px 0;font-size:.85rem;color:var(--mute)}\n.al{background:var(--warn);color:var(--warnt);border-radius:8px;padding:10px 12px;margin:8px 0}\n.ok{color:var(--acc);font-weight:500}\n.sc{overflow-x:auto;max-height:420px;overflow-y:auto}\ntable{border-collapse:collapse;width:100%;font-size:.92rem;min-width:520px}\nth,td{padding:8px 10px;text-align:start;border-bottom:1px solid var(--line)}\nth{position:sticky;top:0;background:var(--card);font-weight:800}\ntd.n{font-variant-numeric:tabular-nums;font-weight:500;white-space:nowrap}\ntd.n.out{color:var(--out)}td.n.in{color:var(--acc)}\nselect{font:inherit;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:4px}\nlabel.ck{display:flex;gap:8px;align-items:center;color:var(--mute);font-size:.95rem}\n@media (max-width:520px){.bar{grid-template-columns:90px 1fr 70px;font-size:.85rem}h1{font-size:2rem}}\n@media print{body{background:#fff;color:#000}.np{display:none!important}.sc{max-height:none;overflow:visible}.card{break-inside:avoid;border-color:#bbb}}\n</style>\n</head>\n<body>\n<main>\n<h1>ميزان</h1>\n<p class="sub">ارفع كشف حساب منظمتك أو مبادرتك، وشاهد أين ذهبت الأموال وما الذي يستحق المراجعة.</p>\n\n<section class="card np">\n<div class="row">\n<label style="position:relative"><input type="file" id="f" accept=".xlsx,.xls,.csv"><span class="btn">اختر ملف Excel أو CSV</span></label>\n<button class="ghost" id="demo">جرّب بيانات تجريبية</button>\n</div>\n<p class="hint">الأعمدة المطلوبة: التاريخ، البيان، والمبلغ (أو مدين ودائن). تُعالج الملفات داخل متصفحك فقط ولا تُرسل إلى أي خادم.</p>\n<label class="ck" style="margin-top:10px"><input type="checkbox" id="pos"> المبالغ الموجبة في ملفي تعني مصروفات</label>\n<div id="msg" role="alert"></div>\n</section>\n\n<div id="res">\n<section class="card"><div class="hero" id="hero"></div></section>\n<section class="card"><h2>أين ذهبت المصروفات</h2><div id="cats"></div></section>\n<section class="card"><h2>الإيرادات والمصروفات شهريًا</h2><div id="mon"></div></section>\n<section class="card"><h2>تنبيهات للمراجعة</h2><div id="al"></div></section>\n<section class="card"><h2>كل الحركات</h2><p class="hint np" style="margin:0 0 8px">يمكنك تغيير تصنيف أي حركة، وستتحدث اللوحة فورًا. لحفظ التقرير بصيغة PDF استخدم تصدير ← PDF من أعلى الصفحة.</p><div class="sc"><table><thead><tr><th>التاريخ</th><th>البيان</th><th>المبلغ</th><th>التصنيف</th></tr></thead><tbody id="tb"></tbody></table></div></section>\n</div>\n</main>\n<script>\nconst CATS={\'رواتب وأجور\':/راتب|رواتب|أجر|اجور|أجور|salary|payroll|wage/i,\'إيجار\':/ايجار|إيجار|rent/i,\'مواصلات ووقود\':/مواصلات|وقود|بنزين|تاكسي|نقل|fuel|transport|uber/i,\'اتصالات وإنترنت\':/اتصال|انترنت|إنترنت|رصيد|internet|phone|mtn|zain/i,\'كهرباء ومياه\':/كهرباء|مياه|electric|water/i,\'طعام وضيافة\':/طعام|وجبة|وجبات|اكل|أكل|ضيافة|food|catering|lunch/i,\'صحة وأدوية\':/دواء|ادوية|أدوية|علاج|مستشفى|عيادة|medic|pharm|clinic/i,\'مستلزمات ومطبوعات\':/قرطاسية|طباعة|مطبوعات|ورق|مستلزمات|print|office|supplies/i,\'تسويق وإعلان\':/اعلان|إعلان|تسويق|ads|marketing|promo/i};\nconst INC=\'إيرادات وتبرعات\',ALL=[INC,...Object.keys(CATS),\'أخرى\'];\nconst H={d:/تاريخ|date/i,s:/بيان|وصف|تفاصيل|description|desc|details|memo|narration/i,a:/مبلغ|قيمة|amount|value/i,db:/مدين|مصروف|debit|expense|withdraw/i,cr:/دائن|إيراد|ايراد|credit|income|deposit/i};\nlet raw=[],ov={};\nconst $=id=>document.getElementById(id);\nconst esc=s=>String(s).replace(/[&<>"]/g,c=>({\'&\':\'&amp;\',\'<\':\'&lt;\',\'>\':\'&gt;\',\'"\':\'&quot;\'}[c]));\nconst fmt=n=>Math.round(n).toLocaleString(\'en-US\');\nconst dig=s=>String(s).replace(/[٠-٩]/g,d=>\'٠١٢٣٤٥٦٧٨٩\'.indexOf(d)).replace(/[۰-۹]/g,d=>\'۰۱۲۳۴۵۶۷۸۹\'.indexOf(d)).replace(/٬/g,\',\').replace(/٫/g,\'.\');\nconst num=v=>{if(typeof v===\'number\')return v;if(v==null||v===\'\')return 0;let s=dig(v).replace(/[^0-9.\\-()]/g,\'\');const g=/^\\(.*\\)$/.test(s);s=s.replace(/[()]/g,\'\');const n=parseFloat(s);return isNaN(n)?0:(g?-n:n)};\nconst pd=v=>{if(v instanceof Date)return isNaN(v)?null:v;if(typeof v===\'number\'&&v>20000&&v<80000)return new Date(Math.round((v-25569)*864e5));if(!v)return null;const s=dig(v).trim();const m=s.match(/^(\\d{1,2})[\\/\\-.](\\d{1,2})[\\/\\-.](\\d{4})$/);if(m)return new Date(+m[3],+m[2]-1,+m[1]);const d=new Date(s);return isNaN(d)?null:d};\nconst p2=n=>String(n).padStart(2,\'0\');\nconst ymd=d=>d.getFullYear()+\'-\'+p2(d.getMonth()+1)+\'-\'+p2(d.getDate());\nconst catOf=s=>{for(const k in CATS)if(CATS[k].test(s))return k;return\'أخرى\'};\nconst msg=t=>{$(\'msg\').textContent=t};\n\nfunction load(aoa){\n  aoa=aoa.filter(r=>r&&r.some(c=>c!==\'\'&&c!=null));\n  if(aoa.length<2){msg(\'الملف فارغ أو لا يحتوي على حركات.\');return}\n  const h=aoa[0].map(x=>String(x==null?\'\':x)),f=re=>h.findIndex(x=>re.test(x));\n  let c={d:f(H.d),s:f(H.s),a:f(H.a),db:f(H.db),cr:f(H.cr)};\n  if(c.d<0&&c.s<0&&c.a<0&&c.db<0)c={d:0,s:1,a:2,db:-1,cr:-1};\n  raw=aoa.slice(1).map(r=>({d:c.d>=0?pd(r[c.d]):null,s:c.s>=0&&r[c.s]!=null?String(r[c.s]).trim():\'\',a:c.a>=0?num(r[c.a]):0,db:c.db>=0?num(r[c.db]):0,cr:c.cr>=0?num(r[c.cr]):0,dc:c.db>=0||c.cr>=0})).filter(x=>x.a||x.db||x.cr);\n  if(!raw.length){msg(\'لم أجد عمود مبلغ. تأكد أن الصف الأول يحتوي على عناوين مثل: التاريخ، البيان، المبلغ.\');return}\n  ov={};msg(\'\');render();$(\'res\').style.display=\'block\';$(\'hero\').scrollIntoView({behavior:\'smooth\'});\n}\nfunction build(){const po=$(\'pos\').checked;return raw.map((r,i)=>{let amt,type;\n  if(r.dc&&!r.a){if(r.db){amt=Math.abs(r.db);type=\'out\'}else{amt=Math.abs(r.cr);type=\'in\'}}\n  else{amt=Math.abs(r.a);type=(po?r.a>0:r.a<0)?\'out\':\'in\'}\n  return{i,d:r.d,s:r.s,amt,type,cat:ov[i]||(type===\'in\'?INC:catOf(r.s))}})}\n\nfunction render(){\n  const t=build(),out=t.filter(x=>x.type===\'out\'),inc=t.filter(x=>x.type===\'in\');\n  const sum=a=>a.reduce((s,x)=>s+x.amt,0),O=sum(out),I=sum(inc),N=I-O;\n  $(\'hero\').innerHTML=`<div class="k net"><b>${N<0?\'−\':\'\'}${fmt(Math.abs(N))}</b><span>الرصيد الصافي</span></div><div class="k"><b>${fmt(I)}</b><span>إجمالي الإيرادات</span></div><div class="k o"><b>${fmt(O)}</b><span>إجمالي المصروفات</span></div><div class="k"><b>${t.length}</b><span>عدد الحركات</span></div>`;\n  const bc={};out.forEach(x=>bc[x.cat]=(bc[x.cat]||0)+x.amt);\n  const cs=Object.entries(bc).sort((a,b)=>b[1]-a[1]),cm=cs.length?cs[0][1]:1;\n  $(\'cats\').innerHTML=cs.length?cs.map(([k,v])=>`<div class="bar"><span>${esc(k)}</span><div class="tr"><i class="o" style="width:${v/cm*100}%"></i></div><em>${fmt(v)} <small>(${Math.round(v/O*100)}%)</small></em></div>`).join(\'\'):\'<p class="hint">لا توجد مصروفات.</p>\';\n  const bm={};t.forEach(x=>{const k=x.d?x.d.getFullYear()+\'-\'+p2(x.d.getMonth()+1):\'غير محدد\';bm[k]=bm[k]||{i:0,o:0};bm[k][x.type===\'in\'?\'i\':\'o\']+=x.amt});\n  const ms=Object.entries(bm).sort(),mx=Math.max(1,...ms.flatMap(([,v])=>[v.i,v.o]));\n  $(\'mon\').innerHTML=ms.map(([k,v])=>`<div class="mrow"><div>${k}</div><div class="bar"><span>إيراد</span><div class="tr"><i style="width:${v.i/mx*100}%"></i></div><em>${fmt(v.i)}</em></div><div class="bar"><span>مصروف</span><div class="tr"><i class="o" style="width:${v.o/mx*100}%"></i></div><em>${fmt(v.o)}</em></div></div>`).join(\'\');\n  const al=[],seen={};\n  t.forEach(x=>{const k=[x.d&&x.d.toDateString(),x.s.toLowerCase(),x.amt,x.type].join(\'|\');(seen[k]=seen[k]||[]).push(x)});\n  Object.values(seen).filter(g=>g.length>1).forEach(g=>al.push(`تكرار محتمل: ${g[0].s||\'بدون بيان\'} بمبلغ ${fmt(g[0].amt)} ظهر ${g.length} مرات.`));\n  if(out.length>=8){const m=O/out.length,sd=Math.sqrt(out.reduce((s,x)=>s+(x.amt-m)**2,0)/out.length);out.filter(x=>x.amt>m+2.5*sd).forEach(x=>al.push(`مبلغ كبير بشكل غير معتاد: ${x.s||\'بدون بيان\'} بقيمة ${fmt(x.amt)} (متوسط المصروف ${fmt(m)}).`))}\n  const nd=t.filter(x=>!x.s).length;if(nd)al.push(`${nd} حركة بدون بيان. أضف وصفًا ليفهمها المانح والمراجع.`);\n  if(N<0)al.push(`المصروفات أكبر من الإيرادات بمقدار ${fmt(-N)}.`);\n  const oth=bc[\'أخرى\']||0;if(O&&oth/O>.25)al.push(`بند «أخرى» يمثل ${Math.round(oth/O*100)}% من المصروفات. صنّف حركاته من الجدول لتحصل على صورة أوضح.`);\n  $(\'al\').innerHTML=al.length?al.map(a=>`<div class="al">${esc(a)}</div>`).join(\'\'):\'<p class="ok">لم أجد ما يستدعي التنبيه.</p>\';\n  const opts=c=>ALL.map(k=>`<option${k===c?\' selected\':\'\'}>${k}</option>`).join(\'\');\n  $(\'tb\').innerHTML=t.map(x=>`<tr><td>${x.d?ymd(x.d):\'—\'}</td><td>${esc(x.s)||\'—\'}</td><td class="n ${x.type}">${x.type===\'out\'?\'−\':\'+\'}${fmt(x.amt)}</td><td><select data-i="${x.i}" aria-label="التصنيف">${opts(x.cat)}</select></td></tr>`).join(\'\');\n}\n$(\'tb\').addEventListener(\'change\',e=>{const i=e.target.dataset.i;if(i!=null){ov[i]=e.target.value;render()}});\n$(\'pos\').addEventListener(\'change\',()=>{if(raw.length)render()});\n$(\'f\').addEventListener(\'change\',e=>{\n  const fl=e.target.files[0];if(!fl)return;\n  if(typeof XLSX===\'undefined\'){msg(\'تعذّر تحميل مكتبة قراءة الملفات. تحقق من الاتصال وأعد المحاولة.\');return}\n  const r=new FileReader();\n  r.onload=()=>{try{const wb=XLSX.read(r.result,{type:\'array\',codepage:65001,cellDates:true});load(XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]],{header:1,raw:true,defval:\'\'}))}catch(x){msg(\'تعذّرت قراءة الملف. استخدم ملف Excel أو CSV صالحًا.\')}};\n  r.readAsArrayBuffer(fl);\n});\n$(\'demo\').addEventListener(\'click\',()=>{\n  const S=[[\'2026-08-03\',\'تبرعات شهرية من المغتربين\',15000],[\'2026-08-05\',\'إيجار المقر\',-3500],[\'2026-08-07\',\'رواتب المنسقين\',-6000],[\'2026-08-12\',\'وجبات ورشة التدريب\',-900],[\'2026-08-18\',\'رصيد اتصالات وإنترنت\',-600],\n  [\'2026-09-02\',\'منحة صغيرة من جهة مانحة\',12000],[\'2026-09-05\',\'إيجار المقر\',-3500],[\'2026-09-07\',\'رواتب المنسقين\',-6000],[\'2026-09-10\',\'طباعة مطبوعات الحملة\',-450],[\'2026-09-10\',\'طباعة مطبوعات الحملة\',-450],[\'2026-09-15\',\'مواصلات زيارة ميدانية\',-700],[\'2026-09-22\',\'أدوية للحملة الصحية\',-800],\n  [\'2026-10-01\',\'تبرعات شهرية\',9000],[\'2026-10-05\',\'إيجار المقر\',-3500],[\'2026-10-07\',\'رواتب المنسقين\',-6000],[\'2026-10-12\',\'إعلان ممول على فيسبوك\',-650],[\'2026-10-20\',\'شراء أجهزة حاسوب\',-22000],[\'2026-10-25\',\'وقود سيارة المبادرة\',-550],\n  [\'2026-11-02\',\'تبرعات شهرية\',14000],[\'2026-11-05\',\'إيجار المقر\',-3500],[\'2026-11-07\',\'رواتب المنسقين\',-6000],[\'2026-11-09\',\'\',-300]];\n  $(\'pos\').checked=false;load([[\'التاريخ\',\'البيان\',\'المبلغ\'],...S]);\n});\n</script>\n</body>\n</html>\n'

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
    html = DASHBOARD.replace("<main>", bar + "<main>", 1)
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
