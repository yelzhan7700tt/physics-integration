"""Static site generator for «Физиканы интеграциялап оқыту әдістемесі».

Usage:  python build.py      -> writes the site into ./site (deploy that folder to Vercel)
Content comes from data/scraped.json (taken from the old Tilda site) plus the constants below.
"""
import html, json, math, re, shutil
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "site"
DATA = json.loads((ROOT / "data" / "scraped.json").read_text(encoding="utf-8"))
SITE_NAME = "Физиканы интеграциялап оқыту әдістемесі"
YEAR = 2026
E = html.escape
CUR = ' aria-current="page"'

# ----------------------------------------------------------------- content
SUBJECTS = [  # slug, name, icon, old page ids (kmzh, pres, test)
    dict(k="bio", n="Биология", ic="i-leaf", kmzh="31064251", pres="31156133", test="bio"),
    dict(k="math", n="Математика", ic="i-sigma", kmzh="31080632", pres="31156740", test="math"),
    dict(k="chem", n="Химия", ic="i-flask", kmzh="31082221", pres="31156993", test="chem"),
    dict(k="inf", n="Информатика", ic="i-code", kmzh="31080003", pres="31156595", test="inf"),
    dict(k="hist", n="Тарих", ic="i-landmark", kmzh="31080875", pres="31156877", test="hist"),
    dict(k="pe", n="Дене шынықтыру", ic="i-run", kmzh="31079697", pres="31156452", test="pe"),
    dict(k="art", n="Көркем еңбек", ic="i-palette", kmzh="art", pres="art", test=None),
    dict(k="mus", n="Музыка", ic="i-music", kmzh="mus", pres="mus", test=None),
    dict(k="lit", n="Қазақ әдебиеті", ic="i-book", kmzh="lit", pres="lit", test=None),
]
SUBJ = {s["k"]: s for s in SUBJECTS}
SMALL_FILES = {  # single-file pages from the old site
    ("kmzh", "art"): [("Жылу құбылыстары", "https://disk.yandex.kz/i/mstBtDNiqwD1vA")],
    ("kmzh", "mus"): [("Тербелістер мен толқындар", "https://disk.yandex.kz/i/hIco-DpFMqSWTA")],
    ("kmzh", "lit"): [("МКТ, жылулық қозғалыс, диффузия", "https://disk.yandex.kz/i/HGpDHTi-Qpvaqw")],
    ("pres", "art"): [("Жылулық қозғалыс", "https://disk.yandex.kz/i/N5OXYT0jiB2WQQ")],
    ("pres", "mus"): [("Дыбыстың таралуы және оның қасиеттері", "https://disk.yandex.kz/i/dLY1-w4-PBoxfg")],
    ("pres", "lit"): [("МКТ. Жылулық қозғалыс. Диффузия", "https://disk.yandex.kz/i/dFK8Y4UpQKocsw")],
}

LECTURES = [  # title, plan, old page id
    ("Қазақстандағы физика ғылымында интеграция мәселесінің дамуы", ["Интеграция ұғымының ғылыми-теориялық негізі мен мазмұндық сипаттамасы", "Білім беру жүйесіндегі интеграция", "Интеграция ұғымының педагогикалық-психологиялық әдебиеттердегі анықтамасы"], "31419475"),
    ("ҚР білім беру жүйесінде білім алушының физиканы оқыту әдістемесін қалыптастырудың тарихи аспектісі", ["Білім алушының физиканы оқыту әдістемесін қалыптастыруда Қазақстан ағартушыларының алатын орны", "Қазақстандық жас ғалымдардың физиканы оқыту әдісін қалыптастыруға қосқан үлестері"], "31420039"),
    ("Физикалық ғылым жүйесінде интеграцияны қалыптастырудың алатын орны", ["Интеграцияны қалыптастырудың білім жүйесі мазмұнына тигізетін әсері", "Физиканы оқыту әдістемесін қалыптастыру ЖОО білім беру жүйесінің ажырамас бөлігі ретінде", "Физиканы интеграциялап оқыту әдісін қалыптастырудың психологиялық-педагогикалық ерекшеліктері"], "31423200"),
    ("«Интеграция» ұғымының мәні мен мағынасына ғылыми сипаттама", ["«Дүниетаным», «Ғылыми дүниетаным», «Білім алушының ғылыми дүниетанымы» ұғымдарының мәнін ғылыми тұрғыда негіздеу", "Ғылыми дүниетанымның мәні мен ерекшелігі", "Білім алушылардың ғылыми дүниетанымының түрлері"], "31423293"),
    ("Физиканы интеграциялап оқытудың әдістемелік заңдылықтары, қағидалары мен қызметтері", ["Физиканы интеграциялап оқытуды әдістемелік қалыптастырудың заңдылықтары", "Физиканы интеграциялап оқытуды әдістемелік қалыптастырудың қағидалары"], "31423472"),
    ("Физиканы оқыту әлеуметтік-педагогикалық мәселе ретінде", ["Физиканы оқытудағы тәрбиелеудің әлеуметтік жақтары", "Білім алушының физиканы оқытудағы педагогикалық шарттары", "Ғылыми дүниетанымын қалыптастыруда тәрбиелеудің психологиялық аспектілері"], "31423583"),
    ("Интеграцияланған білім жағдайында студенттердің ғылыми дүниетанымын қалыптастыру, дамыту жолдары", ["Педагогикалық процестегі ғылыми дүниетанымды қалыптастырудың мазмұны, формасы", "Ғылыми дүниетанымның құрылымы мен оны жүзеге асыру жолдары", "Магистранттың ғылыми дүниетанымының көрсеткіштері мен критерийлері"], "31425147"),
    ("Болашақ физика педагогтарының ғылыми дүниетанымын қалыптастыру моделі", ["Магистранттың ғылыми дүниетанымын қалыптастыру әдістері", "Магистранттың ғылыми дүниетанымын қалыптастыру моделі"], "31485511"),
    ("Болашақ физика педагогінің ғылыми дүниетанымын қалыптастыру жолдары, кезеңдері", ["Магистранттың ғылыми дүниетанымын қалыптастыру ерекшеліктері", "Магистранттың ғылыми дүниетанымын қалыптастыру кезеңдері", "Білім беру жүйесінде ғылыми дүниетанымды қалыптастырудың бірыңғай кезеңдері"], "31485629"),
    ("Ғылыми дүниетанымды қалыптастырудың заманауи даму кезеңдері", ["Ғылыми дүниетанымның білім жүйесі мазмұнына тигізетін әсері", "Жаңа қоғамдағы магистрант бойында ғылыми дүниетанымды қалыптастырудың мәні мен маңызы", "Магистрантты дайындауда дүниетанымдық түсінікті ескерудің маңыздылығы"], "31485728"),
    ("Қазіргі білім берудегі интеграциялық процестер", ["Физиканы интеграциялап оқытуды әдістемелік қалыптастырудағы педагог қызметтері", "Әлем ғалымдарының еңбектеріндегі физиканы оқыту әдісін қалыптастыру проблемалары"], "31485825"),
    ("Физика сабақтарында интерактивті оқыту технологиясы мен әдістерін қолдану", ["Интерактивті зияткерлік жеке және командалық ойындарды, сабақтан тыс турнирлер мен конкурстарды дамыту", "Бейінді оқыту үшін физика бойынша элективті курсты интерактивті қолдауды жоспарлау және әзірлеу"], "31485929"),
    ("Физика пәні бойынша интерактивті оқу сабақтарын ұйымдастыру", ["Есеп шығару сабақтарына интерактивті қолдау көрсету", "Физика пәні бойынша сабақтар мен сабақтан тыс сабақтарды интерактивті қолдауды әзірлеу саласындағы оқушылардың жобалық жұмысын ұйымдастыру"], "31486038"),
    ("Физиканы оқытуда оқушылардың зерттеу дағдыларын дамыту процесінде интерактивті құралдарды пайдалану", ["Эксперименттік жұмыста, оқушылардың жобаларында, зерттеу сабақтарында интерактивті технологияларды енгізу қажеттілігі мен мүмкіндіктері"], "31486145"),
    ("Педагогикалық ЖОО-да физиканы оқытудың интерактивті әдістеріне шолу", [], "31486189"),
]

