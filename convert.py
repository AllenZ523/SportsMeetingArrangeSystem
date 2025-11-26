import pandas as pd
import json
import os
from datetime import datetime

# 获取脚本所在目录
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_FILE = os.path.join(SCRIPT_DIR, 'SPCal.xlsx')
JSON_FILE = os.path.join(SCRIPT_DIR, 'schedule.json')

# 检查文件是否存在
if not os.path.exists(EXCEL_FILE):
    raise FileNotFoundError(f"❌ 找不到 Excel 文件: {EXCEL_FILE}")

# 读取 Excel（注意列名必须正确！）
df = pd.read_excel(EXCEL_FILE, dtype={'比赛时间': str})
df['日期'] = pd.to_datetime(df['日期'], errors='coerce')
df = df.dropna(subset=['日期', '比赛时间'])

# 转换数据
result = []
for _, row in df.iterrows():
    date_str = row['日期'].strftime('%Y-%m-%d')
    time_str = str(row['比赛时间']).strip()
    
    try:
        if ':' in time_str:
            parts = time_str.split(':')
            hour = int(float(parts[0]))
            minute = int(float(parts[1])) if len(parts) > 1 else 0
            time_clean = f"{hour:02d}:{minute:02d}"
        else:
            continue
    except Exception:
        continue

    result.append({
        "date": date_str,
        "time": time_clean,
        "group": row['组别'],
        "event": row['项目'],
        "type": row['比赛类型'],
        "location": row['比赛地点']
    })

# 保存 JSON
with open(JSON_FILE, 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)

print(f"✅ 已成功生成: {JSON_FILE}")