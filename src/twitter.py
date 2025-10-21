import re
import time
from typing import Iterable, Set, Optional, Callable

from snscrape.modules import twitter as sntwitter


TWEET_URL_RE = re.compile(r"https?://(?:www\.)?(?:twitter|x)\.com/[^/]+/status/(?P<id>\d+)")


def extract_tweet_id_from_url(url: str) -> Optional[str]:
	match = TWEET_URL_RE.search(url)
	if not match:
		return None
	return match.group("id")


def _get_reply_usernames_snscrape(
	tweet_id: str,
	limit: Optional[int],
	on_status: Optional[Callable[[str], None]],
	on_progress: Optional[Callable[[int], None]],
	timeout_seconds: Optional[int],
) -> Set[str]:
	if on_status:
		on_status("backend: snscrape (public search)")
	conversation_query = f"conversation_id:{tweet_id} is:reply"
	seen_users: Set[str] = set()
	count = 0
	start = time.time()
	for tweet in sntwitter.TwitterSearchScraper(conversation_query).get_items():
		if timeout_seconds and time.time() - start > timeout_seconds:
			if on_status:
				on_status("timeout: snscrape")
			break
		if limit is not None and count >= limit:
			break
		if getattr(tweet, "inReplyToTweetId", None) is None:
			continue
		username = getattr(tweet.user, "username", None)
		if username and username not in seen_users:
			seen_users.add(username)
			count += 1
			if on_progress:
				on_progress(count)
	return seen_users


def _get_reply_usernames_twscrape(
	tweet_id: str,
	limit: Optional[int],
	proxy: Optional[str],
	on_status: Optional[Callable[[str], None]],
	on_progress: Optional[Callable[[int], None]],
	timeout_seconds: Optional[int],
) -> Set[str]:
	# Lazy import чтобы не тянуть зависимость, если не нужна
	from twscrape import API
	from twscrape.logger import set_log_level
	import asyncio

	if on_status:
		on_status(f"backend: twscrape (pool), proxy={bool(proxy)}")
	set_log_level("WARNING")

	async def run() -> Set[str]:
		api = API(proxy=proxy, raise_when_no_account=True)
		start = time.time()
		seen: Set[str] = set()
		count_local = 0
		# если нет аккаунтов — упадёт сразу
		try:
			await api.pool.add_random()
		except Exception as e:
			if on_status:
				on_status(f"twscrape: нет активных аккаунтов ({e})")
			return seen
		async for tweet in api.search(f"conversation_id:{tweet_id} is:reply"):
			if timeout_seconds and time.time() - start > timeout_seconds:
				if on_status:
					on_status("timeout: twscrape pool")
				break
			if limit is not None and count_local >= limit:
				break
			if tweet.inReplyToTweetId is None:
				continue
			if tweet.user and tweet.user.username and tweet.user.username not in seen:
				seen.add(tweet.user.username)
				count_local += 1
				if on_progress:
					on_progress(count_local)
		return seen

	return asyncio.run(run())


def _get_reply_usernames_twscrape_with_cookies(
	tweet_id: str,
	auth_token: Optional[str],
	ct0: Optional[str],
	limit: Optional[int],
	proxy: Optional[str],
	on_status: Optional[Callable[[str], None]],
	on_progress: Optional[Callable[[int], None]],
	timeout_seconds: Optional[int],
) -> Set[str]:
	# Требуется ct0, иначе аккаунт не станет active у twscrape
	from twscrape import API
	from twscrape.logger import set_log_level
	import asyncio
	import tempfile
	import os

	if not ct0:
		raise RuntimeError("Для авторизации через cookies необходим ct0")

	if on_status:
		on_status(f"backend: twscrape (cookies), proxy={bool(proxy)}")
	set_log_level("WARNING")

	async def run() -> Set[str]:
		# Временная БД для пула аккаунтов
		db_path = os.path.join(tempfile.gettempdir(), f"tws_{tweet_id}.db")
		# удалить старую БД, чтобы не тянуть прошлые локи/статусы
		try:
			if os.path.exists(db_path):
				os.remove(db_path)
		except Exception:
			pass
		api = API(pool=db_path, proxy=proxy, raise_when_no_account=True)
		username = f"temp_{tweet_id}"

		# Попытка обновить существующий аккаунт, если он уже есть
		existing = await api.pool.get_account(username)
		if existing:
			existing.cookies = {
				"ct0": ct0,
				**({"auth_token": auth_token} if auth_token else {}),
			}
			existing.active = True
			existing.error_msg = None
			await api.pool.save(existing)
			# сбросим любые предыдущие локи
			try:
				await api.pool.reset_locks()
			except Exception:
				pass
			if on_status:
				on_status("twscrape: обновлены cookies существующего аккаунта")
		else:
			cookies_str = f"ct0={ct0}" + (f"; auth_token={auth_token}" if auth_token else "")
			await api.pool.add_account(
				username=username,
				password="x",
				email="",
				email_password="",
				cookies=cookies_str,
			)
			# сбросим локи на всякий случай
			try:
				await api.pool.reset_locks()
			except Exception:
				pass
			if on_status:
				on_status("twscrape: создан временный аккаунт с cookies")

		seen: Set[str] = set()
		count_local = 0
		start = time.time()
		# Используем прямой GraphQL TweetDetail для реплаев
		async for tweet in api.tweet_replies(int(tweet_id)):
			if timeout_seconds and time.time() - start > timeout_seconds:
				if on_status:
					on_status("timeout: twscrape cookies")
				break
			if limit is not None and count_local >= limit:
				break
			if tweet.inReplyToTweetId is None:
				continue
			if tweet.user and tweet.user.username and tweet.user.username not in seen:
				seen.add(tweet.user.username)
				count_local += 1
				if on_progress:
					on_progress(count_local)
		return seen

	return asyncio.run(run())


def get_reply_usernames(
	tweet_id: str,
	limit: Optional[int] = None,
	proxy: Optional[str] = None,
	on_status: Optional[Callable[[str], None]] = None,
	on_progress: Optional[Callable[[int], None]] = None,
	timeout_seconds: Optional[int] = None,
) -> Set[str]:
	try:
		return _get_reply_usernames_snscrape(tweet_id, limit, on_status, on_progress, timeout_seconds)
	except Exception:
		return _get_reply_usernames_twscrape(tweet_id, limit, proxy, on_status, on_progress, timeout_seconds)


def get_reply_usernames_any(
	tweet_id: str,
	limit: Optional[int] = None,
	auth_token: Optional[str] = None,
	ct0: Optional[str] = None,
	proxy: Optional[str] = None,
	on_status: Optional[Callable[[str], None]] = None,
	on_progress: Optional[Callable[[int], None]] = None,
	timeout_seconds: Optional[int] = None,
) -> Set[str]:
	if auth_token or ct0:
		return _get_reply_usernames_twscrape_with_cookies(
			tweet_id, auth_token, ct0, limit, proxy, on_status, on_progress, timeout_seconds
		)
	return get_reply_usernames(tweet_id, limit, proxy, on_status, on_progress, timeout_seconds)
