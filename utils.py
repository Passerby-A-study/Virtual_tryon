# utils.py
import os
import json
from datetime import datetime


def save_to_file(data):
    """
    Save conversation data to a JSON file with timestamp.
    """
    user_data_dir = "user_data"
    if not os.path.exists(user_data_dir):
        os.makedirs(user_data_dir)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{user_data_dir}/record_{timestamp}.json"

    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"❌ 保存 JSON 文件失败：{str(e)}")
        return False


def load_latest_json():
    """
    Load the latest JSON file from user_data directory.
    """
    user_data_dir = "user_data"
    if not os.path.exists(user_data_dir):
        return None

    json_files = [f for f in os.listdir(user_data_dir) if f.endswith(".json")]
    if not json_files:
        return None

    latest_file = max(json_files, key=lambda f: os.path.getmtime(os.path.join(user_data_dir, f)))
    try:
        with open(os.path.join(user_data_dir, latest_file), 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ 读取 JSON 文件失败：{str(e)}")
        return None