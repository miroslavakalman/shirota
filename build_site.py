"""Пересобирает сайт: новый лендинг, страница документации, общее меню.
Старая страница с картой переезжает в map.html, калькулятор получает меню.
Запуск из корня проекта: python build_site.py   (название меняется в NAME ниже)."""
import os
import re
import shutil

NAME = "Широта"
FD = "frontend"

TOKENS = """:root{--paper:#fff;--ink:#1c2432;--mute:#6c7686;--rule:#d9dde3;--accent:#2c3fd1;--serif:"Spectral",Georgia,"Times New Roman",serif;--sans:"Golos Text",system-ui,-apple-system,"Segoe UI",sans-serif;color-scheme:light}
:root[data-theme=dark]{--paper:#141922;--ink:#e6e9ee;--mute:#8b94a3;--rule:#2a3140;--accent:#8d9bff;color-scheme:dark}
"""
NAV_CSS = """nav.site{position:fixed;top:12px;left:22px;z-index:1000;display:flex;gap:18px;align-items:baseline;background:var(--paper);padding:4px 10px;font:400 14px var(--sans)}
nav.site a{color:var(--mute);text-decoration:none}nav.site a:hover,nav.site a[aria-current]{color:var(--ink)}
nav.site .brand{font:italic 400 18px var(--serif);color:var(--ink)}
@media(max-width:560px){nav.site{gap:12px;left:6px}}
"""
PAGE_CSS = """*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font:400 16px/1.6 var(--sans);-webkit-font-smoothing:antialiased}
a{color:inherit}a:focus-visible,button:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
#theme{position:fixed;top:14px;right:18px;z-index:1000;font:inherit;font-size:14px;color:var(--mute);background:var(--paper);border:0;padding:4px 8px;cursor:pointer}
main{max-width:1080px;margin:0 auto;padding:12vh 7vw 6vh}
h1{font:300 clamp(40px,6vw,76px)/1.05 var(--serif);letter-spacing:-.02em;margin:0 0 20px;max-width:14em}
.lead{color:var(--mute);font-size:18px;max-width:34em;margin:0 0 32px}
.cta a{font:300 24px var(--serif);text-decoration:none;border-bottom:1px solid var(--accent);padding-bottom:3px;margin-right:28px;display:inline-block;margin-bottom:12px}
.cta a:hover{color:var(--accent)}
section{padding:52px 0;border-top:1px solid var(--rule);margin-top:52px}
h2{font:italic 400 24px/1.3 var(--serif);margin:0 0 16px}
.cols,.steps{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:40px;padding:0;list-style:none}
.steps{grid-template-columns:repeat(4,minmax(0,1fr));gap:28px;counter-reset:s}
.steps li::before{counter-increment:s;content:counter(s);display:block;font:italic 300 34px var(--serif);color:var(--accent)}
.cols h3{font:italic 400 20px var(--serif);margin:0 0 6px}
.cols p,.steps p,.mute{margin:0;color:var(--mute);font-size:15px}
.nums{display:flex;gap:56px;flex-wrap:wrap}.nums b{display:block;font:300 52px/1 var(--serif)}.nums span{color:var(--mute);font-size:14px}
footer{padding:40px 0 20px;color:var(--mute);font-size:13.5px;border-top:1px solid var(--rule)}
.doc{display:grid;grid-template-columns:190px minmax(0,1fr);gap:56px}
.toc{position:sticky;top:64px;align-self:start;font-size:14px}.toc a{display:block;color:var(--mute);text-decoration:none;padding:3px 0}.toc a:hover{color:var(--ink)}
.doc section{margin-top:0;padding:36px 0}.doc section:first-child{border-top:0;padding-top:0}
table{border-collapse:collapse;width:100%;font-size:14.5px;margin:12px 0}th{text-align:left;color:var(--mute);font-weight:400}
td,th{padding:6px 14px 6px 0;border-bottom:1px solid var(--rule);vertical-align:top}
pre{border:1px solid var(--rule);padding:12px 14px;overflow-x:auto;font:13px/1.5 ui-monospace,Consolas,monospace}code{font:13px ui-monospace,Consolas,monospace}
li{margin:4px 0}.doc ul{padding-left:20px}
@media(max-width:860px){.cols,.steps{grid-template-columns:1fr}.doc{grid-template-columns:1fr;gap:20px}.toc{position:static}main{padding-top:14vh}}
"""
HEAD = """<!doctype html>
<html lang="ru" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>@T@</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Golos+Text:wght@400;500&family=Spectral:ital,wght@0,300;1,300;1,400&subset=cyrillic" rel="stylesheet">
<link rel="stylesheet" href="css/site.css">
</head>
<body>
@NAV@
<button id="theme" type="button"></button>
"""
TAIL = """<script>
const r=document.documentElement,b=document.getElementById("theme");
function set(t){r.dataset.theme=t;b.textContent=t==="dark"?"Светлая тема":"Тёмная тема";try{localStorage.setItem("theme",t)}catch(e){}}
let s=null;try{s=localStorage.getItem("theme")}catch(e){}
set(s==="dark"?"dark":"light");b.onclick=()=>set(r.dataset.theme==="dark"?"light":"dark");
</script>
</body>
</html>
"""

