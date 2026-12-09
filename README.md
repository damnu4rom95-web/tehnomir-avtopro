# Техномир → Avto.pro

Каждый день в 7:00 по Киеву GitHub Actions берёт склад Техномира по API (`/price/getStockPrice`),
добавляет наценку и публикует CSV в ветку `feed`:

https://raw.githubusercontent.com/damnu4rom95-web/tehnomir-avtopro/feed/avtopro.csv

Колонки (разделитель `;`, без заголовка): производитель, код, цена, количество, описание.

Настройки (Settings → Secrets and variables → Actions):
- секрет `TEHNOMIR_TOKEN` — токен API Техномира;
- переменная `MARKUP_PERCENT` — наценка в процентах. Если не задана, берётся 15%.
