# Юг России: исходные 8 точек проекта (старые скрипты используют именно этот словарь)
LOCATIONS = {
    "krasnodar":    (45.04, 38.98),
    "rostov":       (47.23, 39.72),
    "stavropol":    (45.04, 41.97),
    "volgograd":    (48.71, 44.51),
    "astrakhan":    (46.35, 48.04),
    "elista":       (46.31, 44.27),
    "simferopol":   (44.95, 34.10),
    "novorossiysk": (44.72, 37.77),
}

# Новые точки: север, центр, Урал, Сибирь, Дальний Восток
NEW_LOCATIONS = {
    "kaliningrad":    (54.71, 20.51),
    "spb":            (59.94, 30.31),
    "murmansk":       (68.97, 33.07),
    "arkhangelsk":    (64.54, 40.54),
    "moscow":         (55.76, 37.62),
    "voronezh":       (51.67, 39.18),
    "kazan":          (55.79, 49.12),
    "samara":         (53.20, 50.15),
    "ufa":            (54.74, 55.97),
    "yekaterinburg":  (56.84, 60.65),
    "tyumen":         (57.15, 65.53),
    "omsk":           (54.99, 73.37),
    "novosibirsk":    (55.03, 82.92),
    "krasnoyarsk":    (56.01, 92.85),
    "irkutsk":        (52.29, 104.30),
    "chita":          (52.03, 113.50),
    "yakutsk":        (62.03, 129.73),
    "khabarovsk":     (48.48, 135.08),
    "vladivostok":    (43.12, 131.89),
    "petropavlovsk":  (53.04, 158.65),   # Петропавловск-Камчатский
}

ALL = {**LOCATIONS, **NEW_LOCATIONS}

# Зоны для проверки "модель на незнакомом климате"
_zones = {
    "south":        list(LOCATIONS),
    "northwest":    ["kaliningrad", "spb", "murmansk", "arkhangelsk"],
    "center_volga": ["moscow", "voronezh", "kazan", "samara", "ufa"],
    "urals_w_sib":  ["yekaterinburg", "tyumen", "omsk", "novosibirsk"],
    "east_sib":     ["krasnoyarsk", "irkutsk", "chita", "yakutsk"],
    "far_east":     ["khabarovsk", "vladivostok", "petropavlovsk"],
}
ZONE = {name: z for z, names in _zones.items() for name in names}