import os
import json
import sys
import io
from datetime import datetime, time, timedelta
import time as time_module

# ==============================
# 🔧 调试设置
# ==============================
DEBUG_MODE = False  #  设为 True 启用调试时间，False 使用真实系统时间
DEBUG_DATE_STR = "2025-11-07"  # 调试日期
DEBUG_TIME_STR = "11:00"       # 调试时间（格式 HH:MM）

# ==============================
# 编码兼容
# ==============================
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# ==============================
# 路径与常量
# ==============================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_FILE = os.path.join(SCRIPT_DIR, "data.json")

# ==============================
# 工具函数
# ==============================
def parse_datetime_str(dt_str: str):
    """解析 timestamp 字段，支持 'HH:MM' 或 'YYYY-MM-DD HH:MM'"""
    dt_str = dt_str.strip()
    if ' ' in dt_str:
        return datetime.strptime(dt_str, "%Y-%m-%d %H:%M")
    else:
        # 无日期，默认使用“当前上下文日期”（真实 or 调试）
        t = datetime.strptime(dt_str, "%H:%M").time()
        if DEBUG_MODE:
            base_date = datetime.strptime(DEBUG_DATE_STR, "%Y-%m-%d").date()
        else:
            base_date = datetime.today().date()
        return datetime.combine(base_date, t)

def is_field_event(event_type: str) -> bool:
    et_lower = event_type.lower()
    return '田' in et_lower or 'field' in et_lower

def calculate_arrival_time(event_time: datetime, is_field: bool) -> datetime:
    offset = timedelta(minutes=40 if is_field else 30)
    return event_time - offset

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def get_current_time():
    """获取当前时间（支持调试模式）"""
    if DEBUG_MODE:
        debug_datetime_str = f"{DEBUG_DATE_STR} {DEBUG_TIME_STR}"
        return datetime.strptime(debug_datetime_str, "%Y-%m-%d %H:%M")
    else:
        return datetime.now()

# ==============================
# 主循环
# ==============================
def main():
    if not os.path.exists(JSON_FILE):
        print(f"❌ 找不到 data.json: {JSON_FILE}")
        return

    try:
        with open(JSON_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ JSON 加载失败: {e}")
        return

    if not isinstance(data, list):
        print("❌ data.json 格式错误：应为列表")
        return

    # 启动提示
    if DEBUG_MODE:
        debug_time = get_current_time()
        print(f"🧪 调试模式已启用！模拟时间: {debug_time.strftime('%Y-%m-%d %H:%M')}")
        print("按任意键继续...")
        input()
    else:
        print("正在启动动态日程监控系统...\n")
        time_module.sleep(2)

    refresh_interval = 30  # 秒
    loop_count = 0

    while True:
        clear_screen()
        now = get_current_time()
        today_str = now.strftime("%Y-%m-%d")

        print("=" * 80)
        print(f"📅 2025年厦门大学秋季运动会 · 数学科学学院 · 动态日程监控")
        if DEBUG_MODE:
            print(f"🧪 调试模式（模拟时间）")
        print(f"🕒 当前时间: {now.strftime('%Y-%m-%d %H:%M')}")
        print("=" * 80)
        print()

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
                full_time_str = f"{time_slot} {timestamp_str}"
                if len(timestamp_str.split(':')) >= 3:
                    event_datetime = datetime.strptime(full_time_str, "%Y-%m-%d %H:%M:%S")
                else:
                    event_datetime = datetime.strptime(full_time_str, "%Y-%m-%d %H:%M")
            except Exception:
                continue

            # 仅处理“今天”
            if event_datetime.strftime("%Y-%m-%d") != today_str:
                continue

            is_field = is_field_event(event_type)
            task_start = calculate_arrival_time(event_datetime, is_field)
            event_end = event_datetime + timedelta(minutes=20)

            now = get_current_time()
            if now > event_end:
                status = "已结束"
                status_icon = "✅"
            elif task_start <= now <= event_end:
                status = "正在进行"
                status_icon = "🟢"
            elif task_start - timedelta(minutes=10) <= now < task_start:
                status = "即将开始"
                status_icon = "⏳"
            else:
                continue

            today_tasks.append({
                "status": status,
                "icon": status_icon,
                "task_start": task_start,
                "event_time": event_datetime,
                "event_name": event_name,
                "record": record
            })

        if not today_tasks:
            print("📢 今日暂无需要关注的运动会任务。")
        else:
            today_tasks.sort(key=lambda x: x["task_start"])
            for task in today_tasks:
                print(f"{task['icon']} [{task['status']}]")
                print(f"   项目: {task['event_name']}")
                print(f"   任务开始: {task['task_start'].strftime('%H:%M')}")
                print(f"   比赛时间: {task['event_time'].strftime('%H:%M')}")
                
                # ========== 4x4 人员信息矩阵 ==========
                role_keys = ["athlete", "coordinator", "photographer", "flex_team"]
                role_labels = ["运动员", "协作", "拍照", "机动"]

                names = []
                phones = []
                qqs = []

                for role_key in role_keys:
                    info = task["record"].get(role_key, {})
                    name = info.get("name", "").strip()
                    phone = info.get("phone", "").strip()
                    qq = info.get("qq", "").strip()

                    if not name:
                        names.append("—")
                        phones.append("—")
                        qqs.append("—")
                    else:
                        names.append(name)
                        phones.append(phone if phone else "—")
                        qqs.append(qq if qq else "—")

                print("   人员安排:")
                # 表头：角色
                print("     " + "    ".join(f"{label:>12}" for label in role_labels))
                # 姓名
                print("     " + "    ".join(f"{n:>12}" for n in names))
                # 电话
                print("     " + "    ".join(f"{p:>12}" for p in phones))
                # QQ
                print("     " + "    ".join(f"{q:>12}" for q in qqs))
                # ====================================

                print("-" * 60)

        print(f"\n🔄 {'调试模式：按回车推进15分钟 | ' if DEBUG_MODE else ''}每 {refresh_interval} 秒自动刷新 | Ctrl+C 退出")

        if DEBUG_MODE:
            # 调试模式：按回车推进15分钟，或自动刷新（可选）
            try:
                input()  # 等待用户按回车
                # 推进1分钟
                global DEBUG_TIME_STR
                current_debug = datetime.strptime(f"{DEBUG_DATE_STR} {DEBUG_TIME_STR}", "%Y-%m-%d %H:%M")
                current_debug += timedelta(minutes=15)
                DEBUG_TIME_STR = current_debug.strftime("%H:%M")
            except KeyboardInterrupt:
                break
        else:
            time_module.sleep(refresh_interval)

# ==============================
# 启动
# ==============================
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        clear_screen()
        print("\n👋 动态日程监控已退出。")
    except Exception as e:
        print(f"\n💥 错误: {e}")
        input("\n按回车退出...")