LAB_FEATURE = [
    ("Сұйықтың тұтқырлық коэффициентін Стокс тәсілімен анықтау", "bio", "Тұтқырлық – сұйықтар мен газдардың негізгі қасиеттерінің бірі. Мысалы, машиналарды майлау үшін жанармайды алдын ала тұтқырлығына қарап таңдайды. Сұйықтың тұтқырлығы температураға қатты тәуелді.", "gS7KbHEAq30"),
    ("Математикалық маятник көмегімен еркін түсу үдеуін анықтау", "math", "Еркін түсу үдеуі – еркін материялық нүктенің ауырлық күші әсерінен алатын үдеуі. Мұндай үдеумен кез келген дене ауасыз кеңістікте Жер бетіне жақын биіктіктен құлағанда қозғалады.", "MIv7x-Nc5R0"),
    ("Температуралары әртүрлі суды араластырғандағы жылу мөлшерін салыстыру", "chem", "Жылу мөлшері Q – жылу берілу кезінде дененің алатын немесе жоғалтатын энергиясы. Судың температурасын неғұрлым көп өзгерту керек болса, соғұрлым көп жылу мөлшері қажет.", "-DH2hFpSvXw"),
]
LAB_VIRTUAL = ("Виртуалды зертхана: ЭҚК және ток көзінің ішкі кедергісін анықтау", "Электр қозғаушы күші (ЭҚК) – электр тізбегіне жалғанған, табиғаты электростатикалық емес энергия көзі. Тұйық тізбекте ток үздіксіз жүруі үшін тізбектен тыс энергия көзі қажет.", "KkuhLiL-deU")
LAB_ROWS = [
    ("1", "Әр түрлі объектілердің ұзындығын өлшеу", "HvHWjF9OlnE"), ("2", "Тікбұрышты және дөңгелек объектілердің ауданын анықтау", "KjDalLKPrd8"),
    ("3", "Зертханалық жұмыс №3", "YnmUdLmYD3g"), ("4", "Құю ыдысының көмегімен көлемді анықтау", "jZCOPVLYvjw"),
    ("5", "Секундомер көмегімен уақытты анықтау", "prbichwEobY"), ("6", "Иінтіректі таразымен объектілердің массасын анықтау", "sl7MWmsg7YM"),
    ("8", "Судың тығыздығын анықтау", "Wuqy8qdUY2Y"), ("9", "Салмақ пен гравитациялық күш арасындағы қатынас", "YpKw0N8VoUE"),
    ("10", "Тыныштық үйкеліс күші және оның масса мен бетке тәуелділігі", "soi2UWtCe-0"), ("11", "Массалар центрін эксперименттік анықтау", "GnQ8NFLk3zA"),
    ("12", "Штативтің (триподтың) орнықтылығы", "vCNmVloYIww"), ("13", "Гук заңы", "hZ6eEiYpvTg"),
    ("14", "Күшті арттыру", "dxkFBeiGXgo"), ("15", "Біржақты рычаг", "eIkQLxbLeA8"),
    ("16", "Екіжақты рычаг", "XhquD1Bpk54"), ("17", "Рычагты таразы", "a1o919OzdeQ"), ("18", "Белдікті беріліс", "jw6vOFE2SIU"),
]
MEDIA = ["Z5ZeNIXJm-0", "eGvoYuXvHOc", "yWMKYID5fr8", "rB83DpBJQsE", "FZP4de6EclU", "jsYwFizhncE", "BMoAlwM7e78",
         "CTguYcQ0UNM", "3hPtJofsUoA", "6ee5-DU7G9g", "m1TFRriujNM", "eCbO0DYD7-o", "sDokUuYNh4Y", "lRCCKcetY9c"]
REPORTS = [
    ("Білім берудегі интеграция", "Қыдыралі Ы.", "https://disk.yandex.kz/i/0WYSvQK3PZtvvQ"),
    ("Интеграция жайлы ұғымдар", "Рзабаева А.", "https://disk.yandex.kz/i/sXnGdHGe4LTJOA"),
    ("Интеграция ұғымының даму кезеңдері", "Кутыбай Ж.", "https://disk.yandex.kz/i/tG_Ij6TIKS8FTA"),
    ("Интеграция ұғымына түсініктеме беру", "Мұғал Р.", "https://disk.yandex.kz/i/RRlQmBvHpFVixg"),
    ("Интеграция туралы жалпы түсінік", "Сапарбек Аян", "https://disk.yandex.ru/i/3tD4cBcWn23mKg"),
    ("Интеграция ұғымына жалпы түсінік", "Салиева Дилбар", "https://disk.yandex.ru/i/epRMtv_7bI0fBw"),
    ("Интеграциялап оқыту жүйесі", "Адилбекова Жұлдыз", "https://disk.yandex.ru/i/sPJKxxkZq9aBhA"),
    ("Интеграция ұғымына зерттеу", "Анарбекова Сара", "https://disk.yandex.ru/i/alq3UT9qtL0mgw"),
    ("Интеграциялап оқыту технологиясы", "Маликова Жанара", "https://disk.yandex.ru/i/5uL8we2zEU0DmQ"),
    ("Интеграциялап оқыту технологиясы", "Сайын Гаухар", "https://disk.yandex.kz/i/w6egYpnPpIY00Q"),
    ("Интеграциялап оқыту технологиясы", "Сұлтанғалиева Назерке", "https://disk.yandex.kz/i/-Qqmm4g1r4idCg"),
]
AUTHOR_IMG = "https://static.tildacdn.com/tild3432-3830-4633-b733-363035623436/Elmira_Kozhabekova.jpg"
EMAIL = "physics.integration@gmail.com"
INSTA = "https://instagram.com/elmira_199191"
ADDRESS = "Шымкент қаласы, Байтұрсынов к-сі, 13"

# ----------------------------------------------------------------- helpers
def ic(i, cls="icon"):
    return f'<svg class="{cls}" aria-hidden="true"><use href="#{i}"/></svg>'

def files_for(kind, s):
    if (kind, s["k"]) in SMALL_FILES:
        return SMALL_FILES[(kind, s["k"])]
    raw = DATA["files"][s[kind]]
    out, seen = [], {}
    for f in raw:
        t = f["t"]
        t = re.sub(r"\s*\.(docx|pptx)$", "", t).strip()
        t = re.sub(r"\s*қмж$", "", t, flags=re.I).strip()
        t = t.replace("Бірқалыпты қоз", "Бірқалыпты қозғалыс").replace("1заңы", "1-заңы").replace("Капиллиярлық", "Капиллярлық").replace("Бүкіләлемдік", "Бүкіл әлемдік")
        t = t[0].upper() + t[1:]
        if t in seen:
            seen[t] += 1; t = f"{t} ({seen[t]}-нұсқа)"
        else:
            seen[t] = 1
        out.append((t, f["h"]))
    return out

BLOOM = [(f["t"], f["h"]) for f in DATA["files"]["35369905"]]

def fix_math(s):
    s = re.sub(r"\*\s?10\s?(-?\d{1,2})(?=\s?[A-Za-zА-Яа-яӘәҒғҚқҢңӨөҰұҮүҺһІі/]|$)", r"·10<sup>\1</sup>", s)
    s = re.sub(r"<br>\s*(<br>\s*)*$", "", s)
    return s.strip()

QUIZ = {}
for k, q in DATA["quiz"].items():
    QUIZ[k] = [dict(q=fix_math(x["q"]).lstrip(". "), a=[fix_math(a) for a in x["a"]], r=x["r"], img=x["img"]) for x in q["qs"]]

