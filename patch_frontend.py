"""Правит frontend/index.html и frontend/calculator.html под всю Россию.
Запуск из корня проекта: python patch_frontend.py
Безопасно: делает копию *.bak, можно запускать повторно; если какой-то фрагмент не найден,
файл не меняется, а скрипт печатает, что именно не совпало."""
import os
import shutil

NAMES_OLD = 'novorossiysk:"Новороссийск"};'
NAMES_NEW = ('novorossiysk:"Новороссийск",kaliningrad:"Калининград",spb:"Санкт-Петербург",murmansk:"Мурманск",'
             'arkhangelsk:"Архангельск",moscow:"Москва",voronezh:"Воронеж",kazan:"Казань",samara:"Самара",'
             'ufa:"Уфа",yekaterinburg:"Екатеринбург",tyumen:"Тюмень",omsk:"Омск",novosibirsk:"Новосибирск",'
             'krasnoyarsk:"Красноярск",irkutsk:"Иркутск",chita:"Чита",yakutsk:"Якутск",khabarovsk:"Хабаровск",'
             'vladivostok:"Владивосток",petropavlovsk:"Петропавловск-Камчатский"};')
REGION_OLD = "юг России, широта 43–50°, долгота 33–50°"
REGION_NEW = "Россия, широта 41–70°, долгота 19–180°"
LOADING = "Загружаю погоду NASA для точки. При первом обращении это занимает до минуты."

INDEX = [
    ("title", "<title>Солнце и ветер юга России</title>", "<title>Солнце и ветер России</title>"),
    ("h1", "станция на юге России</h1>", "станция в любой точке России</h1>"),
    ("источники",
     "Мощность солнечных панелей из PVGIS. Период 2018–2023 годов, восемь точек от Крыма до Астрахани.</p>",
     "Мощность солнечных панелей из PVGIS-ERA5. Период 2018–2023 годов. Обучение на 28 городах от Калининграда "
     "до Камчатки, а для любой другой точки погода загружается из NASA по запросу.</p>"),
    ("метрики",
     "Регрессионные модели, от линейной до градиентного бустинга, связывают погоду с выработкой. Для солнечной "
     "станции R² на проверочном годе равен 0,89, а на точках, которых модель не видела, составляет 0,87–0,92.</p>",
     "Модель градиентного бустинга связывает погоду, время суток и широту с выработкой солнечной станции. На "
     "проверочном 2023 годе средняя ошибка в дневные часы составляет 5,3–6,7 % от мощности станции в зонах, "
     "входивших в обучение, и 5,9–8,0 % в климатических зонах, которых модель не видела. Ветровая выработка "
     "считается по физике: профиль ветра и кривая мощности турбины.</p>"),
    ("оговорка", "типовой турбины 2,5 МВт.</p>",
     "типовой турбины 2,5 МВт. Снег на панелях не учитывается, поэтому зимой в северных и сибирских районах "
     "реальная выработка может быть ниже.</p>"),
    ("ссылка", '<a href="#calc">Перейти к калькулятору окупаемости</a>',
     '<a href="calculator.html">Перейти к калькулятору окупаемости</a>'),
    ("названия", NAMES_OLD, NAMES_NEW),
    ("карта", ".setView([46.4,41.2],6);", ".setView([62,95],3);"),
    ("регион", REGION_OLD, REGION_NEW),
    ("503", 'if(!r.ok) throw new Error("Запрос не принят. Проверьте дату и мощность.");',
     'if(r.status===503) throw new Error(d.detail);\n    if(!r.ok) throw new Error("Запрос не принят. Проверьте дату и мощность.");'),
    ("загрузка", '$("result").classList.add("stale");',
     f'$("result").hidden=false;$("range").textContent="{LOADING}";$("result").classList.add("stale");'),
]
CALC = [
    ("названия", NAMES_OLD, NAMES_NEW),
    ("карта", ".setView([46.4,41.2],5);", ".setView([62,95],2);"),
    ("регион", REGION_OLD, REGION_NEW),
    ("загрузка", 'const my=++tk;$("out").classList.add("stale");',
     'const my=++tk;$("out").classList.add("stale");'
     f'if($("out").hidden){{$("empty").hidden=false;$("err").hidden=true;$("empty").textContent="{LOADING}";}}'),
]


def cut(text, start, end, include_end):
    """Вырезает фрагмент от start до end. Возвращает (текст, вырезано_ли)."""
    i = text.find(start)
    if i < 0:
        return text, False
    j = text.find(end, i)
    if j < 0:
        raise ValueError(f"не найден конец фрагмента после {start!r}")
    return text[:i] + text[j + (len(end) if include_end else 0):], True


def patch(path, steps, cuts=()):
    print(path)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    bad = []
    for name, start, end, inc in cuts:                  # устаревший встроенный калькулятор
        text, done = cut(text, start, end, inc)
        print(f"  {'удалено' if done else 'уже удалено'}: {name}")
    for name, old, new in steps:
        if new in text:
            print(f"  уже применено: {name}")
        elif old in text:
            text = text.replace(old, new)
            print(f"  применено: {name}")
        else:
            bad.append(name)
    if bad:
        print(f"  НЕ НАЙДЕНО: {', '.join(bad)}. Файл не изменён, пришлите это сообщение.")
        return
    if not os.path.exists(path + ".bak"):
        shutil.copy(path, path + ".bak")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


patch("frontend/index.html", INDEX, cuts=[
    ("секция калькулятора в index.html", '<section id="calc">', "</section>", True),
    ("скрипт калькулятора в index.html", "/* ---------- calculator ---------- */", "</script>", False),
])
patch("frontend/calculator.html", CALC)