from extras import app
from flask import request, redirect, make_response

MAIL = "Sharifhamadmoko122@gmail.com"
NAMES = {"ar": "العربية", "en": "English", "fr": "Français", "el": "Ελληνικά"}
T = {
"ar": ["شروط الاستخدام والخصوصية", "عني", "تواصل معنا",
 ["الموقع أداة مساعدة. النتائج من ذكاء اصطناعي وقد تخطئ، وليست نصيحة طبية أو مالية أو قانونية.",
  "المستخدم مسؤول عن ملفاته وقراراته. لا يتحمل المطور المسؤولية إلا بالقدر الذي يفرضه القانون.",
  "المسؤول عن البيانات: شريف حماد، " + MAIL,
  "نعالج بريدك وملفاتك ونتائج التحليل لتقديم الخدمة، بناءً على موافقتك.",
  "محتوى الملف يُرسل إلى Google Gemini. في الخدمة المجانية قد تستخدمه Google لتحسين منتجاتها. لا ترفع بيانات حقيقية حساسة.",
  "يمكنك طلب الاطلاع على بياناتك أو تصحيحها أو حذفها، وسحب موافقتك، والشكوى لسلطة حماية البيانات. تبقى البيانات حتى تطلب حذفها.",
  "نستخدم ملفات تعريف ضرورية للدخول وحفظ الموافقة."],
 ["عمري 18 سنة أو أكثر", "قرأت الشروط وأوافق عليها", "أوافق صراحةً على معالجة ملفاتي، بما فيها البيانات الصحية"], "أوافق وأتابع",
 "أنا شريف حماد توري، مطور سوداني، خريج جامعة السودان، وطالب حالياً في جامعة الشعب الأمريكية.",
 "اكتب رسالتك", "أوافق على استخدام بريدي ورسالتي للرد علي", "إرسال"],
"en": ["Terms of Use and Privacy", "About me", "Contact",
 ["This is an assistance tool. Results are AI-generated, may be wrong, and are not medical, financial or legal advice.",
  "You are responsible for your files and decisions. The developer's liability is limited as far as the law allows.",
  "Data controller: Sharif Hamad, " + MAIL,
  "We process your email, files and results to provide the service, based on your consent.",
  "File content is sent to Google Gemini. On the free tier Google may use it to improve its products. Do not upload real sensitive data.",
  "You may ask to access, correct or delete your data, withdraw consent, and complain to a data protection authority. Data is kept until you ask for deletion.",
  "We use only the cookies needed for login and to remember your consent."],
 ["I am 18 or older", "I have read and accept the terms", "I explicitly consent to the processing of my files, including health data"], "Accept and continue",
 "I am Sharif Hamad Tori, a Sudanese developer, a graduate of the University of Sudan and currently a student at University of the People.",
 "Your message", "I agree that my email and message are used to reply to me", "Send"],
"fr": ["Conditions et confidentialité", "À propos", "Contact",
 ["Outil d'assistance. Les résultats sont générés par IA, peuvent être erronés et ne constituent pas un avis médical, financier ou juridique.",
  "Vous êtes responsable de vos fichiers et décisions. La responsabilité du développeur est limitée dans la mesure permise par la loi.",
  "Responsable du traitement : Sharif Hamad, " + MAIL,
  "Nous traitons votre e-mail, vos fichiers et les résultats pour fournir le service, sur la base de votre consentement.",
  "Le contenu des fichiers est envoyé à Google Gemini. En version gratuite, Google peut l'utiliser pour améliorer ses produits. N'envoyez pas de données sensibles réelles.",
  "Vous pouvez demander l'accès, la rectification ou l'effacement, retirer votre consentement et saisir une autorité de protection des données. Conservation jusqu'à votre demande d'effacement.",
  "Seuls les cookies nécessaires à la connexion et au consentement sont utilisés."],
 ["J'ai 18 ans ou plus", "J'ai lu et j'accepte les conditions", "Je consens explicitement au traitement de mes fichiers, y compris les données de santé"], "Accepter et continuer",
 "Je suis Sharif Hamad Tori, développeur soudanais, diplômé de l'Université du Soudan et étudiant à University of the People.",
 "Votre message", "J'accepte que mon e-mail et mon message servent à me répondre", "Envoyer"],
"el": ["Όροι χρήσης και απόρρητο", "Σχετικά", "Επικοινωνία",
 ["Βοηθητικό εργαλείο. Τα αποτελέσματα παράγονται από ΤΝ, μπορεί να είναι λανθασμένα και δεν αποτελούν ιατρική, οικονομική ή νομική συμβουλή.",
  "Είστε υπεύθυνοι για τα αρχεία και τις αποφάσεις σας. Η ευθύνη του προγραμματιστή περιορίζεται όσο επιτρέπει ο νόμος.",
  "Υπεύθυνος επεξεργασίας: Sharif Hamad, " + MAIL,
  "Επεξεργαζόμαστε το email, τα αρχεία και τα αποτελέσματα για την παροχή της υπηρεσίας, με τη συγκατάθεσή σας.",
  "Το περιεχόμενο των αρχείων αποστέλλεται στο Google Gemini. Στη δωρεάν έκδοση η Google μπορεί να το χρησιμοποιήσει για βελτίωση των προϊόντων της. Μην ανεβάζετε πραγματικά ευαίσθητα δεδομένα.",
  "Μπορείτε να ζητήσετε πρόσβαση, διόρθωση ή διαγραφή, να ανακαλέσετε τη συγκατάθεση και να υποβάλετε καταγγελία στην αρχή προστασίας δεδομένων. Τα δεδομένα διατηρούνται έως ότου ζητήσετε διαγραφή.",
  "Χρησιμοποιούμε μόνο τα απαραίτητα cookies για σύνδεση και συγκατάθεση."],
 ["Είμαι 18 ετών και άνω", "Διάβασα και αποδέχομαι τους όρους", "Συγκατατίθεμαι ρητά στην επεξεργασία των αρχείων μου, και δεδομένων υγείας"], "Αποδοχή",
 "Είμαι ο Sharif Hamad Tori, Σουδανός προγραμματιστής, απόφοιτος του Πανεπιστημίου του Σουδάν και φοιτητής στο University of the People.",
 "Το μήνυμά σας", "Συμφωνώ να χρησιμοποιηθούν το email και το μήνυμά μου για απάντηση", "Αποστολή"]}