def lecture_body(text, plan):
    lines = [l.strip() for l in text.split("\n") if l.strip()]
    i = 1  # skip the heading and the (wrapped) plan lines: the plan is shown separately
    def is_plan(l):
        return bool(re.match(r"^\d+\.", l)) or l[0].islower() or (len(l) < 120 and not l.endswith("."))
    while i < len(lines) and is_plan(lines[i]):
        i += 1
    body, questions = lines[i:], []
    if "Бақылау сұрақтары" in body:
        j = body.index("Бақылау сұрақтары")
        questions = [re.sub(r"^\d+\.\s*", "", x) for x in body[j + 1:]]
        body = body[:j]
    out, ul = [], []
    def flush():
        if ul:
            out.append("<ul>" + "".join(f"<li>{x}</li>" for x in ul) + "</ul>"); ul.clear()
    for l in body:
        t = E(l)
        t = re.sub(r"(https?://[^\s)]+[^\s).,;])", r'<a href="\1" target="_blank" rel="noopener nofollow">\1</a>', t)
        if re.match(r"^[-–•]\s*", l):
            ul.append(re.sub(r"^[-–•]\s*", "", t)); continue
        flush()
        if len(l) < 70 and not re.search(r"[.;,:]$", l) and not re.match(r"^\d", l):
            out.append(f"<h2>{t}</h2>")
        else:
            out.append(f"<p>{t}</p>")
    flush()
    words = len(" ".join(body).split())
    return "\n".join(out), questions, max(1, round(words / 180))

LEC_DATA = []
for n, (t, plan, pid) in enumerate(LECTURES, 1):
    body, qs, mins = lecture_body(DATA["sub"][pid]["txt"], plan)
    LEC_DATA.append(dict(n=n, t=t, plan=plan, body=body, qs=qs, mins=mins))

# ----------------------------------------------------------------- layout
SPRITE = (ROOT / "src" / "sprite.svg").read_text(encoding="utf-8")
LOGO = '<svg viewBox="0 0 38 38" aria-hidden="true"><rect width="38" height="38" rx="11" fill="{bg}"/><g fill="none" stroke="{fg}" stroke-width="1.6"><ellipse cx="19" cy="19" rx="12.5" ry="5"/><ellipse cx="19" cy="19" rx="12.5" ry="5" transform="rotate(60 19 19)"/><ellipse cx="19" cy="19" rx="12.5" ry="5" transform="rotate(120 19 19)"/></g><circle cx="19" cy="19" r="2.6" fill="{dot}"/></svg>'

NAV = [("/", "Басты бет", None), ("materials", "Материалдар", None), ("/lectures/", "Лекциялар", "lectures"), ("/labs/", "Зертхана", "labs"),
       ("/media/", "Медиа", "media"), ("/reports/", "Баяндамалар", "reports"), ("/about/", "Автор", "about")]
MATERIALS = [("/kmzh/", "ҚМЖ", "Қысқа мерзімді сабақ жоспарлары", "i-file", "kmzh"),
             ("/presentations/", "Презентациялар", "Сабаққа арналған слайдтар", "i-slides", "presentations"),
             ("/tests/", "Тесттер", "Интерактивті интеграциялық тесттер", "i-check", "tests"),
             ("/program/", "Авторлық бағдарлама", "Жақында жарияланады", "i-clock", "program")]

def header(active):
    items = []
    for href, label, key in NAV:
        if href == "materials":
            cur = " current" if active in {m[4] for m in MATERIALS} else ""
            sub = "".join(f'<li><a href="{h}"{CUR if active == k else ""}><span class="ic">{ic(i)}</span><span><b>{l}</b><span>{d}</span></span></a></li>' for h, l, d, i, k in MATERIALS)
            items.append(f'<li><button class="dd{cur}" aria-expanded="false" aria-controls="sm-mat">Материалдар {ic("i-chev")}</button><ul class="submenu" id="sm-mat">{sub}</ul></li>')
        else:
            k = key or "home"
            items.append(f'<li><a href="{href}"{CUR if active == k else ""}>{label}</a></li>')
    return f'''<header class="top"><div class="wrap"><nav class="nav" id="nav" aria-label="Негізгі мәзір">
<a class="brand" href="/">{LOGO.format(bg="#1E3A5F", fg="#fff", dot="#FBBF24")}<span>Физиканы интеграциялап<small>оқыту әдістемесі</small></span></a>
<ul class="menu" id="menu">{"".join(items)}</ul>
<div class="auth-slot" id="authSlot"><a class="btn btn-primary btn-sm" href="/login/">{ic("i-user")}<span>Кіру</span></a></div>
<button class="menu-btn" id="menuBtn" aria-expanded="false" aria-controls="menu" aria-label="Мәзірді ашу">{ic("i-menu")}</button>
</nav></div></header>'''

def footer():
    return f'''<footer class="site"><div class="wrap"><div class="f-grid">
<div><a class="brand" href="/">{LOGO.format(bg="#fff", fg="#1E3A5F", dot="#A16207")}<span>Физиканы интеграциялап<small>оқыту әдістемесі</small></span></a>
<p>Студенттерге, оқушыларға және мұғалімдерге арналған электронды оқу-әдістемелік кешен: интеграциялық ҚМЖ, презентациялар, лекциялар, зертханалық жұмыстар және тесттер.</p></div>
<div><h3>Материалдар</h3><ul class="f-list"><li><a href="/kmzh/">ҚМЖ</a></li><li><a href="/presentations/">Презентациялар</a></li><li><a href="/tests/">Тесттер</a></li><li><a href="/program/">Авторлық бағдарлама</a></li></ul></div>
<div><h3>Оқу</h3><ul class="f-list"><li><a href="/lectures/">Лекциялар</a></li><li><a href="/labs/">Зертханалық жұмыстар</a></li><li><a href="/media/">Медиа</a></li><li><a href="/reports/">Баяндамалар</a></li></ul></div>
<div><h3>Байланыс</h3><ul class="f-list"><li>{ic("i-mail")}<a href="mailto:{EMAIL}">{EMAIL}</a></li><li>{ic("i-pin")}<span>{ADDRESS}</span></li><li>{ic("i-insta")}<a href="{INSTA}" target="_blank" rel="noopener">Instagram</a></li></ul></div>
</div><div class="f-bottom"><span>© 2022–{YEAR} {SITE_NAME}</span><a href="#top">Жоғарыға ↑</a></div></div></footer>'''

VIDEO_DIALOG = f'''<dialog class="vid" id="vid" aria-labelledby="vidTitle"><div class="vid-bar"><span id="vidTitle"></span><button class="vid-close" id="vidClose" aria-label="Бейнені жабу">{ic("i-x")}</button></div><div class="vid-box" id="vidBox"></div></dialog>'''

def page(path, title, desc, active, body, extra_head="", video=False, progress=False, noindex=False):
    full = SITE_NAME if title == SITE_NAME else f"{title} · {SITE_NAME}"
    doc = f'''<!DOCTYPE html>
<html lang="kk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(full)}</title>
<meta name="description" content="{E(desc)}">
<meta property="og:title" content="{E(full)}"><meta property="og:description" content="{E(desc)}"><meta property="og:type" content="website">
<meta name="theme-color" content="#1E3A5F">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Onest:wght@500;600;700;800&family=Golos+Text:wght@400;500;600;700&family=IBM+Plex+Mono:wght@500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/style.css">{'<meta name="robots" content="noindex">' if noindex else ''}{extra_head}
</head>
<body id="top">
<a class="skip" href="#main">Негізгі мазмұнға өту</a>
{SPRITE}
{'<div class="read-progress" aria-hidden="true"></div>' if progress else ''}
{header(active)}
<main id="main">
{body}
</main>
{footer()}
{VIDEO_DIALOG if video else ''}
<script src="/assets/app.js" defer></script>
<script src="/assets/config.js"></script>
<script type="module" src="/assets/auth.js"></script>
</body>
</html>'''
    doc = doc.replace("ə", "ә").replace("Ə", "Ә")  # Latin schwa -> Kazakh Cyrillic ә/Ә
    dest = OUT / path.strip("/") / "index.html" if path not in ("/404",) else OUT / "404.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(doc, encoding="utf-8")

