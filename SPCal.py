from flask import Flask, render_template, jsonify
import json
import os
from datetime import datetime, timedelta

app = Flask(__name__)

# 配置
JSON_FILE = os.path.join(os.path.dirname(__file__), 'schedule.json')
MATCH_DURATION = 20    # 比赛持续时间（分钟）
PREVIEW_WINDOW = 20   # 提前多少分钟显示“即将开始”
POST_WINDOW = 10      # 结束后多少分钟内显示“已结束”

def load_schedule():
    """从 JSON 加载赛程，返回列表"""
    if not os.path.exists(JSON_FILE):
        raise FileNotFoundError(f"❌ {JSON_FILE} 未找到，请先运行转换脚本")
    with open(JSON_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

def parse_datetime(date_str: str, time_str: str):
    """将 '2025-11-07' 和 '9:30' 合并为 datetime"""
    try:
        return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
    except:
        return None
    
def get_matches_for_now(now):
    try:
        data = load_schedule()
    except Exception as e:
        raise e

    today = now.date().isoformat()
    matches = []  # 统一列表，含状态字段

    for item in data:
        if item['date'] != today:
            continue

        start_time = parse_datetime(item['date'], item['time'])
        if not start_time:
            continue

        end_time = start_time + timedelta(minutes=MATCH_DURATION)

        base_match = {
            "比赛时间": item["time"],
            "组别": item["group"],
            "项目": f"{item['event']} - {item['type']}",
            "比赛地点": item["location"],
        }

        # 判断状态区间
        if start_time <= now < end_time:
            # 正在进行
            elapsed = (now - start_time).total_seconds() / 60
            remaining = MATCH_DURATION - elapsed
            if remaining <= 5:
                status_label = "即将结束"
                status_color = "red"
                status_time = f"{round(remaining)} 分钟"
            else:
                status_label = "已开始"
                status_color = "green"
                status_time = f"{round(elapsed)} 分钟"

        elif start_time - timedelta(minutes=PREVIEW_WINDOW) <= now < start_time:
            # 即将开始
            diff_min = (start_time - now).total_seconds() / 60
            status_label = "即将开始"
            status_time = f"{round(diff_min)} 分钟后"
            status_color = "orange"

        elif end_time <= now < end_time + timedelta(minutes=POST_WINDOW):
            # 已结束（窗口内）
            status_label = "已结束"
            status_time = ""
            status_color = "gray"

        else:
            continue  # 不在任何窗口，跳过

        base_match.update({
            "status_label": status_label,
            "status_time": status_time,
            "status_color": status_color
        })
        matches.append(base_match)

    # 排序
    def sort_key(x):
        h, m = map(int, x["比赛时间"].split(':'))
        return h * 60 + m

    matches.sort(key=sort_key)

    # 按状态分组（仅用于初始渲染，API 返回统一列表更简单，但我们按原结构保持兼容）
    ongoing = [m for m in matches if m["status_label"] in ("已开始", "即将结束")]
    upcoming = [m for m in matches if m["status_label"] == "即将开始"]
    ended = [m for m in matches if m["status_label"] == "已结束"]

    return ongoing, upcoming, ended

@app.route('/')
def index():
    now = datetime.now()
    try:
        ongoing, upcoming, ended = get_matches_for_now(now)
    except Exception as e:
        return f"<h2>❌ 加载赛程失败: {e}</h2>", 500

    return render_template(
        'schedule.html',
        current_time=now,
        ongoing=ongoing,
        upcoming=upcoming,
        ended=ended,
    )

@app.route('/api/matches')
def api_matches():
    now = datetime.now()
    try:
        ongoing, upcoming, ended = get_matches_for_now(now)
        return jsonify({
            "current_time": now.strftime("%Y-%m-%d %H:%M"),
            "ongoing": ongoing,
            "upcoming": upcoming,
            "ended": ended
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True)