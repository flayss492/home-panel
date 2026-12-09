import logging

import aiohttp

from app.config import BOT_TOKEN, HUB_API_URL


async def notify_shopping_list(list_id: int) -> None:
    if not HUB_API_URL or not BOT_TOKEN:
        logging.debug("HUB_API_URL или BOT_TOKEN не задан — пропуск WS-уведомления")
        return

    url = f"{HUB_API_URL.rstrip('/')}/api/shopping/lists/{list_id}/notify"
    try:
        timeout = aiohttp.ClientTimeout(total=5)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                url,
                headers={"X-Bot-Token": BOT_TOKEN},
            ) as resp:
                if resp.status >= 400:
                    body = await resp.text()
                    logging.warning(
                        "Хаб не принял notify для списка %s: %s %s",
                        list_id,
                        resp.status,
                        body[:200],
                    )
    except Exception as error:
        logging.warning(
            "Не удалось уведомить хаб о списке %s: %s",
            list_id,
            error,
        )