Twitter replies scraper (без официального API)

Установка:
1) python -m venv .venv
2) .venv\Scripts\python.exe -m ensurepip --upgrade
3) .venv\Scripts\python.exe -m pip install --upgrade pip
4) .venv\Scripts\pip.exe install -r requirements.txt

Запуск:
.venv\Scripts\python.exe -m src.cli collect https://x.com/<user>/status/<tweet_id> --out replies.txt

Опции:
--limit N   ограничить число реплаев (для теста)
--out PATH  сохранить ники в файл

Примечания:
- Используется snscrape: публичный поиск conversation_id:<id> is:reply
- Можно настроить прокси через .env (HTTP_PROXY / HTTPS_PROXY)
- Уважайте лимиты и условия X (Twitter).
[Дополнение] Авторизация через twscrape:
1) Заполните .env (USERNAME, PASSWORD, EMAIL/EMAIL_PASSWORD при необходимости, TOTP_SECRET если есть 2FA)
2) .venv\Scripts\python.exe -m src.add_account
3) После успешного входа повторите сбор:
   .venv\Scripts\python.exe -m src.cli "https://x.com/<user>/status/<tweet_id>" --out replies.txt

Примечание: twscrape хранит сессию в twscrape.db и использует пул аккаунтов.