def page(path, body_of):
    l = request.args.get("l", "ar")
    if l not in T: l = "ar"
    t = T[l]
    langs = " | ".join('<a href="%s?l=%s">%s</a>' % (path, k, v) for k, v in NAMES.items())
    nav = " | ".join('<a href="%s?l=%s">%s</a>' % (p, l, t[i]) for i, p in enumerate(["/x-terms", "/x-about", "/x-contact"]))
    return ('<!doctype html><html lang="%s" dir="%s"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>'
            '<body style="font-family:sans-serif;max-width:640px;margin:auto;padding:16px;line-height:1.8"><p>%s</p><p>%s</p>%s</body></html>'
            % (l, "rtl" if l == "ar" else "ltr", langs, nav, body_of(t, l)))

@app.route("/x-terms")
def x_terms():
    def body(t, l):
        items = "".join("<li>%s</li>" % s for s in t[3])
        boxes = "".join('<p><label><input type="checkbox" name="c%d" required> %s</label></p>' % (i, s) for i, s in enumerate(t[4]))
        return '<h2>%s</h2><ul>%s</ul><form action="/x-accept">%s<button>%s</button></form>' % (t[0], items, boxes, t[5])
    return page("/x-terms", body)

@app.route("/x-accept")
def x_accept():
    if not all(request.args.get("c%d" % i) for i in range(3)):
        return redirect("/x-terms")
    r = make_response(redirect("/"))
    r.set_cookie("terms_ok", "1", max_age=31536000, samesite="Lax")
    return r

@app.route("/x-about")
def x_about():
    return page("/x-about", lambda t, l: "<h2>%s</h2><p>%s</p>" % (t[1], t[6]))

@app.route("/x-contact")
def x_contact():
    def body(t, l):
        js = "location.href='mailto:" + MAIL + "?subject=Contact&body='+encodeURIComponent(this.m.value);return false"
        return ('<h2>%s</h2><form onsubmit="%s"><textarea name="m" rows="6" style="width:100%%" placeholder="%s" required></textarea>'
                '<p><label><input type="checkbox" required> %s</label></p><button>%s</button></form>' % (t[2], js, t[7], t[8], t[9]))
    return page("/x-contact", body)

@app.before_request
def need_terms():
    if (request.method == "GET" and "text/html" in request.headers.get("Accept", "")
            and not request.path.startswith(("/x-", "/static"))
            and not request.cookies.get("terms_ok")):
        return redirect("/x-terms")

BG = """<canvas id="bg" style="position:fixed;inset:0;width:100%;height:100%;pointer-events:none;opacity:.35;z-index:9999"></canvas>
<p style="text-align:center"><a href="/x-terms">الشروط</a> | <a href="/x-about">عني</a> | <a href="/x-contact">تواصل معنا</a></p>
<script>(function(){
var c=document.getElementById('bg'),g=c.getContext('2d'),p=[],i;
function size(){c.width=innerWidth;c.height=innerHeight}size();onresize=size;
for(i=0;i<40;i++)p.push([Math.random()*innerWidth,Math.random()*innerHeight,Math.random()-.5,Math.random()-.5,i*9]);
(function draw(){g.clearRect(0,0,c.width,c.height);
p.forEach(function(a,i){a[0]+=a[2];a[1]+=a[3];if(a[0]<0||a[0]>c.width)a[2]*=-1;if(a[1]<0||a[1]>c.height)a[3]*=-1;
g.fillStyle=g.strokeStyle='hsl('+a[4]+',80%,55%)';g.fillRect(a[0],a[1],3,3);
p.slice(i+1).forEach(function(b){if(Math.hypot(a[0]-b[0],a[1]-b[1])<110){g.beginPath();g.moveTo(a[0],a[1]);g.lineTo(b[0],b[1]);g.stroke()}})});
requestAnimationFrame(draw)})();
var f=window.fetch;window.fetch=function(u,o){var r=f.apply(this,arguments);
if(o&&String(o.method).toUpperCase()==='POST')r.then(function(x){if(x.ok)c.style.display='none'},function(){});return r};
})();</script>"""

@app.after_request
def add_bg(r):
    if r.mimetype == "text/html" and not request.path.startswith("/x-"):
        r.direct_passthrough = False
        h = r.get_data(as_text=True)
        if "</body>" in h:
            r.set_data(h.replace("</body>", BG + "</body>"))
    return r
