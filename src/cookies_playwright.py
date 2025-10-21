import asyncio
from pathlib import Path

from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parents[1] / ".env"


async def main() -> None:
	from playwright.async_api import async_playwright

	load_dotenv(override=True)

	async with async_playwright() as p:
		browser = await p.chromium.launch(headless=False)
		context = await browser.new_context()
		page = await context.new_page()
		await page.goto("https://x.com/login")
		print("Открылось окно браузера. Войдите в X и дождитесь загрузки ленты. Скрипт проверяет cookies до 180 секунд...")

		auth_token = None
		ct0 = None
		for _ in range(180):  # ~3 минуты
			cookies = await context.cookies()
			auth_token = next((c["value"] for c in cookies if c["name"] == "auth_token"), None)
			ct0 = next((c["value"] for c in cookies if c["name"] == "ct0"), None)
			if auth_token and ct0:
				break
			await asyncio.sleep(1)

		if not (auth_token and ct0):
			print("ERROR: Не удалось извлечь auth_token/ct0 за отведённое время. Повторите попытку.")
			await browser.close()
			return

		cookies_line = f'"auth_token={auth_token}; ct0={ct0}"'
		# Обновить/добавить TW_COOKIES в .env
		lines = []
		if ENV_PATH.exists():
			for line in ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
				if not line.strip().startswith("TW_COOKIES="):
					lines.append(line)
		lines.append(f"TW_COOKIES={cookies_line}")
		ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
		print("OK: TW_COOKIES записаны в .env")
		await browser.close()


if __name__ == "__main__":
	asyncio.run(main())