def phead(crumbs, eyebrow, h1, lead, meta=""):
    cr = "".join(f'<li><a href="{h}">{E(t)}</a></li>' if h else f'<li aria-current="page">{E(t)}</li>' for t, h in crumbs)
    return f'''<div class="phead"><div class="wrap"><nav aria-label="Навигация жолы"><ol class="crumbs">{cr}</ol></nav>
<span class="eyebrow">{eyebrow}</span><h1>{h1}</h1>{f'<p class="lead">{lead}</p>' if lead else ''}{f'<div class="meta">{meta}</div>' if meta else ''}</div></div>'''

def thumb(v, title, dur=""):
    return f'<button class="thumb" type="button" data-v="{v}" data-t="{E(title)}" aria-label="Бейнені көру: {E(title)}"><img src="https://i.ytimg.com/vi/{v}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360"><span class="play"><span>{ic("i-play")}</span></span></button>'

def arrow():
    return f'<span class="go">{ic("i-arrow")}</span>'

# ----------------------------------------------------------------- pages
def build_home():
    map_data = json.dumps([dict(n=s["n"], href=f"/subjects/{s['k']}/") for s in SUBJECTS], ensure_ascii=False)
    nfiles = sum(len(files_for("kmzh", s)) + len(files_for("pres", s)) for s in SUBJECTS) + len(BLOOM)
    sections = [
        ("/kmzh/", "ҚМЖ", "472 бұйрық бойынша жазылған дайын қысқа мерзімді сабақ жоспарлары.", "i-file", f"{sum(len(files_for('kmzh', s)) for s in SUBJECTS)} файл"),
        ("/presentations/", "Презентациялар", "Пәнаралық байланыс көрсетілген сабақ слайдтары және Блум таксономиясы.", "i-slides", f"{sum(len(files_for('pres', s)) for s in SUBJECTS) + len(BLOOM)} файл"),
        ("/lectures/", "Лекциялар", "Интеграцияның теориясынан интерактивті әдістерге дейінгі 15 лекция.", "i-book", "15 лекция"),
        ("/labs/", "Зертханалық жұмыстар", "Интеграциялық және виртуалды жұмыстардың бейнежазбалары.", "i-flask", "21 жұмыс"),
        ("/tests/", "Тесттер", "Нәтижесі бірден шығатын интерактивті интеграциялық тесттер.", "i-check", "6 тест · 120 сұрақ"),
        ("/media/", "Медиа", "Физиканы интеграциялап оқытуға арналған бейнесабақтар.", "i-video", "14 бейне"),
        ("/reports/", "Баяндамалар", "Интеграциялап оқыту туралы студенттердің баяндамалары.", "i-mic", "11 баяндама"),
        ("/program/", "Авторлық бағдарлама", "Курстың авторлық бағдарламасы дайындалуда.", "i-clock", "Жақында"),
    ]
    tiles = "".join(f'''<a class="tile section-tile reveal" href="{h}"><span class="num">{n:02d}</span><div class="ic-box">{ic(i)}</div><h3>{t}</h3><p>{d}</p><div class="foot"><span class="count">{c}</span>{arrow()}</div></a>''' for n, (h, t, d, i, c) in enumerate(sections, 1))
    body = f'''
<div class="hero"><div class="wrap hero-grid"><div>
<span class="eyebrow">Электронды оқу-әдістемелік кешен</span>
<h1>Физиканы <em>интеграциялап</em> оқыту әдістемесі</h1>
<p class="lead">Физиканы биология, математика, химия, тарих және басқа пәндермен байланыстыра оқытуға арналған электронды қолданба. Дайын ҚМЖ, презентациялар, лекциялар, зертханалық жұмыстар мен тесттер бір жерде жинақталған.</p>
<div class="ctas"><a class="btn btn-primary" href="#sections">Бөлімдерді көру {ic("i-arrow")}</a><a class="btn btn-ghost" href="/tests/">{ic("i-check")}Тест тапсыру</a></div>
<div class="trust"><span class="ava" style="background-image:url('{AUTHOR_IMG}')"></span><span>Авторы: <b style="color:var(--primary)">Эльмира Қожабекова</b>, ОҚМПУ</span></div>
</div>
<div><svg class="map" id="map" viewBox="0 0 540 540" role="group" aria-label="Пәнаралық байланыс картасы">
<circle class="orbit" cx="270" cy="270" r="196"/><circle class="orbit" cx="270" cy="270" r="118"/>
<g class="spin" aria-hidden="true"><circle class="electron" cx="270" cy="74" r="6"/></g><g class="spin2" aria-hidden="true"><circle class="electron" cx="388" cy="270" r="4.5" opacity=".75"/></g>
<g id="mapLinks"></g><g id="mapNodes"></g>
<g class="core" aria-hidden="true"><circle cx="270" cy="270" r="66"/><text x="270" y="270">ФИЗИКА</text></g></svg>
<p class="map-tip">Пәнді басып, сол пән бойынша барлық материалды ашыңыз</p>
<script type="application/json" id="mapData">{map_data}</script></div>
</div></div>
<div class="wrap"><div class="stats reveal"><div class="stat"><b>9</b><span>интеграцияланған пән</span></div><div class="stat"><b>{nfiles}</b><span>ҚМЖ және презентация</span></div><div class="stat"><b>15</b><span>лекция</span></div><div class="stat"><b>120</b><span>тест сұрағы</span></div></div></div>

<section class="sec" id="sections"><div class="wrap">
<div class="sec-head reveal"><div><span class="eyebrow">Бөлімдер</span><h2>Сізге не керек?</h2></div><p>Әр бөлім өз бетінде орналасқан. Қажетті материалды тауып, бірден ашып немесе жүктеп алыңыз.</p></div>
<div class="grid g4">{tiles}</div></div></section>

<section class="sec alt"><div class="wrap">
<div class="sec-head reveal"><div><span class="eyebrow">Жоба туралы</span><h2>Интеграция деген не?</h2></div><p>Курс тек оқулық емес. Ол физикадан тереңірек білім алғысы келетін студенттер мен оқушыларға арналған электронды қолданба.</p></div>
<div class="grid g3">
<article class="card reveal"><div class="ic-box">{ic("i-layers")}</div><h3>Тереңірек түсіну</h3><p>Белгілі бір саладағы жалпы білімді бір оқу материалына мүмкіндігінше терең енгізу және біріктіру.</p></article>
<article class="card reveal"><div class="ic-box">{ic("i-spark")}</div><h3>Қызықты өту</h3><p>Бұрыннан белгілі нәрселерді жалықтыратын қайталанатын түсіндірулерді жою және оқу процесін жеделдету.</p></article>
<article class="card reveal"><div class="ic-box">{ic("i-bolt")}</div><h3>Жеделдету</h3><p>Сабақты қарқындату құралы. Пәнаралық байланыстарды сапалы, жаңа деңгейде жүзеге асырудың жоғары формасы.</p></article>
</div></div></section>

<section class="sec examples"><div class="wrap">
<div class="sec-head reveal"><div><span class="eyebrow">Мысалдар</span><h2>Физика басқа пәндермен қалай тоғысады</h2></div><a class="btn btn-ghost" href="/subjects/bio/">Пәндер бойынша {ic("i-arrow")}</a></div>
<div class="grid g3">
<article class="card reveal s-lit"><span class="chip-s">{ic("i-book")}Әдебиет</span><h3>Арба неге қозғалмайды?</h3><p>Крыловтың «Аққу, шортан һәм шаян» ертегісіндегі арбаның неліктен орнынан қозғалмайтыны күштердің қосылу заңымен түсіндіріледі.</p></article>
<article class="card reveal s-bio"><span class="chip-s">{ic("i-leaf")}Биология</span><h3>Көз қалай көреді?</h3><p>Физикадағы «Оптика» тақырыбы адам көзінің құрылысы қалай жұмыс істейтінін көрсетеді.</p></article>
<article class="card reveal s-chem"><span class="chip-s">{ic("i-flask")}Химия</span><h3>Атомнан молекулаға</h3><p>Молекулалық физика атомның құрылысы мен қозғалысын зерттейді, ал химия молекулалардың құрамы мен күйінің өзгерісін зерттейді.</p></article>
</div></div></section>

<section class="sec alt"><div class="wrap author">
<div class="photo reveal"><img src="{AUTHOR_IMG}" alt="Эльмира Қожабекова Курбаналиқызы" width="340" height="425" loading="lazy" onerror="this.style.visibility='hidden'"></div>
<div class="reveal"><span class="eyebrow">Жоба авторы</span><h2>Эльмира Қожабекова Курбаналиқызы</h2><p class="role">Оңтүстік Қазақстан мемлекеттік педагогикалық университеті</p>
<ul class="facts"><li>{ic("i-grad")}<span>6M011000 «Физика» магистрі, оқытушы</span></li><li>{ic("i-uni")}<span>8D01502 «Физика педагогін даярлау» білім беру бағдарламасының докторанты</span></li></ul>
<a class="btn btn-primary" href="/about/">Автор туралы {ic("i-arrow")}</a></div></div></section>

<section class="sec"><div class="wrap"><div class="cta reveal"><div><h2>Біліміңізді тексеріп көріңіз</h2><p>6 пән бойынша 120 сұрақ. Нәтиже мен қателердің талдауы бірден шығады.</p></div><a class="btn btn-light" href="/tests/">Тест тапсыру {ic("i-arrow")}</a></div></div></section>'''
    page("/", SITE_NAME, "Физиканы басқа пәндермен интеграциялап оқытуға арналған электронды оқу-әдістемелік кешен: ҚМЖ, презентациялар, лекциялар, зертханалық жұмыстар, тесттер.", "home", body)

