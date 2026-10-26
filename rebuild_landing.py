"""Пересобирает структуру frontend/index.html: меню, верх страницы, как это работает, документация.
Ваши стили и код карты не трогаются. Запуск из корня проекта: python rebuild_landing.py
Заодно ставит название «Широта» в меню и заголовки страниц. Копия исходного файла сохраняется в index.html.before_landing (один раз). Скрипт можно запускать повторно."""
import os
import shutil

PATH = "frontend/index.html"

CSS = """
html{scroll-padding-top:60px}
#menu{position:fixed;top:0;left:0;right:0;z-index:999;display:flex;gap:26px;align-items:center;padding:14px 150px 14px 8vw;background:var(--paper);border-bottom:1px solid var(--rule);font-size:14px;overflow-x:auto;white-space:nowrap}
#menu b{font:italic 400 19px var(--serif);margin-right:auto}
#menu a{color:var(--mute);text-decoration:none}#menu a:hover{color:var(--ink)}
.landing{padding-top:16vh}
.lead{font-size:18px;color:var(--mute);max-width:36em;margin:0}
.cta{display:flex;gap:40px;flex-wrap:wrap}
.sec{padding:11vh 8vw 8vh;border-top:1px solid var(--rule)}
.sec>h2{font:300 clamp(30px,4vw,44px)/1.1 var(--serif);letter-spacing:-.015em;margin:0 0 26px}
.sec>h3{font:italic 400 21px/1.3 var(--serif);margin:38px 0 8px}
.sec p,.sec li{color:var(--mute);max-width:46em;font-size:15.5px}
.sec li{margin:4px 0}
.sec code,.sec pre{font:13px/1.5 ui-monospace,Consolas,monospace}
.sec code{background:var(--band);padding:1px 5px}
.sec pre{background:var(--band);padding:14px 18px;overflow-x:auto;max-width:46em;margin:10px 0}
.sec pre code{background:none;padding:0}
.sec table{border-collapse:collapse;width:100%;max-width:52em;font-size:14.5px}
.sec th,.sec td{text-align:left;vertical-align:top;padding:7px 14px 7px 0;border-bottom:1px solid var(--rule)}
.sec th{font-weight:400;color:var(--mute);font-size:13px}
.sec details{border-bottom:1px solid var(--rule);padding:10px 0;max-width:46em}
.sec summary{cursor:pointer;font-size:16px}
.step{font:italic 400 15px var(--serif);color:var(--accent)}
.mark{display:block;font:italic 400 18px var(--serif);color:var(--accent);margin-bottom:18px}
.figs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:32px;max-width:1100px}
.figs b{display:block;font:300 clamp(34px,4.6vw,60px)/1 var(--serif);letter-spacing:-.02em;margin-bottom:6px}
.figs span{color:var(--mute);font-size:14px;display:block;max-width:15em}
@media(max-width:860px){.figs{grid-template-columns:repeat(2,minmax(0,1fr));gap:24px}}
@media(min-width:861px){#app{height:calc(100vh - 56px);min-height:520px}}
@media(max-width:860px){#menu{padding:12px 150px 12px 22px;gap:18px}#menu b{display:none}.sec{padding:60px 22px}}
"""

