import os
import json
from datetime import datetime, timedelta
from flask import Flask, render_template, request

# ==============================
# 路径与常量
# ==============================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_FILE = os.path.join(SCRIPT_DIR, "data.json")

IsDebug=False

# ==============================
# 工具函数
# ==============================
def is_field_event(event_type: str) -> bool:
    et_lower = event_type.lower()
    return '田' in et_lower or 'field' in et_lower

def calculate_arrival_time(event_time: datetime, is_field: bool) -> datetime:
    offset = timedelta(minutes=40 if is_field else 30)
    return event_time - offset

# ==============================
# Flask App
# ==============================
app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def index():

    from datetime import datetime
    if IsDebug:
        now = datetime.strptime("2025-11-07 9:00", "%Y-%m-%d %H:%M")
    else:
        now = datetime.now()

    today_str = now.strftime("%Y-%m-%d")

    # 读取数据
    if not os.path.exists(JSON_FILE):
        return "<h2>❌ data.json 未找到！</h2>", 500

    try:
        with open(JSON_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if not isinstance(data, list):
            raise ValueError("根元素不是列表")
    except Exception as e:
        return f"<h2>❌ 加载 data.json 失败: {e}</h2>", 500

    today_tasks = []

    for record in data:
        schedule = record.get("schedule", {})
        time_slot = schedule.get("time_slot", "").strip()
        timestamp_str = schedule.get("timestamp", "").strip()
        event_name = schedule.get("event", "未知项目")
        event_type = schedule.get("event_type", "")

        if not time_slot or not timestamp_str:
            continue

        try:
            full = f"{time_slot} {timestamp_str}"
            if len(timestamp_str.split(':')) >= 3:
                event_dt = datetime.strptime(full, "%Y-%m-%d %H:%M:%S")
            else:
                event_dt = datetime.strptime(full, "%Y-%m-%d %H:%M")
        except:
            continue

        if event_dt.strftime("%Y-%m-%d") != today_str:
            continue

        is_field = is_field_event(event_type)
        task_start = calculate_arrival_time(event_dt, is_field)
        event_end = event_dt + timedelta(minutes=20)

        if now > event_end:
            status = "已结束"
            icon = "⛔"
        elif task_start <= now <= event_end:
            status = "正在进行"
            icon = "✅"
        elif task_start - timedelta(minutes=10) <= now < task_start:
            status = "即将开始"
            icon = "⏳"
        else:
            continue

        today_tasks.append({
            "icon": icon,
            "status": status,
            "event_name": event_name,
            "task_start": task_start.strftime("%H:%M"),
            "event_time": event_dt.strftime("%H:%M"),
            "record": record
        })

    # 按任务开始时间排序
    # 定义状态显示优先级（值越小越靠前）
    STATUS_PRIORITY = {
        "即将开始": 0,
        "正在进行": 1,
        "已结束": 2
    }
    today_tasks.sort(key=lambda x: (STATUS_PRIORITY[x["status"]], x["task_start"]))

    # 渲染 HTML
    return render_template(
        "index.html",
        tasks=today_tasks,
        current_time=now.strftime("%Y-%m-%d %H:%M"),  # 精确到分钟
        is_debug=IsDebug  # 或根据你的调试逻辑设为 True/False
    )

# ==============================
# 启动
# ==============================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)