def subject_tiles(kind, base):
    out = []
    for s in SUBJECTS:
        n = len(files_for(kind, s))
        out.append(f'<a class="tile s-{s["k"]} reveal" href="{base}{s["k"]}/"><div class="ic-box">{ic(s["ic"])}</div><h3>Физика – {s["n"]}</h3><div class="foot"><span class="count">{n} файл</span>{arrow()}</div></a>')
    return "".join(out)

def file_list(items, kind):
    ext = "docx" if kind == "kmzh" else "pptx"
    return '<div class="files">' + "".join(f'''<div class="file reveal"><span class="ext {ext}">{ext.upper()}</span><div><h3>{E(t)}</h3><p class="sub">Яндекс Диск · ашу немесе жүктеп алу</p></div><a class="btn btn-ghost btn-sm" href="{h}" target="_blank" rel="noopener">{ic("i-download")}Ашу</a></div>''' for t, h in items) + "</div>"

def aside_subjects(base, cur, title):
    li = "".join(f'<li class="s-{s["k"]}"><a href="{base}{s["k"]}/"{CUR if s["k"] == cur else ""}><span class="dot"></span>{s["n"]}</a></li>' for s in SUBJECTS)
    return f'<aside class="aside-box"><h3>{title}</h3><ul>{li}</ul></aside>'

def build_materials():
    for kind, base, name, key, lead in [
        ("kmzh", "/kmzh/", "ҚМЖ", "kmzh", "472 бұйрық бойынша жазылған дайын қысқа мерзімді сабақ жоспарлары. Пәнді таңдап, файлды ашыңыз немесе жүктеп алыңыз."),
        ("pres", "/presentations/", "Презентациялар", "presentations", "Физиканы басқа пәндермен байланыстыратын сабақ презентациялары. Пәнді таңдаңыз.")]:
        extra = ""
        if kind == "pres":
            extra = f'''<section class="sec alt"><div class="wrap"><div class="sec-head reveal"><div><span class="eyebrow">Қосымша</span><h2>Блум таксономиясы</h2></div><p>Оқу мақсаттарын Блум таксономиясы бойынша құруға арналған 8 презентация.</p></div>
{file_list(BLOOM, "pres")}</div></section>'''
        body = phead([("Басты бет", "/"), (name, None)], "Материалдар", name, lead,
                     f'<span class="tagx">{ic("i-layers")}9 пән</span><span class="tagx">{ic("i-file")}{sum(len(files_for(kind, s)) for s in SUBJECTS)} файл</span>') + \
            f'<section class="sec"><div class="wrap"><div class="grid g3">{subject_tiles(kind, base)}</div></div></section>{extra}'
        page(base, name, lead, key, body)
        for s in SUBJECTS:
            items = files_for(kind, s)
            rel = [f'<a class="btn btn-ghost btn-sm" href="/subjects/{s["k"]}/">{ic(s["ic"])}Пән бойынша барлығы</a>']
            other = ("/presentations/", "Презентациялар", "i-slides") if kind == "kmzh" else ("/kmzh/", "ҚМЖ", "i-file")
            rel.append(f'<a class="btn btn-ghost btn-sm" href="{other[0]}{s["k"]}/">{ic(other[2])}{other[1]}</a>')
            if s["test"]:
                rel.append(f'<a class="btn btn-ghost btn-sm" href="/tests/{s["k"]}/">{ic("i-check")}Тест</a>')
            body = f'<div class="s-{s["k"]}">' + phead([("Басты бет", "/"), (name, base), (s["n"], None)], f'{name} · {s["n"]}', f'Физика – {E(s["n"])}',
                         f'{"Қысқа мерзімді сабақ жоспарлары" if kind == "kmzh" else "Сабақ презентациялары"}: физика мен {E(s["n"].lower())} пәнінің байланысы.',
                         f'<span class="chip-s">{ic(s["ic"])}{s["n"]}</span><span class="tagx">{ic("i-file")}{len(items)} файл</span>') + \
                f'''</div><section class="sec"><div class="wrap layout"><div>{file_list(items, kind)}<div class="related">{"".join(rel)}</div></div>{aside_subjects(base, s["k"], "Басқа пәндер")}</div></section>'''
            page(f"{base}{s['k']}/", f"{name}: Физика – {s['n']}", f"Физика – {s['n']}: {name}.", key, body)

def build_subjects():
    for s in SUBJECTS:
        k, p = files_for("kmzh", s), files_for("pres", s)
        blocks = f'''<div class="sec-head reveal" style="margin-bottom:20px"><div><h2 style="font-size:26px">{ic("i-file")} ҚМЖ</h2></div><a class="btn btn-ghost btn-sm" href="/kmzh/{s["k"]}/">Бөлек бетте {ic("i-arrow")}</a></div>{file_list(k, "kmzh")}
<div class="sec-head reveal" style="margin:48px 0 20px"><div><h2 style="font-size:26px">Презентациялар</h2></div><a class="btn btn-ghost btn-sm" href="/presentations/{s["k"]}/">Бөлек бетте {ic("i-arrow")}</a></div>{file_list(p, "pres")}'''
        if s["test"]:
            blocks += f'''<div class="cta reveal" style="margin-top:48px"><div><h2>Физика – {s["n"]}: тест</h2><p>20 сұрақ. Жауап бергеннен кейін дұрыс-бұрысын бірден көресіз.</p></div><a class="btn btn-light" href="/tests/{s["k"]}/">Тестті бастау {ic("i-arrow")}</a></div>'''
        body = f'<div class="s-{s["k"]}">' + phead([("Басты бет", "/"), ("Пәндер", None), (s["n"], None)], "Пәнаралық байланыс", f'Физика + {E(s["n"])}',
                     f'Физика мен {E(s["n"].lower())} пәнін интеграциялап оқытуға арналған барлық материал бір бетте.',
                     f'<span class="chip-s">{ic(s["ic"])}{s["n"]}</span><span class="tagx">{len(k)} ҚМЖ</span><span class="tagx">{len(p)} презентация</span>' + (f'<span class="tagx">20 тест сұрағы</span>' if s["test"] else "")) + \
            f'</div><section class="sec"><div class="wrap layout"><div>{blocks}</div>{aside_subjects("/subjects/", s["k"], "Пәндер")}</div></section>'
        page(f"/subjects/{s['k']}/", f"Физика + {s['n']}", f"Физика мен {s['n']} интеграциясы: ҚМЖ, презентациялар, тест.", "subjects", body)