INDEX = """<main>
<h1>Сколько энергии даст солнце и ветер в вашей точке</h1>
<p class="lead">Оценка выработки и окупаемости солнечной и ветровой станции для любой точки России. По данным NASA и PVGIS за 2018–2023 годы.</p>
<p class="cta"><a href="map.html">Открыть карту</a><a href="calculator.html">Калькулятор окупаемости</a></p>

<section><h2>Что внутри</h2><div class="cols">
<div><h3>Выработка по часам</h3><p>Типичные сутки для выбранной даты: среднее и разброс между годами, а не прогноз погоды.</p></div>
<div><h3>Окупаемость</h3><p>Нагрузка, батарея, тариф и стоимость оборудования. Срок окупаемости с разбросом по погодным годам.</p></div>
<div><h3>Любая точка России</h3><p>Модель обучена на 28 городах, а для остальных мест погода подгружается из NASA по клику.</p></div>
</div></section>

<section><h2>Как это работает</h2><ol class="steps">
<li><p>Вы выбираете точку на карте, дату и мощность станции.</p></li>
<li><p>Берём погоду этой точки за шесть лет: радиацию, температуру, ветер.</p></li>
<li><p>Модель переводит погоду в выработку. Ветер считается по кривой мощности турбины.</p></li>
<li><p>Часовая симуляция нагрузки и батареи даёт экономику.</p></li>
</ol></section>

<section><h2>В цифрах</h2><div class="nums">
<div><b>28</b><span>городов в обучении, 6 климатических зон</span></div>
<div><b>6 лет</b><span>почасовой погоды, 2018–2023</span></div>
<div><b>5,7 %</b><span>средняя ошибка в дневные часы на проверочном 2023 году, от мощности станции</span></div>
</div></section>

<section><h2>Что важно знать</h2><p class="mute" style="max-width:40em">Результат показывает типичную выработку времени года и не является прогнозом погоды. Модель воспроизводит расчёт PVGIS и не учитывает снег на панелях. Подробности и границы применимости собраны в <a href="docs.html#limits">документации</a>.</p></section>

<footer>@NAME@ — проект об оценке солнечной и ветровой энергии. Данные: NASA POWER, PVGIS, OpenStreetMap.</footer>
</main>
"""

DOCS = """<main><div class="doc">
<aside class="toc"><a href="#start">Быстрый старт</a><a href="#data">Данные</a><a href="#model">Модель</a><a href="#calc">Калькулятор</a><a href="#api">API</a><a href="#limits">Ограничения</a><a href="#run">Запуск</a></aside>
<div>
<h1 style="font-size:clamp(34px,4.5vw,52px)">Документация</h1>

<section id="start"><h2>Быстрый старт</h2><p class="mute">Откройте <a href="map.html">карту</a>, кликните по точке, выберите дату и тип станции. Для расчёта окупаемости перейдите в <a href="calculator.html">калькулятор</a>. Первый запрос к новой точке может занять до минуты, потому что погода загружается из NASA, затем она кэшируется.</p></section>

<section id="data"><h2>Данные</h2>
<ul class="mute"><li>Погода: NASA POWER, почасовые данные 2018–2023 (радиация, температура, ветер на 10 и 50 м, давление).</li>
<li>Цель для солнца: часовая мощность 1 кВт по PVGIS-ERA5 (потери 14 %, оптимальный наклон, юг).</li>
<li>Цель для ветра считается по физике: профиль ветра, плотность воздуха, кривая мощности турбины 2,5 МВт.</li>
<li>28 городов в шести зонах: юг, северо-запад, центр и Поволжье, Урал и Западная Сибирь, Восточная Сибирь, Дальний Восток.</li></ul></section>

<section id="model"><h2>Модель</h2>
<p class="mute">Градиентный бустинг для солнечной станции. Признаки: радиация при реальном и ясном небе, индекс ясности, температура, ветер, высота Солнца, время суток и года, широта. Данные делятся по времени: обучение 2018–2021, подбор параметров 2022, проверка 2023.</p>
<table><tr><th>Зона</th><th>Ошибка в дневные часы, %</th><th>Смещение годовой выработки, %</th></tr>
<tr><td>Юг</td><td>5,3</td><td>+1,4</td></tr><tr><td>Северо-Запад</td><td>5,3</td><td>−1,5</td></tr>
<tr><td>Центр и Поволжье</td><td>5,7</td><td>−0,5</td></tr><tr><td>Урал и Западная Сибирь</td><td>5,9</td><td>−2,5</td></tr>
<tr><td>Восточная Сибирь</td><td>6,3</td><td>−1,3</td></tr><tr><td>Дальний Восток</td><td>6,6</td><td>+1,3</td></tr></table>
<p class="mute">Для климата, которого модель не видела при обучении, ошибка в дневные часы составляет 5,9–8,0 %.</p></section>

<section id="calc"><h2>Калькулятор</h2>
<p class="mute">Из шести лет часовой погоды считается выработка, затем часовая симуляция: нагрузка питается напрямую, излишки уходят в батарею (КПД цикла 0,9, глубина разряда 0,8), недостаток берётся из батареи и сети. Экономика учитывает рост тарифа, деградацию, обслуживание и замену батареи и даёт окупаемость, NPV, IRR и себестоимость энергии. Тарифы и цены оборудования задаёте вы.</p></section>

<section id="api"><h2>API</h2>
<table><tr><th>Запрос</th><th>Назначение</th></tr>
<tr><td><code>GET /predict</code></td><td>суточная выработка: lat, lon, date, type, capacity_kw</td></tr>
<tr><td><code>POST /calc</code></td><td>калькулятор окупаемости</td></tr>
<tr><td><code>GET /locations</code></td><td>28 городов проекта</td></tr>
<tr><td><code>GET /defaults</code></td><td>значения по умолчанию</td></tr></table>
<pre>curl "http://127.0.0.1:8000/predict?lat=55.76&amp;lon=37.62&amp;date=2026-07-01&amp;type=solar"</pre></section>

<section id="limits"><h2>Ограничения</h2>
<ul class="mute"><li>Это типичная выработка времени года, а не прогноз погоды.</li>
<li>Модель воспроизводит PVGIS, а не измерения. Снег на панелях не учитывается.</li>
<li>На востоке страны радиация ERA5 (по ней считается цель) вероятно выше радиации NASA, поэтому значения там могут быть завышены на 10–20 %.</li>
<li>Регион: широта 41–70°, долгота 19–180°. Для точек севернее 69° модели доверять нельзя.</li>
<li>Тарифы и цены в калькуляторе являются допущениями пользователя.</li></ul></section>

<section id="run"><h2>Запуск</h2>
<pre>pip install -r requirements.txt
python -m uvicorn backend.main:app</pre>
<p class="mute">После запуска сервис доступен на http://127.0.0.1:8000.</p></section>
<footer>@NAME@</footer>
</div></div></main>
"""


