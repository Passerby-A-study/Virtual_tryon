# stage_four.py
import json
import logging
from prompt_loader import STAGE_FOUR_PROMPT
from deepseek_api import call_volcengine
import os

# 设置日志，仅记录错误
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', filename='debug.log')
logger = logging.getLogger(__name__)

def run_stage_four(api_key, conversation_log):
    print("\n🌟 进入阶段四（肤色检测）\n")

    image_path = os.path.join("test_images", "face.jpg")
    conversation_log["stage_4"] = {}

    # 调用豆包 API 进行肤色检测
    result = call_volcengine(api_key, STAGE_FOUR_PROMPT, image_path)
    print(f"调试：API 返回结果 - {result}")  # 添加调试输出

    try:
        stage_four_data = json.loads(result)
        if stage_four_data.get("error") and stage_four_data["error"]:  # 仅当 error 值非空时触发
            conversation_log["stage_4"] = {"error": stage_four_data["error"]}
            logger.error(f"肤色检测失败：{stage_four_data['error']}")
            print(f"⚠️ 错误：{stage_four_data['error']}")
        else:
            conversation_log["stage_4"] = {
                "skin_tone": stage_four_data["skin_tone"],
                "skin_tone_range": stage_four_data["skin_tone_range"]
            }
            print("\n👩 AI：肤色检测完成！")
    except json.JSONDecodeError as e:
        conversation_log["stage_4"] = {"error": f"JSON 解析失败：{str(e)} - 原始返回: {result}"}
        logger.error(f"JSON 解析失败：{str(e)} - 原始返回: {result}")
        print(f"⚠️ 错误：JSON 解析失败：{str(e)} - 原始返回: {result}")

    return conversation_log