def build_lectures():
    rows = []
    for L in LEC_DATA:
        q = E((L["t"] + " " + " ".join(L["plan"])).lower())
        rows.append(f'''<a class="lec" href="/lectures/{L["n"]}/" data-n="{L["n"]}" data-q="{q}"><span class="n">{L["n"]:02d}</span><div><h3>{E(L["t"])}</h3><div class="t-sub"><span>{ic("i-clock")}{L["mins"]} мин оқу</span>{f'<span>{ic("i-list")}{len(L["plan"])} сұрақ жоспарда</span>' if L["plan"] else ""}{f'<span>{ic("i-help")}{len(L["qs"])} бақылау сұрағы</span>' if L["qs"] else ""}</div></div><span class="st">Оқу</span></a>''')
    body = phead([("Басты бет", "/"), ("Лекциялар", None)], "Лекциялық курс", "Лекциялар",
                 "Интеграция ұғымының теориялық негізінен бастап физика сабағындағы интерактивті технологияларға дейінгі 15 лекция. Оқыған лекцияларыңыз белгіленіп отырады.",
                 f'<span class="tagx">{ic("i-book")}15 лекция</span><span class="tagx">{ic("i-clock")}{sum(L["mins"] for L in LEC_DATA)} мин оқу</span>') + f'''
<section class="sec"><div class="wrap"><div class="toolbar"><label class="search"><span class="sr">Лекциядан іздеу</span>{ic("i-search")}<input type="search" id="lecSearch" placeholder="Іздеу, мысалы: дүниетаным" autocomplete="off"></label>
<span class="progress-pill"><span class="bar"><i id="lecBar" style="width:0"></i></span><span id="lecPct"></span></span></div>
<div class="lec-list" id="lecList">{"".join(rows)}</div><div class="empty" id="lecEmpty">Сәйкес лекция табылмады. Басқа сөзбен іздеп көріңіз, мысалы «интеграция» немесе «интерактивті».</div></div></section>'''
    page("/lectures/", "Лекциялар", "Физиканы интеграциялап оқыту әдістемесі бойынша 15 лекция.", "lectures", body)
    for i, L in enumerate(LEC_DATA):
        prev = LEC_DATA[i - 1] if i > 0 else None
        nxt = LEC_DATA[i + 1] if i + 1 < len(LEC_DATA) else None
        plan = f'<div class="plan"><h2>Лекция жоспары</h2><ol>{"".join(f"<li>{E(p)}</li>" for p in L["plan"])}</ol></div>' if L["plan"] else ""
        qs = f'<div class="quiz-box"><h2>{ic("i-help")}Бақылау сұрақтары</h2><ol>{"".join(f"<li>{E(q)}</li>" for q in L["qs"])}</ol></div>' if L["qs"] else ""
        pager = '<div class="pager">' + (f'<a href="/lectures/{prev["n"]}/"><small>← Алдыңғы · Лекция {prev["n"]}</small><b>{E(prev["t"])}</b></a>' if prev else "") + \
                (f'<a class="next" href="/lectures/{nxt["n"]}/"><small>Келесі · Лекция {nxt["n"]} →</small><b>{E(nxt["t"])}</b></a>' if nxt else "") + "</div>"
        aside = '<aside class="aside-box"><h3>Барлық лекциялар</h3><ul>' + "".join(f'<li><a href="/lectures/{x["n"]}/"{CUR if x["n"] == L["n"] else ""}><span style="font:600 12px var(--font-mono);color:var(--accent)">{x["n"]:02d}</span>{E(x["t"][:48] + ("…" if len(x["t"]) > 48 else ""))}</a></li>' for x in LEC_DATA) + "</ul></aside>"
        body = phead([("Басты бет", "/"), ("Лекциялар", "/lectures/"), (f"Лекция {L['n']}", None)], f"Лекция {L['n']:02d} / 15", E(L["t"]), "",
                     f'<span class="tagx">{ic("i-clock")}{L["mins"]} мин оқу</span>') + f'''
<section class="sec"><div class="wrap layout"><article class="article">{plan}{L["body"]}{qs}
<button class="btn btn-ghost mark-read" id="markRead" data-n="{L["n"]}" aria-pressed="false"></button>{pager}</article>{aside}</div></section>'''
        page(f"/lectures/{L['n']}/", f"Лекция {L['n']}. {L['t']}", L["t"], "lectures", body, progress=True)

def build_labs():
    feat = "".join(f'''<article class="vcard s-{s} reveal">{thumb(v, t)}<div class="info"><span class="chip-s">Физика – {SUBJ[s]["n"]}</span><h3>{E(t)}</h3><p>{E(d)}</p></div></article>''' for t, s, d, v in LAB_FEATURE)
    vt, vd, vv = LAB_VIRTUAL
    rows = "".join(f'<button class="lab-row" type="button" data-v="{v}" data-t="{E(t)}"><span class="ix">{n}</span><span>{E(t)}</span>{ic("i-play", "icon pi")}</button>' for n, t, v in LAB_ROWS)
    body = phead([("Басты бет", "/"), ("Зертханалық жұмыстар", None)], "Зертхана", "Зертханалық жұмыстар",
                 "Интеграциялық, виртуалды және практикалық зертханалық жұмыстардың бейнежазбалары. Жұмысты таңдасаңыз, бейне осы беттің ішінде ашылады.",
                 f'<span class="tagx">{ic("i-flask")}21 жұмыс</span><span class="tagx">{ic("i-video")}бейнемен</span>') + f'''
<section class="sec"><div class="wrap"><div class="sec-head reveal"><div><span class="eyebrow">Интеграциялық</span><h2>Пәнаралық зертханалық жұмыстар</h2></div></div><div class="grid g3">{feat}</div></div></section>
<section class="sec alt"><div class="wrap"><div class="grid g2" style="align-items:center;gap:40px">
<div class="reveal"><span class="eyebrow">Виртуалды зертхана</span><h2 style="font-size:clamp(24px,3vw,34px);margin:10px 0 14px">{E(vt)}</h2><p style="color:var(--muted-fg)">{E(vd)}</p></div>
<div class="vcard reveal">{thumb(vv, vt)}</div></div></div></section>
<section class="sec"><div class="wrap"><div class="sec-head reveal"><div><span class="eyebrow">Практикалық</span><h2>Зертханалық жұмыстар 1–18</h2></div><p>Өлшеу, масса, тығыздық, үйкеліс, рычагтар және басқа тақырыптар.</p></div><div class="lab-rows">{rows}</div></div></section>'''
    page("/labs/", "Зертханалық жұмыстар", "Физика бойынша интеграциялық және виртуалды зертханалық жұмыстардың бейнежазбалары.", "labs", body, video=True)

def build_media():
    cards = "".join(f'<article class="vcard reveal">{thumb(v, f"Бейнесабақ {i}")}<div class="info"><h3>Бейнесабақ {i:02d}</h3></div></article>' for i, v in enumerate(MEDIA, 1))
    body = phead([("Басты бет", "/"), ("Медиа", None)], "Медиа", "Бейнесабақтар", "Физиканы интеграциялап оқытуға арналған бейнематериалдар жинағы.",
                 f'<span class="tagx">{ic("i-video")}{len(MEDIA)} бейне</span>') + \
        f'<section class="sec"><div class="wrap"><div class="grid g4 media-grid">{cards}</div></div></section>'
    page("/media/", "Медиа", "Физиканы интеграциялап оқытуға арналған бейнесабақтар.", "media", body, video=True)

