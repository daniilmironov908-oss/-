import logging
from datetime import datetime, timedelta
from flask import Flask, jsonify, request, render_template
from apscheduler.schedulers.background import BackgroundScheduler
import models
from collector import collect

logging.basicConfig(
    filename="monitor.log", level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = Flask(__name__)

@app.route("/")
def dashboard():
    return render_template("dashboard.html")

@app.route("/api/measurements")
def api_measurements():
    """Фильтры: source, metric, from, to."""
    return jsonify(models.get_measurements(
        metric_id=request.args.get("metric_id", type=int),
        source_id=request.args.get("source_id", type=int),
        date_from=request.args.get("from"),
        date_to=request.args.get("to"),
        limit=request.args.get("limit", 500, type=int),
    ))

@app.route("/api/aggregates")
def api_aggregates():
    metric_id = request.args.get("metric_id", type=int)
    if not metric_id:
        return jsonify({"error": "metric_id обязателен"}), 400
    to = request.args.get("to") or datetime.utcnow().isoformat()
    frm = request.args.get("from") or (datetime.utcnow() - timedelta(days=1)).isoformat()
    agg = models.aggregates(metric_id, frm, to)
    # тренд: сравнение среднего первой и второй половины периода
    rows = models.get_measurements(metric_id=metric_id, date_from=frm, date_to=to, limit=10000)
    rows = sorted(rows, key=lambda r: r["measured_at"])
    trend = None
    if len(rows) >= 2:
        mid = len(rows) // 2
        avg1 = sum(r["value"] for r in rows[:mid]) / mid
        avg2 = sum(r["value"] for r in rows[mid:]) / (len(rows) - mid)
        trend = "up" if avg2 > avg1 else ("down" if avg2 < avg1 else "flat")
    return jsonify({"aggregates": agg, "trend": trend, "from": frm, "to": to})

@app.route("/api/sources")
def api_sources():
    with models.get_db() as db:
        return jsonify([dict(r) for r in db.execute("SELECT * FROM sources")])

@app.route("/api/metrics")
def api_metrics():
    with models.get_db() as db:
        return jsonify([dict(r) for r in db.execute(
            "SELECT m.*, s.name AS source FROM metrics m JOIN sources s ON s.id=m.source_id"
        )])

def start_scheduler():
    sched = BackgroundScheduler()
    sched.add_job(collect, "interval", minutes=5, id="collect")
    sched.start()
    return sched

if __name__ == "__main__":
    models.init_db()
    start_scheduler()
    app.run(debug=False, port=5000)