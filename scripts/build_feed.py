"""Скачивает склад Техномира по API и пишет CSV для автообновления Avto.pro."""
import csv
import json
import os
import sys
import urllib.request

API = "https://api.tehnomir.com.ua"
TOKEN = os.environ["TEHNOMIR_TOKEN"]
MARKUP = float(os.environ.get("MARKUP_PERCENT") or 0)
OUT = sys.argv[1] if len(sys.argv) > 1 else "out/avtopro.csv"

# Бренды, которые у Техномира называются иначе, чем в каталоге Автопро.
# Дополняйте по ошибкам первой ручной загрузки.
BRAND_MAP = {
    # "НАЗВАНИЕ У ТЕХНОМИРА": "НАЗВАНИЕ В КАТАЛОГЕ АВТОПРО",
}


def call(method):
    body = json.dumps({"apiToken": TOKEN}).encode()
    req = urllib.request.Request(
        API + method,
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        data = json.load(r)
    if not data.get("success"):
        sys.exit(f"Ошибка API {method}: {str(data)[:500]}")
    return data["data"]


def main():
    items = call("/price/getStockPrice")
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    written = 0
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        # Без строки заголовков: Автопро просит убрать из прайса всё, кроме данных.
        for it in items:
            qty = int(it.get("quantity") or 0)
            price = float(it.get("priceForRemote") or it.get("price") or 0)
            if qty <= 0 or price <= 0:
                continue
            brand = (it.get("brand") or "").strip()
            brand = BRAND_MAP.get(brand.upper(), brand)
            code = (it.get("code") or "").strip()
            desc = (it.get("descriptionRus") or "").strip()
            w.writerow([brand, code, f"{price * (1 + MARKUP / 100):.2f}", qty, desc])
            written += 1
    print(f"Позиций в API: {len(items)}, записано в {OUT}: {written}")
    if written == 0:
        sys.exit("Прайс пустой, публиковать нечего")


if __name__ == "__main__":
    main()
