
import os
import shutil

OLD = 'L.control.zoom({position:"bottomright"}).addTo(map);'
NEW = OLD + "\nmap.attributionControl.setPrefix(false);"

for path in ("frontend/index.html", "frontend/calculator.html"):
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    if "setPrefix(false)" in text:
        print(f"{path}: уже применено")
    elif OLD in text:
        if not os.path.exists(path + ".before_map"):
            shutil.copy(path, path + ".before_map")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text.replace(OLD, NEW, 1))
        print(f"{path}: готово")
    else:
        print(f"{path}: НЕ НАЙДЕНО место для правки, файл не изменён. Пришлите строку с L.map(...)")