TOP = """
<nav id="menu" aria-label="Разделы">
  <b>Широта</b>
  <a href="#idea">Идея</a>
  <a href="#how">Как пользоваться</a>
  <a href="#app">Расчёт на карте</a>
  <a href="calculator.html">Калькулятор</a>
  <a href="#check">Проверка</a>
  <a href="#docs">Документация</a>
</nav>
<button id="theme" type="button"></button>

<section class="landing" id="top">
  <div>
    <span class="mark">Широта · проект об энергии солнца и ветра</span>
    <h1>Сколько энергии даст станция именно в вашей точке России</h1>
    <p class="lead">Выработка зависит от места: по данным PVGIS киловатт солнечных панелей даёт около 720 кВт·ч в год в Мурманске и около 1400 в Симферополе и Новороссийске. «Широта» считает это для любой точки страны и честно показывает, насколько можно доверять цифре.</p>
  </div>
  <div class="figs">
    <div><b>28</b><span>городов, на которых обучена модель</span></div>
    <div><b>6</b><span>лет почасовой погоды</span></div>
    <div><b>5,7 %</b><span>средняя ошибка в дневные часы на проверочном году</span></div>
    <div><b>41–70°</b><span>широты, где работает расчёт</span></div>
  </div>
  <div class="cta">
    <a class="go" href="#app">Рассчитать выработку</a>
    <a class="go" href="calculator.html">Калькулятор окупаемости</a>
  </div>
</section>

<section class="sec" id="idea">
  <h2>Идея</h2>
  <p>Решение о солнечных панелях или ветрогенераторе часто принимают по одной цифре: «столько-то киловатт-часов в год». Но выработка зависит от точки, от сезона и от погоды конкретных лет, а усреднённая по стране цифра почти никому не подходит.</p>
  <p>«Широта» отвечает на три вопроса, по порядку:</p>
  <div class="cols">
    <div><span class="step">Вопрос 1</span><h2>Сколько даст станция здесь?</h2>
      <p>Типичная выработка по часам для любой точки России на любую дату.</p></div>
    <div><span class="step">Вопрос 2</span><h2>Можно ли верить цифре?</h2>
      <p>Рядом с числом всегда есть разброс между годами, а границы метода описаны открыто.</p></div>
    <div><span class="step">Вопрос 3</span><h2>Окупится ли это у меня?</h2>
      <p>Калькулятор учитывает вашу нагрузку, батарею, тариф и цены, а не среднюю семью.</p></div>
  </div>
  <h3>Принципы</h3>
  <div class="cols">
    <div><h2>Не одна цифра, а диапазон</h2>
      <p>Каждый результат показан со средним и разбросом погоды за шесть лет (10–90 процентиль).</p></div>
    <div><h2>Проверка на незнакомом</h2>
      <p>Модель проверена на климатических зонах, которых не видела при обучении, а не только на знакомых.</p></div>
    <div><h2>Границы названы</h2>
      <p>Снег, возможное завышение на востоке и предельные широты описаны в документации, а не спрятаны.</p></div>
  </div>
</section>

<section class="sec" id="how">
  <h2>Как пользоваться</h2>
  <div class="cols">
    <div><span class="step">Шаг 1</span><h2>Выберите место</h2>
      <p>Кликните на карте, введите город или координаты. Работает на всей территории страны: широта 41–70°, долгота 19–180°.</p></div>
    <div><span class="step">Шаг 2</span><h2>Задайте станцию</h2>
      <p>Выберите солнечную или ветровую, дату и мощность. Для окупаемости откройте калькулятор: нагрузка, тип системы, тариф и цены оборудования.</p></div>
    <div><span class="step">Шаг 3</span><h2>Прочитайте результат</h2>
      <p>Число на экране — типичная выработка для этого времени года. Закрашенная полоса показывает разброс погоды. Это не прогноз погоды.</p></div>
  </div>
</section>
"""

