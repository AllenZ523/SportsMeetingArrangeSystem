import os
import json
import sys
import io
from datetime import time

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
JSON_FILE = os.path.join(SCRIPT_DIR, "data.json")

ROLE_PRIORITY = {
    "athlete": 0,
    "coordinator": 1,
    "photographer": 2,
    "flex_team": 3
}

ROLE_NAME_MAP = {
    "athlete": "运动员",
    "coordinator": "协作志愿者",
    "photographer": "拍照志愿者",
    "flex_team": "机动组"
}

def is_field_event(event_type: str) -> bool:
    et_lower = event_type.lower()
    return '田' in et_lower or 'field' in et_lower

def parse_time_str(time_str: str) -> time:
    time_part = time_str.strip()
    if ' ' in time_str:
        time_part = time_str.split()[-1]
    parts = time_part.split(':')
    if len(parts) >= 2:
        hour = int(parts[0])
        minute = int(parts[1])
        return time(hour=hour, minute=minute)
    else:
        raise ValueError(f"无法解析时间: {time_str}")

def calculate_arrival_time(event_time: time, is_field: bool) -> time:
    total_minutes = event_time.hour * 60 + event_time.minute
    offset = 40 if is_field else 30
    arrival_minutes = total_minutes - offset
    if arrival_minutes < 0:
        arrival_minutes += 24 * 60
    arrival_hour = arrival_minutes // 60 % 24
    arrival_minute = arrival_minutes % 60
    return time(hour=arrival_hour, minute=arrival_minute)

def get_task_content(role: str, athlete_name: str, event_name: str) -> str:
    if role == "athlete":
        return f"参加 {event_name} "
    elif role == "coordinator":
        return f"提醒 {athlete_name} 到场，陪同 {athlete_name} 检录 {event_name} 和保管物资，检查 {athlete_name} 身体状况"
    elif role == "photographer":
        return f"为 {athlete_name} 参加 {event_name} 拍照"
    elif role == "flex_team":
        return f"准备协助 {athlete_name} 参加 {event_name} "
    else:
        return ""

def main():
    if not os.path.exists(JSON_FILE):
        print(f" 错误: 找不到 data.json 文件。")
        print(f"脚本尝试在以下路径查找: {JSON_FILE}")
        print("请确保 data.json 与本脚本 (.py 文件) 在同一文件夹。")
        return

    try:
        with open(JSON_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except Exception as e:
        print(f" 读取或解析 JSON 失败: {e}")
        return

    if not isinstance(data, list):
        print(" data.json 格式错误：根元素应为列表。请联系脚本发布者。")
        return
    print("\n" + "="*60)
    print("2025年厦门大学秋季运动会 数学科学学院 相关人员安排查询系统")
    print("脚本作者：数学科学学院 信息与计算数学系 2023级 赵言煦")
    print("注意：系统数据为本地保存，无法保证实时更新。如对安排结果有疑问，请联系安排发布者和脚本发布者")
    print("="*60)

    query_name = input("请输入姓名: ").strip()
    if not query_name:
        print("姓名不能为空。")
        return

    tasks = []

    # 角色键列表（用于遍历）
    role_keys = ["athlete", "coordinator", "photographer", "flex_team"]

    for record in data:
        schedule = record.get("schedule", {})
        event_date = schedule.get("time_slot", "")
        event_time_str = schedule.get("timestamp", "").strip()
        event_name = schedule.get("event", "")
        event_type = schedule.get("event_type", "")

        if not event_time_str:
            continue

        try:
            event_time = parse_time_str(event_time_str)
        except Exception:
            continue

        is_field = is_field_event(event_type)
        arrival_time = calculate_arrival_time(event_time, is_field)

        athlete_info = record.get("athlete", {})
        athlete_name = athlete_info.get("name", "某运动员")

        matched_role = None
        for role_key in role_keys:
            role_info = record.get(role_key, {})
            name = role_info.get("name", "").strip()
            if name == query_name:
                matched_role = role_key
                break

        if matched_role is None:
            continue

        task_content = get_task_content(matched_role, athlete_name, event_name)

        # 收集协作者：包含身份、姓名、电话、QQ
        collaborators = []
        for role_key in role_keys:
            role_info = record.get(role_key, {})
            name = role_info.get("name", "").strip()
            phone = role_info.get("phone", "").strip()
            qq = role_info.get("qq", "").strip()
            if name and (phone or qq) and name != query_name:
                role_display = ROLE_NAME_MAP.get(role_key, role_key)
                contact_parts = []
                if phone:
                    contact_parts.append(f"电话: {phone}")
                if qq:
                    contact_parts.append(f"QQ: {qq}")
                contact_str = ", ".join(contact_parts)
                collaborators.append(f"[{role_display}] {name} ({contact_str})")

        tasks.append({
            "role_key": matched_role,
            "role_name": ROLE_NAME_MAP[matched_role],
            "event_date": event_date,
            "event_time_str": event_time_str,
            "arrival_time": arrival_time,
            "task_content": task_content,
            "collaborators": collaborators
        })

    if not tasks:
        print(f"\n未找到与姓名 “{query_name}” 相关的任务。")
        return

    tasks.sort(key=lambda x: (
        x["event_date"],                 # 1. 按日期字符串排序（格式 YYYY-MM-DD，天然可比）
        x["arrival_time"],               # 2. 同一天内按到达时间
        ROLE_PRIORITY[x["role_key"]]     # 3. 同时间按角色优先级
    ))

    print("\n" + "="*60)
    print("任务清单")
    print("="*60 + "\n")
    for task in tasks:
        print(f"[{task['role_name']}] | 项目时间：{task['event_date']} {task['event_time_str']} | 任务开始时间：{task['arrival_time'].strftime('%H:%M')} | {task['task_content']}")
        if task["collaborators"]:
            print("协作者联系方式:")
            for collab in task["collaborators"]:
                print(f"  {collab}")
        print("-" * 60)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n程序被用户中断。")
    except Exception as e:
        print(f"\n发生错误: {e}")
    finally:
        # 仅在 Windows 环境下（或打包后）暂停，避免影响开发时的终端体验
        if getattr(sys, 'frozen', False):  # 检测是否为 PyInstaller 打包
            input("\n按回车键退出...")