def build_reports():
    cols = ["#1E3A5F", "#2563EB", "#A16207", "#0E7490", "#7E22CE", "#15803D"]
    cards = "".join(f'''<a class="rep reveal" href="{u}" target="_blank" rel="noopener"><span class="count" style="font:500 13px var(--font-mono);color:var(--accent)">№{i:02d}</span><h3>{E(t)}</h3><span class="au"><span class="av" style="background:{cols[i % len(cols)]}">{E(a[0])}</span>{E(a)}</span><span class="go">Баяндамаға өту {ic("i-ext")}</span></a>''' for i, (t, a, u) in enumerate(REPORTS, 1))
    body = phead([("Басты бет", "/"), ("Баяндамалар", None)], "Студенттер жұмыстары", "Баяндамалар",
                 "Интеграция ұғымы мен интеграциялап оқыту технологиясы туралы студенттердің баяндамалары. Әрқайсысы Яндекс Дискіде ашылады.",
                 f'<span class="tagx">{ic("i-mic")}{len(REPORTS)} баяндама</span>') + f'<section class="sec"><div class="wrap"><div class="grid g3">{cards}</div></div></section>'
    page("/reports/", "Баяндамалар", "Интеграциялап оқыту туралы студенттердің баяндамалары.", "reports", body)

def build_tests():
    tiles = []
    for s in SUBJECTS:
        if not s["test"]:
            continue
        tiles.append(f'''<a class="tile s-{s["k"]} reveal" href="/tests/{s["k"]}/"><div class="ic-box">{ic(s["ic"])}</div><h3>Физика – {s["n"]}</h3><p>20 сұрақ · бір дұрыс жауап</p><span class="best" data-best="{s["k"]}" hidden></span><div class="foot"><span class="count">~10 мин</span>{arrow()}</div></a>''')
    body = phead([("Басты бет", "/"), ("Тесттер", None)], "Біліміңді тексер", "Интеграциялық тесттер",
                 "Физика пәні бойынша интеграциялық тест жинақтары. Жауап бергеннен кейін дұрыс-бұрысын бірден көресіз, соңында қателеріңіздің талдауы шығады. Үздік нәтижеңіз сақталып отырады.",
                 f'<span class="tagx">{ic("i-check")}6 тест</span><span class="tagx">{ic("i-help")}120 сұрақ</span>') + \
        f'<section class="sec"><div class="wrap"><div class="grid g3">{"".join(tiles)}</div></div></section>'
    page("/tests/", "Тесттер", "Физика бойынша интерактивті интеграциялық тесттер.", "tests", body)
    for s in SUBJECTS:
        if not s["test"]:
            continue
        data = json.dumps(dict(slug=s["k"], qs=QUIZ[s["test"]]), ensure_ascii=False).replace("</", "<\\/")
        body = f'<div class="s-{s["k"]}">' + phead([("Басты бет", "/"), ("Тесттер", "/tests/"), (s["n"], None)], "Интеграциялық тест", f'Физика – {E(s["n"])}', "",
                     f'<span class="chip-s">{ic(s["ic"])}{s["n"]}</span><span class="tagx">{ic("i-help")}20 сұрақ</span><a class="tagx" href="/subjects/{s["k"]}/" style="text-decoration:none">{ic("i-file")}Пән материалдары</a>') + \
            f'</div><section class="sec"><div class="wrap"><div class="quiz" id="quiz"><div class="q-card" aria-live="polite"></div></div><script type="application/json" id="quizData">{data}</script></div></section>'
        page(f"/tests/{s['k']}/", f"Тест: Физика – {s['n']}", f"Физика – {s['n']} интеграциялық тесті, 20 сұрақ.", "tests", body)

def build_program():
    body = phead([("Басты бет", "/"), ("Авторлық бағдарлама", None)], "Материалдар", "Авторлық бағдарлама", "") + f'''
<section class="sec"><div class="wrap"><div class="soon reveal"><div class="ic-box">{ic("i-clock")}</div><div><h2>Жақында жарияланады</h2><p>Курстың авторлық бағдарламасы дайындалуда. Осы уақытта лекциялар мен материалдармен танысып шығыңыз.</p>
<div style="display:flex;flex-wrap:wrap;gap:10px;margin-top:20px"><a class="btn btn-primary" href="/lectures/">Лекцияларға өту {ic("i-arrow")}</a><a class="btn btn-ghost" href="mailto:{EMAIL}">{ic("i-mail")}Хабарласу</a></div></div></div></div></section>'''
    page("/program/", "Авторлық бағдарлама", "Курстың авторлық бағдарламасы жақында жарияланады.", "program", body)

def build_about():
    body = phead([("Басты бет", "/"), ("Автор", None)], "Жоба туралы", "Автор және жоба", "") + f'''
<section class="sec"><div class="wrap author">
<div class="photo reveal"><img src="{AUTHOR_IMG}" alt="Эльмира Қожабекова Курбаналиқызы" width="340" height="425" onerror="this.style.visibility='hidden'"></div>
<div class="reveal"><span class="eyebrow">Жоба авторы</span><h2>Эльмира Қожабекова Курбаналиқызы</h2><p class="role">Оңтүстік Қазақстан мемлекеттік педагогикалық университеті</p>
<ul class="facts"><li>{ic("i-grad")}<span>6M011000 «Физика» магистрі, оқытушы</span></li><li>{ic("i-uni")}<span>8D01502 «Физика педагогін даярлау» білім беру бағдарламасының докторанты</span></li><li>{ic("i-layers")}<span>«Физиканы интеграциялап оқыту әдістемесі» электронды оқу-әдістемелік кешенінің авторы</span></li></ul>
<a class="btn btn-accent" href="{INSTA}" target="_blank" rel="noopener">{ic("i-insta")}Instagram арқылы жазу</a></div></div></section>
<section class="sec alt"><div class="wrap"><p class="quote reveal">«Интеграция – сабақты қарқындату құралы, пәнаралық байланыстарды <span>сапалы, жаңа деңгейде</span> жүзеге асырудың жоғары формасы.»</p></div></section>
<section class="sec"><div class="wrap grid g2" style="gap:48px;align-items:start">
<div class="reveal"><span class="eyebrow">Сайт туралы</span><h2 style="font-size:clamp(24px,3vw,34px);margin:10px 0 14px">Кімге арналған?</h2><p style="color:var(--muted-fg)">physics-integration.kz сайты студенттерге, оқушыларға және мұғалімдерге арналған. Мұнда сабаққа қажетті интеграциялық ҚМЖ мен презентацияларды жүктеп алуға, лекцияларды оқуға, зертханалық жұмыстардың бейнесін көруге және біліміңізді тестпен тексеруге болады.</p></div>
<div class="card reveal"><h3 style="margin-top:0">Байланыс</h3><ul class="contact-list" style="margin-top:16px">
<li><span class="ic-box">{ic("i-mail")}</span><span><small>Электронды пошта</small><a href="mailto:{EMAIL}">{EMAIL}</a></span></li>
<li><span class="ic-box">{ic("i-pin")}</span><span><small>Мекенжай</small><span>{ADDRESS}</span></span></li>
<li><span class="ic-box">{ic("i-insta")}</span><span><small>Instagram</small><a href="{INSTA}" target="_blank" rel="noopener">@elmira_199191</a></span></li></ul></div>
</div></section>'''
    page("/about/", "Автор және жоба", "Жоба авторы Эльмира Қожабекова туралы және байланыс.", "about", body)

def field(id_, name, label, typ="text", rule="", ac="", hint="", match="", extra=""):
    attrs = f' data-rule="{rule}"' if rule else ""
    attrs += f' data-match="{match}"' if match else ""
    attrs += f' autocomplete="{ac}"' if ac else ""
    h = f'<p class="f-hint" id="{id_}-hint">{hint}</p>' if hint else ""
    desc = f' aria-describedby="{id_}-hint"' if hint else ""
    if typ == "password":
        inp = f'<div class="pw"><input id="{id_}" name="{name}" type="password"{attrs}{desc} required{extra}><button type="button" class="pw-toggle" aria-label="Құпиясөзді көрсету" aria-pressed="false">{ic("i-eye")}</button></div>'
    else:
        inp = f'<input id="{id_}" name="{name}" type="{typ}"{attrs}{desc} required{extra}>'
    return f'<div class="field"><label for="{id_}">{label}</label>{inp}{h}</div>'