def nav(active):
    items = [("map.html", "Карта"), ("calculator.html", "Калькулятор"), ("docs.html", "Документация")]
    links = "".join(f'<a href="{h}"{" aria-current=page" if h == active else ""}>{t}</a>' for h, t in items)
    return f'<nav class="site"><a class="brand" href="index.html">{NAME}</a>{links}</nav>'


def write(name, text):
    with open(f"{FD}/{name}", "w", encoding="utf-8") as fh:
        fh.write(text.replace("@NAME@", NAME))
    print("  записано:", name)


def page(title, body, active):
    return HEAD.replace("@T@", title).replace("@NAV@", nav(active)) + body + TAIL


def add_nav(path, active):
    with open(path, encoding="utf-8") as fh:
        t = fh.read()
    if 'class="site"' in t:
        t = re.sub(r'<nav class="site">.*?</nav>', nav(active), t, flags=re.S)
    else:
        t = t.replace("</head>", f"<style>{NAV_CSS}</style>\n</head>", 1).replace("<body>", "<body>\n" + nav(active), 1)
    t = t.replace('<a id="nav" href="calculator.html">Калькулятор станции</a>', "")
    t = re.sub(r"<title>.*?</title>", f"<title>{active_title[active]} · {NAME}</title>", t, count=1)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(t)
    print("  меню добавлено:", os.path.basename(path))


active_title = {"map.html": "Карта", "calculator.html": "Калькулятор"}

# 1. карта: переносим старый index.html (без лендинга) в map.html
idx, mp = f"{FD}/index.html", f"{FD}/map.html"
if not os.path.exists(mp):
    with open(idx, encoding="utf-8") as fh:
        old = fh.read()
    i = old.find('<section class="landing">')
    if i < 0:
        raise SystemExit("Не нашёл старый лендинг в index.html и нет map.html: пришлите это сообщение.")
    j = old.find("</section>", i) + len("</section>")
    shutil.copy(idx, f"{FD}/index.old.html")
    with open(mp, "w", encoding="utf-8") as fh:
        fh.write(old[:i] + old[j:])
    print("  создано: map.html (резерв старой страницы: index.old.html)")
add_nav(mp, "map.html")
add_nav(f"{FD}/calculator.html", "calculator.html")

# 2. общий css, лендинг и документация
os.makedirs(f"{FD}/css", exist_ok=True)
with open(f"{FD}/css/site.css", "w", encoding="utf-8") as fh:
    fh.write(TOKENS + PAGE_CSS + NAV_CSS)
write("index.html", page(f"{NAME}: солнце и ветер России", INDEX, ""))
write("docs.html", page(f"Документация · {NAME}", DOCS, "docs.html"))
print("Готово. Откройте http://127.0.0.1:8000 (сервер перезапускать не нужно).")