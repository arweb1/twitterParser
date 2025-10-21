import os
import asyncio
from typing import Optional

from dotenv import load_dotenv
from twscrape import API


async def main() -> None:
	# Перезаписывать системные переменные значениями из .env
	load_dotenv(override=True)
	tw_username = os.getenv("TW_USERNAME")
	tw_password = os.getenv("TW_PASSWORD")
	tw_email = os.getenv("TW_EMAIL") or ""
	tw_email_password = os.getenv("TW_EMAIL_PASSWORD") or ""
	tw_cookies = os.getenv("TW_COOKIES") or None  # строка вида: auth_token=...; ct0=...
	tw_proxy = os.getenv("TW_PROXY") or None      # например: http://user:pass@host:port
	tw_totp_secret: Optional[str] = os.getenv("TW_TOTP_SECRET")

	if not tw_username or not tw_password:
		raise SystemExit("TW_USERNAME и TW_PASSWORD обязательны для добавления аккаунта")

	# mfa_code генерируем только при наличии секрета
	mfa_code: Optional[str] = None
	if tw_totp_secret:
		try:
			import pyotp
			mfa_code = pyotp.TOTP(tw_totp_secret).now()
		except Exception:
			mfa_code = None

	api = API()
	# add_account сигнатура: (username, password, email, email_password, user_agent=None, proxy=None, cookies=None, mfa_code=None)
	await api.pool.add_account(tw_username, tw_password, tw_email, tw_email_password, proxy=tw_proxy, cookies=tw_cookies, mfa_code=mfa_code)
	# Попытка логина: если есть валидные cookies (ct0), аккаунт уже будет active и логин не обязателен
	await api.pool.login_all([tw_username])
	print("OK: аккаунт добавлен, выполнен вход (если требовалось)")


if __name__ == "__main__":
	asyncio.run(main())
