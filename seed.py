import random
from datetime import datetime, timedelta, timezone
import models

def seed():
    models.init_db()

    # 1. Источник
    source_id = models.upsert_source("demo-source", "local://seed")

    # 2. Две метрики
    temp_id = models.upsert_metric(source_id, "temperature_2m", "°C")
    wind_id = models.upsert_metric(source_id, "wind_speed_10m", "km/h")

    # 3. Измерения за последние 24 часа, каждые 10 минут
    now = datetime.now(timezone.utc)
    for i in range(24 * 6):  # 144 точки
        t = now - timedelta(minutes=10 * i)
        ts = t.isoformat(timespec="seconds")
        # температура колеблется около 20°C, ветер — около 10 км/ч
        temp = round(20 + 5 * random.random() - 2.5 + 0.01 * i, 2)
        wind = round(10 + 4 * random.random() - 2, 2)
        models.add_measurement(temp_id, temp, ts)
        models.add_measurement(wind_id, wind, ts)

    # 4. Порог — чтобы проверить оповещения (сработает, если temp > 22)
    with models.get_db() as db:
        db.execute(
            "INSERT INTO thresholds(metric_id, min_value, max_value, "
            "notify_email, notify_telegram, enabled) VALUES(?,?,?,?,?,1)",
            (temp_id, None, 22.0, None, None),
        )

    print("База заполнена:")
    print(f"  source_id={source_id}, temp_id={temp_id}, wind_id={wind_id}")
    print("  measurements:", 24 * 6 * 2, "строк")
    print("  threshold: temperature_2m max=22")

if __name__ == "__main__":
    seed()