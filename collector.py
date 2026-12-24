import logging, requests
from datetime import datetime, timezone
import models

log = logging.getLogger("collector")

# Пример внешнего API (Open-Meteo, без ключа)
API_URL = ("https://api.open-meteo.com/v1/forecast"
           "?latitude=55.75&longitude=37.62&current=temperature_2m,wind_speed_10m")

def fetch_with_retry(url, retries=3, timeout=5, backoff=2):
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except (requests.Timeout, requests.ConnectionError) as e:
            log.warning("Попытка %d/%d не удалась: %s", attempt, retries, e)
            if attempt == retries:
                log.error("Все попытки исчерпаны для %s", url)
                return None
            import time; time.sleep(backoff ** attempt)
        except requests.HTTPError as e:
            log.error("HTTP-ошибка %s: %s", r.status_code, e)
            return None

def collect():
    data = fetch_with_retry(API_URL)
    if not data:
        return
    current = data.get("current", {})
    if not current:
        log.error("В ответе нет блока current")
        return

    source_id = models.upsert_source("open-meteo", API_URL)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")

    for name, value in current.items():
        if not isinstance(value, (int, float)):
            continue
        metric_id = models.upsert_metric(source_id, name, None)
        models.add_measurement(metric_id, float(value), now)
        log.info("Сохранено %s=%s", name, value)

    # проверка порогов после записи
    from alerts import check_thresholds
    check_thresholds()