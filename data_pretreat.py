import json
import os
from datetime import time, datetime, date
from openpyxl import load_workbook

# Excel 日期系统起始点（Windows 版 Excel）
EXCEL_EPOCH = date(1899, 12, 30)

def parse_time_slot(cell_value):
    """解析 A 列（time_slot）为标准日期字符串 YYYY-MM-DD"""
    if cell_value is None:
        return None

    # 情况1: 已是字符串（如 "11月7日"）
    if isinstance(cell_value, str):
        s = cell_value.strip()
        # 如果已经是 YYYY-MM-DD，直接返回
        if len(s) == 10 and s[4] == '-' and s[7] == '-':
            return s
        # 简单处理中文日期（格式固定为 X月Y日）
        import re
        match = re.match(r'(\d{1,2})月(\d{1,2})日', s)
        if match:
            try:
                month = int(match.group(1))
                day = int(match.group(2))
                # 假设年份为 2025（运动会年份）
                dt = date(2025, month, day)
                return dt.strftime("%Y-%m-%d")
            except ValueError:
                pass
        # 无法解析，原样返回
        return s

    # 情况2: 是 datetime 对象
    if isinstance(cell_value, datetime):
        return cell_value.date().strftime("%Y-%m-%d")
    if isinstance(cell_value, date):
        return cell_value.strftime("%Y-%m-%d")

    # 情况3: 是数字（Excel 日期序列号）
    if isinstance(cell_value, (int, float)):
        try:
            days = int(cell_value)
            # Excel 日期序列号转日期
            real_date = EXCEL_EPOCH + timedelta(days=days)
            return real_date.strftime("%Y-%m-%d")
        except Exception:
            pass

    # 默认：转为字符串
    return str(cell_value).strip() or None

def serialize_value(val):
    """处理除 time_slot 外的其他字段"""
    if isinstance(val, time):
        return val.isoformat()
    elif isinstance(val, (datetime, date)):
        return val.isoformat()
    elif val is None:
        return None
    else:
        s = str(val).strip()
        return s if s else None

def convert_xlsm_to_json(xlsm_filename, output_json_path):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    xlsm_path = os.path.join(script_dir, xlsm_filename)
    output_path = os.path.join(script_dir, output_json_path)

    if not os.path.exists(xlsm_path):
        raise FileNotFoundError(f"Excel 文件未找到: {xlsm_path}")

    wb = load_workbook(filename=xlsm_path, read_only=True, keep_vba=False)
    ws = wb.active

    data_list = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not any(cell is not None and str(cell).strip() for cell in row[:4]):
            continue

        # 确保至少有17列
        row = list(row) + [None] * (17 - len(row))

        # 专门处理 time_slot (row[0])
        time_slot = parse_time_slot(row[0])

        # 其他字段正常序列化
        row_clean = [serialize_value(cell) for cell in row]

        item = {
            "schedule": {
                "time_slot": time_slot,  # 使用解析后的日期
                "timestamp": row_clean[1],
                "event": row_clean[2],
                "event_type": row_clean[3]
            },
            "athlete": {
                "name": row_clean[4],
                "gender": row_clean[5],
                "phone": row_clean[6],
                "qq": row_clean[7]
            },
            "coordinator": {
                "name": row_clean[8],
                "phone": row_clean[9],
                "qq": row_clean[10]
            },
            "photographer": {
                "name": row_clean[11],
                "phone": row_clean[12],
                "qq": row_clean[13]
            },
            "flex_team": {
                "name": row_clean[14],
                "phone": row_clean[15],
                "qq": row_clean[16]
            }
        }
        data_list.append(item)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data_list, f, ensure_ascii=False, indent=2)

    print(f"转换完成！共 {len(data_list)} 条记录，已保存至: {output_path}")


if __name__ == "__main__":
    from datetime import timedelta  # 在顶部加也可
    convert_xlsm_to_json("data.xlsm", "output.json")