AUTH_ASIDE = f'''<aside class="auth-aside" aria-hidden="true"><div class="aa-in">{LOGO.format(bg="rgba(255,255,255,.12)", fg="#fff", dot="#FBBF24")}
<h2>Жеке кабинетте не бар?</h2><ul>
<li>{ic("i-check-c")}<span><b>Тест нәтижелері</b>Әр әрекет пен үздік нәтиже сақталады</span></li>
<li>{ic("i-book")}<span><b>Лекция прогресі</b>Оқылған лекциялар кез келген құрылғыда көрінеді</span></li>
<li>{ic("i-cloud")}<span><b>Бұлтта синхрондау</b>Телефоннан да, компьютерден де жалғастырыңыз</span></li></ul>
<p>Материалдар мен тесттер тіркелусіз де ашық.</p></div></aside>'''

def auth_page(path, title, desc, h1, lead, form_id, fields, submit, below):
    warn = '<p class="config-warn" hidden>Тіркелу жүйесі әлі қосылмаған: сайт иесі Supabase баптауларын енгізуі керек.</p>'
    body = f'''<section class="auth-wrap"><div class="wrap auth-grid"><div class="auth-card">
<nav aria-label="Навигация жолы"><ol class="crumbs"><li><a href="/">Басты бет</a></li><li aria-current="page">{E(title)}</li></ol></nav>
<h1>{h1}</h1><p class="lead">{lead}</p>
<form id="{form_id}" class="auth-form" novalidate>{warn}<div class="form-msg" hidden tabindex="-1" role="status"></div>
{"".join(fields)}<button class="btn btn-primary btn-block" type="submit">{submit}</button></form>
<div class="auth-below">{below}</div></div>{AUTH_ASIDE}</div></section>'''
    page(path, title, desc, None, body, noindex=True)

def build_auth():
    auth_page("/login/", "Кіру", "Жеке кабинетке кіру.", "Қайта қош келдіңіз", "Email мен құпиясөзіңізді енгізіп, жеке кабинетке кіріңіз.", "loginForm",
              [field("lEmail", "email", "Email", "email", "email", "email", extra=' inputmode="email" spellcheck="false"'),
               field("lPass", "password", "Құпиясөз", "password", "password", "current-password"),
               '<p class="f-row"><a href="/reset/">Құпиясөзді ұмыттыңыз ба?</a></p>'],
              f'Кіру {ic("i-arrow")}', 'Аккаунтыңыз жоқ па? <a href="/signup/">Тіркелу</a>')
    roles = "".join(f'<label class="seg-opt"><input type="radio" name="role" value="{k}"{" checked" if k == "student" else ""}><span>{v}</span></label>' for k, v in (("student", "Студент"), ("pupil", "Оқушы"), ("teacher", "Мұғалім")))
    auth_page("/signup/", "Тіркелу", "Сайтта тіркеліп, тест нәтижелері мен оқу прогресін сақтаңыз.", "Аккаунт ашу", "Тіркеліп, тест нәтижелері мен лекция прогресін сақтаңыз. Бұл тегін.", "signupForm",
              [field("sName", "name", "Аты-жөні", "text", "name", "name"),
               f'<fieldset class="field seg"><legend>Мен</legend><div class="seg-row">{roles}</div></fieldset>',
               field("sEmail", "email", "Email", "email", "email", "email", extra=' inputmode="email" spellcheck="false"'),
               field("sPass", "password", "Құпиясөз", "password", "newpass", "new-password", "Кемінде 8 таңба"),
               field("sPass2", "password2", "Құпиясөзді қайталаңыз", "password", "newpass", "new-password", match="password")],
              f'Тіркелу {ic("i-arrow")}', 'Аккаунтыңыз бар ма? <a href="/login/">Кіру</a>')
    auth_page("/reset/", "Құпиясөзді қалпына келтіру", "Құпиясөзді қалпына келтіру.", "Құпиясөзді ұмыттыңыз ба?", "Тіркелген email-ді енгізіңіз, біз оған жаңа құпиясөз орнату сілтемесін жібереміз.", "resetForm",
              [field("rEmail", "email", "Email", "email", "email", "email", extra=' inputmode="email" spellcheck="false"')],
              "Сілтеме жіберу", '<a href="/login/">Кіру бетіне оралу</a>')
    auth_page("/update-password/", "Жаңа құпиясөз", "Жаңа құпиясөз орнату.", "Жаңа құпиясөз", "Жаңа құпиясөзді екі рет енгізіңіз.", "updateForm",
              [field("uPass", "password", "Жаңа құпиясөз", "password", "newpass", "new-password", "Кемінде 8 таңба"),
               field("uPass2", "password2", "Қайталаңыз", "password", "newpass", "new-password", match="password")],
              "Сақтау", '<a href="/login/">Кіру бетіне оралу</a>')
    body = phead([("Басты бет", "/"), ("Жеке кабинет", None)], "Аккаунт", "Жеке кабинет", "Оқу прогресіңіз бен тест нәтижелеріңіз.") + \
        '<section class="sec"><div class="wrap" id="account"><div class="acc-loading" role="status"><span class="spin" aria-hidden="true"></span>Жүктелуде…</div></div></section>'
    page("/account/", "Жеке кабинет", "Жеке кабинет.", None, body, noindex=True)

def build_404():
    body = f'<div class="wrap nf"><b>404</b><h1 style="margin:16px 0 10px">Бет табылмады</h1><p style="color:var(--muted-fg);margin-bottom:24px">Сілтеме ескірген болуы мүмкін. Басты бетке оралып, қажетті бөлімді таңдаңыз.</p><a class="btn btn-primary" href="/">Басты бетке {ic("i-arrow")}</a></div>'
    page("/404", "Бет табылмады", "Бет табылмады", None, body)

# ----------------------------------------------------------------- run
if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for c in OUT.iterdir():  # empty the folder (it may be held open by a preview server)
        shutil.rmtree(c) if c.is_dir() else c.unlink()
    (OUT / "assets").mkdir(parents=True)
    for f in (ROOT / "src" / "assets").iterdir():
        shutil.copy(f, OUT / "assets" / f.name)
    vc = json.loads((ROOT / "src" / "vercel.json").read_text(encoding="utf-8"))
    old = {}  # old Tilda page ids -> new paths, so links to the old site keep working
    for s in SUBJECTS:
        for kind, base in (("kmzh", "/kmzh/"), ("pres", "/presentations/")):
            if s[kind].isdigit():
                old[s[kind]] = f"{base}{s['k']}/"
    for n, (_, _, pid) in enumerate(LECTURES, 1):
        old[pid] = f"/lectures/{n}/"
    for k, pid in {"bio": "31534232", "math": "31520946", "inf": "31514543", "pe": "31521339", "hist": "31515724", "chem": "31501693"}.items():
        old[pid] = f"/tests/{k}/"
    old.update({"34051200": "/kmzh/art/", "34051206": "/kmzh/mus/", "34051216": "/kmzh/lit/", "34051225": "/presentations/art/",
                "34051228": "/presentations/mus/", "34051231": "/presentations/lit/", "35369905": "/presentations/", "34045657": "/"})
    vc["redirects"] += [{"source": f"/page{pid}.html", "destination": dest, "permanent": True} for pid, dest in old.items()]
    (OUT / "vercel.json").write_text(json.dumps(vc, ensure_ascii=False, indent=2), encoding="utf-8")
    # same config at the project root, for when the whole folder (or its Git repo) is deployed: serve only site/
    root_vc = {"$schema": "https://openapi.vercel.sh/vercel.json", "framework": None, "buildCommand": "", "installCommand": "", "outputDirectory": "site", **vc}
    (ROOT / "vercel.json").write_text(json.dumps(root_vc, ensure_ascii=False, indent=2), encoding="utf-8")
    build_home(); build_materials(); build_subjects(); build_lectures(); build_labs()
    build_media(); build_reports(); build_tests(); build_program(); build_about(); build_auth(); build_404()
    pages = sorted(p.relative_to(OUT).as_posix() for p in OUT.rglob("*.html"))
    print(f"built {len(pages)} pages into {OUT}")
