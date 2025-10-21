import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress

from .twitter import extract_tweet_id_from_url, get_reply_usernames_any


console = Console()


# Windows: установить совместимую политику событийного цикла
try:
	import asyncio
	if sys.platform.startswith("win"):
		asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
except Exception:
	pass


def collect(
	url: str = typer.Argument(..., help="URL твита, под которым нужно собрать комментаторов"),
	limit: Optional[int] = typer.Option(None, help="Ограничить число собранных реплаев (для теста)"),
	out: Optional[Path] = typer.Option(None, help="Путь к файлу для сохранения никнеймов (.txt)"),
	auth_token: Optional[str] = typer.Option(None, help="auth_token из cookies X (если есть)"),
	ct0: Optional[str] = typer.Option(None, help="ct0 из cookies X (желательно вместе с auth_token)"),
	proxy: Optional[str] = typer.Option(None, help="HTTP(S) прокси, например http://user:pass@host:port"),
	verbose: bool = typer.Option(False, help="Подробное логирование прогресса"),
	timeout_seconds: Optional[int] = typer.Option(60, help="Таймаут на сбор, сек"),
):
	"""Собрать ники всех, кто оставил комментарий (reply) под твитом."""
	tweet_id = extract_tweet_id_from_url(url)
	if not tweet_id:
		console.print("[red]Не удалось извлечь tweet_id из URL[/red]")
		typer.Exit(code=1)

	console.print(f"[bold]Ищу реплаи для tweet_id[/bold]: {tweet_id}")

	status_msg = ""
	count = 0

	def on_status(msg: str):
		nonlocal status_msg
		status_msg = msg
		if verbose:
			console.print(f"[blue]{msg}[/blue]")

	def on_progress(n: int):
		nonlocal count
		count = n
		if verbose and n % 5 == 0:
			console.print(f"[green]Найдено: {n}[/green]")

	usernames = get_reply_usernames_any(
		tweet_id,
		limit=limit,
		auth_token=auth_token,
		ct0=ct0,
		proxy=proxy,
		on_status=on_status,
		on_progress=on_progress,
		timeout_seconds=timeout_seconds,
	)

	if not usernames:
		console.print("[yellow]Ничего не найдено[/yellow]")
		return

	table = Table(title=f"Найдено никнеймов: {len(usernames)}")
	table.add_column("username", style="cyan")
	for name in sorted(usernames, key=str.lower):
		table.add_row(name)
	console.print(table)

	if out:
		out.parent.mkdir(parents=True, exist_ok=True)
		out.write_text("\n".join(sorted(usernames, key=str.lower)), encoding="utf-8")
		console.print(f"[green]Сохранено в[/green] {out}")


if __name__ == "__main__":
	# Поддержка обоих вариантов запуска: с подкомандой `collect` и без неё
	if len(sys.argv) > 1 and sys.argv[1] == "collect":
		sys.argv.pop(1)
	typer.run(collect)
