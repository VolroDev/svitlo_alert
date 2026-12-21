"""Відстеження нових записів у публічному Telegram-каналі (через t.me/s/<канал>).

Якщо t.me недоступний (наприклад, його блокує DNS роутера чи провайдера),
та сама сторінка читається з дзеркала telegram.me.
"""
from __future__ import annotations

import logging
import re

import aiohttp

log = logging.getLogger(__name__)

_POST_RE = re.compile(r'data-post="[^"/]+/(\d+)"')

# Адреси в порядку спроб: спершу основна, далі дзеркала з тим самим вмістом.
CHANNEL_HOSTS = ("https://t.me", "https://telegram.me")

# Адреса, з якої вдалося прочитати канал минулого разу. Потрібна лише для
# журналу: щоб повідомити про перехід на дзеркало один раз, а не щохвилини.
_last_host: str | None = None


async def _fetch_latest(session: aiohttp.ClientSession, host: str, channel: str) -> int | None:
    async with session.get(f"{host}/s/{channel}") as resp:
        resp.raise_for_status()
        html = await resp.text()
    ids = [int(m.group(1)) for m in _POST_RE.finditer(html)]
    return max(ids) if ids else None


async def latest_post_id(session: aiohttp.ClientSession, channel: str) -> int | None:
    """Номер останнього запису в каналі; None, якщо записів не знайдено.

    Пробує адреси з CHANNEL_HOSTS по черзі. Якщо жодна не спрацювала,
    піднімає виняток останньої спроби.
    """
    global _last_host
    last_error: Exception | None = None
    for host in CHANNEL_HOSTS:
        try:
            post_id = await _fetch_latest(session, host, channel)
        except Exception as e:
            last_error = e
            log.debug("Канал @%s недоступний через %s: %s", channel, host, e)
            continue
        if host != _last_host:
            if host != CHANNEL_HOSTS[0]:
                log.warning(
                    "%s недоступний (%s), канал @%s читається через %s",
                    CHANNEL_HOSTS[0], last_error, channel, host,
                )
            elif _last_host is not None:
                log.info("Канал @%s знову читається через %s", channel, host)
            _last_host = host
        return post_id
    assert last_error is not None
    raise last_error
