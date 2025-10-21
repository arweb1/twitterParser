import os
from pathlib import Path
from typing import Optional

import browser_cookie3

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"


def _get_cookie_from_jar(jar, name: str) -> Optional[str]:
	for c in jar:
		if c.name == name:
			return c.value
	return None


def extract_auth_cookies() -> Optional[str]:
	"""Пробует вытащить auth_token и ct0 из браузеров и вернуть строку COOKIES."""
	jars = []
	# Порядок: Chrome, Edge, Firefox
	try:
		jars.append(browser_cookie3.chrome(domain_name="x.com"))
	except Exception:
		pass
	try:
		jars.append(browser_cookie3.edge(domain_name="x.com"))
	except Exception:
		pass
	try:
		jars.append(browser_cookie3.firefox(domain_name="x.com"))
	except Exception:
		pass

	# Также попробуем twitter.com (на случай старого домена)
	try:
		jars.append(browser_cookie3.chrome(domain_name="twitter.com"))
	except Exception:
		pass
	try:
		jars.append(browser_cookie3.edge(domain_name="twitter.com"))
	except Exception:
		pass
	try:
		jars.append(browser_cookie3.firefox(domain_name="twitter.com"))
	except Exception:
		pass

	auth_token = None
	ct0 = None
	for jar in jars:
		if not jar:
			continue
		if not auth_token:
			auth_token = _get_cookie_from_jar(jar, "auth_token")
		if not ct0:
			ct0 = _get_cookie_from_jar(jar, "ct0")
		if auth_token and ct0:
			break

	if not (auth_token and ct0):
		return None
	return f"auth_token={auth_token}; ct0={ct0}"


def write_cookies_to_env(cookies_line: str) -> None:
	lines = []
	if ENV_PATH.exists():
		content = ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines()
		# Удалим существующие строки COOKIES=
		for line in content:
			if not line.strip().startswith("COOKIES="):
				lines.append(line)
	# Добавим новую строку
	lines.append(f'COOKIES="{cookies_line}"')
	ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
	cookies = extract_auth_cookies()
	if not cookies:
		print("ERROR: Не удалось извлечь cookies. Откройте x.com в браузере и войдите в аккаунт.")
		raise SystemExit(1)
	write_cookies_to_env(cookies)
	print("OK: COOKIES записаны в .env")


if __name__ == "__main__":
	main()