PROOF = """
<section class="sec" id="check">
  <h2>Проверка</h2>
  <p>Модель обучена на данных 2018–2021 годов и проверена на 2023 годе, который не использовался при выборе параметров. Ошибка — средняя абсолютная, в процентах от мощности станции, по дневным часам. Сравнение идёт с расчётом PVGIS, а не с измерениями на станциях.</p>
  <table>
    <tr><th>Зона</th><th>Дневная ошибка, %</th><th>Смещение годовой выработки, %</th></tr>
    <tr><td>Юг</td><td>5,25</td><td>+1,4</td></tr>
    <tr><td>Центр и Поволжье</td><td>5,71</td><td>−0,5</td></tr>
    <tr><td>Северо-Запад</td><td>5,28</td><td>−1,5</td></tr>
    <tr><td>Урал и Западная Сибирь</td><td>5,87</td><td>−2,5</td></tr>
    <tr><td>Восточная Сибирь</td><td>6,26</td><td>−1,3</td></tr>
    <tr><td>Дальний Восток</td><td>6,57</td><td>+1,3</td></tr>
  </table>
  <h3>Зачем 28 городов, а не юг</h3>
  <p>Модель, обученная только на юге, ошибается в Восточной Сибири на 5,4 % (по всем часам суток), а обученная на всей стране — на 3,5 %. Если же зона целиком скрыта от обучения, ошибка в дневные часы составляет 5,9–8,0 %, то есть модель переносится на незнакомый климат, но хуже, чем на знакомый.</p>
  <h3>Чего пока нет</h3>
  <ul>
    <li>Сравнения с измерениями реальных станций.</li>
    <li>Учёта снега на панелях зимой.</li>
    <li>Прямой проверки расхождения радиации ERA5 и NASA на востоке страны.</li>
    <li>Других моделей ветрогенераторов: считается типовая турбина 2,5 МВт.</li>
  </ul>
</section>
"""

DOCS = PROOF + """
<section class="sec" id="docs">
  <h2>Документация</h2>

  <h3>Данные и модель</h3>
  <p>Погода берётся из NASA POWER: почасовые данные за 2018–2023 годы (радиация, температура, ветер, давление). Эталон выработки солнечной станции — PVGIS-ERA5 для системы 1 кВт пик: потери 14 %, оптимальный наклон, ориентация на юг.</p>
  <p>Солнечную выработку предсказывает модель градиентного бустинга по погоде, положению Солнца, времени и широте. На проверочном 2023 годе средняя ошибка в дневные часы составляет 5,7 % от мощности станции (по зонам 5,3–6,6 %), смещение годовой выработки −0,2 %. Для климата, которого модель не видела при обучении, ошибка 5,9–8,0 %.</p>
  <p>Ветер считается по физике: профиль скорости по данным на 10 и 50 м, поправка на плотность воздуха и кривая мощности типовой турбины 2,5 МВт.</p>
  <p>Суточный результат — метод климатических аналогов: берётся тот же день года и три дня до и после за каждый из шести лет, затем считаются среднее и разброс.</p>

  <h3>Ограничения</h3>
  <ul>
    <li>Это оценка для предварительного обоснования, а не проект и не прогноз погоды.</li>
    <li>Эталон — расчёт PVGIS, а не измерения. Снег на панелях не учитывается, поэтому зимой в северных и сибирских районах реальная выработка может быть ниже.</li>
    <li>На востоке страны радиация ERA5 (по ней считается эталон), вероятно, выше радиации NASA, и значения там могут быть завышены на 10–20 %. Это не доказано.</li>
    <li>Севернее 70° с. ш. и на Чукотке восточнее 180° расчёт недоступен.</li>
    <li>Цены оборудования и тарифы в калькуляторе — допущения. Замените их своими.</li>
    <li>Первый запрос к новой точке занимает до минуты, потому что погода загружается из NASA. Дальше расчёт для неё мгновенный.</li>
  </ul>

  <h3>API</h3>
  <table>
    <tr><th>Запрос</th><th>Назначение</th></tr>
    <tr><td><code>GET /predict</code></td><td>Суточная выработка по часам со средним, 10-м и 90-м процентилями. Параметры: <code>lat</code>, <code>lon</code>, <code>date</code>, <code>type</code> (<code>solar</code> или <code>wind</code>), <code>capacity_kw</code>.</td></tr>
    <tr><td><code>POST /calc</code></td><td>Расчёт калькулятора. Тело: <code>lat</code>, <code>lon</code>, <code>system</code>, <code>appliances</code>, <code>economics</code>.</td></tr>
    <tr><td><code>GET /locations</code></td><td>28 городов проекта.</td></tr>
    <tr><td><code>GET /defaults</code></td><td>Значения калькулятора по умолчанию.</td></tr>
    <tr><td><code>GET /health</code></td><td>Состояние сервиса.</td></tr>
  </table>
  <p>Ошибки: 400 — точка вне региона, 422 — неверные данные, 503 — NASA недоступен. Полная интерактивная схема открывается по адресу <code>/docs</code>.</p>
  <pre><code>/predict?lat=55.76&amp;lon=37.62&amp;date=2026-07-01&amp;type=solar&amp;capacity_kw=3</code></pre>

  <h3>Запуск у себя</h3>
  <pre><code>pip install -r requirements.txt
python -m uvicorn backend.main:app</code></pre>
  <p>Затем откройте http://127.0.0.1:8000. Нужны папка <code>data/</code> с данными городов и файл модели <code>data/solar_gb_v2.joblib</code>. Чтобы пересобрать их: <code>python download_era5.py</code>, затем <code>python train_final.py --lat</code>.</p>

  <h3>Вопросы</h3>
  <details><summary>Чем это отличается от прогноза погоды?</summary>
    <p>Результат показывает типичную выработку для этого времени года по данным прошлых лет. На конкретный день он не рассчитан.</p></details>
  <details><summary>Что значит закрашенная полоса на графике?</summary>
    <p>Разброс погоды между годами: от 10-го до 90-го процентиля. Это не ошибка модели.</p></details>
  <details><summary>Почему первый расчёт для новой точки долгий?</summary>
    <p>Для точки вне 28 городов проекта сервис загружает из NASA шесть лет почасовой погоды и сохраняет её на диске. Повторные запросы к этой точке мгновенные.</p></details>

  <h3>Источники</h3>
  <p>Погода: NASA POWER. Эталон выработки: PVGIS (Еврокомиссия), база ERA5. Карта: участники OpenStreetMap. Подробное описание — в <a href="poyasnitelnaya_zapiska.pdf">пояснительной записке (PDF)</a>.</p>
</section>
"""


