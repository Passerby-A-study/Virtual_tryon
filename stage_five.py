# stage_five.py
import json
import logging
from openai import OpenAI
from prompt_loader import REPORT_PROMPT_OUTFIT, REPORT_PROMPT_REPORT
from utils import save_to_file

# 设置日志，仅记录错误
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', filename='debug.log')
logger = logging.getLogger(__name__)

def run_stage_five(api_key, conversation_log):
    print("\n🌟 进入阶段五（报告生成）\n")

    if not conversation_log or not conversation_log.get("stage_4") or "error" in conversation_log["stage_4"]:
        print("❌ 前序阶段未完成或肤色检测失败，无法生成报告！")
        return conversation_log

    user_data = {
        "user_id": conversation_log["user_id"],
        "stage_1": conversation_log["stage_1"],
        "stage_2": conversation_log["stage_2"],
        "stage_3": conversation_log["stage_3"],
        "stage_4": conversation_log["stage_4"]
    }

    # 初始化豆包客户端
    client = OpenAI(
        base_url="https://ark.cn-beijing.volces.com/api/v3",
        api_key=api_key
    )

    # 第一步：生成穿搭建议
    prompt_outfit = REPORT_PROMPT_OUTFIT.format(user_data=json.dumps(user_data, ensure_ascii=False, indent=2))
    try:
        response_outfit = client.chat.completions.create(
            model="doubao-seed-1-6-flash-250715",
            messages=[
                {"role": "user", "content": prompt_outfit}
            ]
        )
        result_outfit = response_outfit.choices[0].message.content.strip()
        if not result_outfit:
            raise ValueError("豆包 API 返回空响应")
    except Exception as e:
        print(f"⚠️ 豆包 API 生成穿搭建议失败：{str(e)}")
        logger.error(f"豆包 API 错误 - 穿搭建议：{str(e)}")
        return conversation_log

    # 第二步：生成个人形象报告
    prompt_report = REPORT_PROMPT_REPORT.format(user_data=json.dumps(user_data, ensure_ascii=False, indent=2))
    try:
        response_report = client.chat.completions.create(
            model="doubao-seed-1-6-flash-250715",
            messages=[
                {"role": "user", "content": prompt_report}
            ]
        )
        result_report = response_report.choices[0].message.content.strip()
        if not result_report:
            raise ValueError("豆包 API 返回空响应")
    except Exception as e:
        print(f"⚠️ 豆包 API 生成个人形象报告失败：{str(e)}")
        logger.error(f"豆包 API 错误 - 个人形象报告：{str(e)}")
        return conversation_log

    # 组合报告
    report = f"### 穿搭建议\n\n{result_outfit}\n\n### 个人形象报告\n{result_report}"
    conversation_log["stage_5"] = {"report": report}
    print("\n👩 AI：报告生成完成！")
    save_to_file(conversation_log)  # 假设 save_to_file 已定义
    print("\n🌟 阶段五完成！已保存报告到对话记录！")
    return conversation_log

if __name__ == "__main__":
    # 确保模块可独立测试
    pass