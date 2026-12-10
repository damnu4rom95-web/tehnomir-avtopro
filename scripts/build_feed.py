"""Скачивает склад Техномира по API и пишет CSV для автообновления Avto.pro."""
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.request

API = "https://api.tehnomir.com.ua"
TOKEN = os.environ.get("TEHNOMIR_TOKEN", "").strip()
MARKUP = float(os.environ.get("MARKUP_PERCENT") or 0)
# Позиции дешевле этой суммы (итоговая цена в прайсе, с наценкой) не выгружаем.
MIN_PRICE = float(os.environ.get("MIN_PRICE") or 0)
OUT = sys.argv[1] if len(sys.argv) > 1 else "out/avtopro.csv"

# Бренды, которые у Техномира называются иначе, чем в каталоге Автопро.
# Дополняйте по ошибкам первой ручной загрузки.
BRAND_MAP = {
    # "НАЗВАНИЕ У ТЕХНОМИРА": "НАЗВАНИЕ В КАТАЛОГЕ АВТОПРО",
}


# Бренды, которые Автопро считает одним производителем (по ним он находит дубликаты).
# Первый в группе — основной. Дополняйте, если Автопро снова покажет дубликаты.
BRAND_GROUPS = [
    ["HYUNDAI", "KIA", "MOBIS", "GENESIS"],
    ["VAG", "VW", "VOLKSWAGEN", "AUDI", "SKODA", "SEAT"],
    ["CHRYSLER", "MOPAR PARTS", "MOPAR", "DODGE", "JEEP"],
    ["TOYOTA", "LEXUS"],
    ["HONDA", "ACURA"],
    ["NISSAN", "INFINITI"],
    ["KNECHT", "MAHLE"],
    ["CONTINENTAL", "CONTITECH"],
    ["AC_DELCO", "GENERAL MOTORS", "GM"],
    ["HI-Q", "SANGSIN"],
    ["NTN", "SNR"],
]


def norm(s):
    """Как Автопро сравнивает бренд и код: без регистра, пробелов, дефисов и точек."""
    return re.sub(r"[^0-9A-ZА-ЯЁІЇЄ]", "", s.upper())


SYNONYMS = {norm(b): norm(g[0]) for g in BRAND_GROUPS for b in g}


def dup_key(brand, code):
    b = norm(brand)
    return SYNONYMS.get(b, b), norm(code)


def call(method, **params):
    body = json.dumps({"apiToken": TOKEN, **params}).encode()
    req = urllib.request.Request(
        API + method,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "Mozilla/5.0 (compatible; tehnomir-avtopro-feed/1.0)",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")[:800]
        sys.exit(f"Ошибка API {method}: HTTP {e.code}. Ответ сервера: {text}")
    if not data.get("success"):
        sys.exit(f"Ошибка API {method}: {str(data)[:500]}")
    return data["data"]


def main():
    if not TOKEN:
        sys.exit("Секрет TEHNOMIR_TOKEN пустой или не задан")
    print(f"Токен задан, длина {len(TOKEN)} символов")
    call("/test/connect", string="ok")
    print("Проверка соединения /test/connect прошла")
    try:
        items = call("/price/getStockPrice")
    except SystemExit as e:
        print(e)
        print("Проверяю, доступны ли файлы прайсов /price/priceFile:")
        for store in call("/price/priceFile"):
            print("  склад", store.get("store"), [i.get("format") for i in store.get("items", [])])
        raise
    # Одна позиция может прийти несколько раз (разные написания бренда, синонимы).
    # Оставляем строку с самой низкой ценой, при равной цене — с большим остатком.
    best = {}
    candidates = 0
    cheap = 0
    for it in items:
        qty = int(it.get("quantity") or 0)
        price = float(it.get("priceForRemote") or it.get("price") or 0)
        if qty <= 0 or price <= 0:
            continue
        price = round(price * (1 + MARKUP / 100), 2)
        if price < MIN_PRICE:
            cheap += 1
            continue
        candidates += 1
        brand = (it.get("brand") or "").strip()
        brand = BRAND_MAP.get(brand.upper(), brand)
        code = (it.get("code") or "").strip()
        desc = (it.get("descriptionRus") or "").strip()
        k = dup_key(brand, code)
        if k not in best or (price, -qty) < (best[k][2], -best[k][3]):
            best[k] = (brand, code, price, qty, desc)
    print(f"Убрано дешевле {MIN_PRICE:g}: {cheap}")
    print(f"Убрано дубликатов: {candidates - len(best)}")
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    written = 0
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        # Без строки заголовков: Автопро просит убрать из прайса всё, кроме данных.
        for brand, code, price, qty, desc in best.values():
            w.writerow([brand, code, f"{price:.2f}", qty, desc])
            written += 1
    from collections import Counter
    print("Валюты в API:", dict(Counter(it.get("currency") for it in items)))
    print(f"Позиций в API: {len(items)}, записано в {OUT}: {written}")
    if written == 0:
        sys.exit("Прайс пустой, публиковать нечего")


if __name__ == "__main__":
    main()