def swap(text, start, end, new, tag):
    """Заменяет текст между start и end на new, обрамляя маркерами tag (повторный запуск обновляет блок)."""
    a, b = f"<!--{tag}-->", f"<!--/{tag}-->"
    if a in text:
        i, j = text.index(a), text.index(b) + len(b)
        return text[:i] + a + new + b + text[j:]
    i = text.index(start) + (len(start) if start == "<body>" else 0)
    j = text.index(end, i) + (len(end) if end == "</main>" else 0)
    block = a + new + b
    return text[:i] + block + text[j:] if start == "<body>" else text[:j] + "\n" + block + text[j:]


with open(PATH, encoding="utf-8") as fh:
    html = fh.read()
if not os.path.exists(PATH + ".before_landing"):
    shutil.copy(PATH, PATH + ".before_landing")

for need in ("<body>", '<main id="app">', "</main>", "</style>"):
    if need not in html:
        raise SystemExit(f"В index.html не найден фрагмент {need!r}. Файл не изменён.")

html = swap(html, "<body>", '<main id="app">', TOP, "landing-top")
html = swap(html, "</main>", "</main>", DOCS, "landing-docs")
ca, cb = "/*landing-extra*/", "/*/landing-extra*/"
if ca in html:
    i, j = html.index(ca), html.index(cb) + len(cb)
    html = html[:i] + ca + CSS + cb + html[j:]
else:
    html = html.replace("</style>", ca + CSS + cb + "\n</style>", 1)

for old_t in ("<title>Солнце и ветер юга России</title>", "<title>Солнце и ветер России</title>"):
    html = html.replace(old_t, "<title>Широта: солнце и ветер России</title>")

with open(PATH, "w", encoding="utf-8") as fh:
    fh.write(html)

CALC = "frontend/calculator.html"
if os.path.exists(CALC):
    with open(CALC, encoding="utf-8") as fh:
        ctext = fh.read()
    with open(CALC, "w", encoding="utf-8") as fh:
        fh.write(ctext.replace("<title>Калькулятор станции</title>", "<title>Калькулятор: Широта</title>"))
print("Готово: меню, верх страницы, «Как это работает» и документация обновлены.")