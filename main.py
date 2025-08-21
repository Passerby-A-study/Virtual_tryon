# main.py
# main.py (顶部导入部分)
from openai import OpenAI

from prompt_loader import BASE_PROMPT, STAGE_TWO_PROMPT, STAGE_THREE_PROMPT, STAGE_FOUR_PROMPT, FIELD_MAPPING, STAGE_TWO_INTRO, STAGE_TWO_RESPONSE, STAGE_TWO_QUESTIONS, STAGE_THREE_INTRO, STAGE_THREE_RESPONSE, REPORT_PROMPT_OUTFIT, REPORT_PROMPT_REPORT
from deepseek_api import call_deepseek, call_volcengine
from utils import save_to_file, load_latest_json
from stage_four import run_stage_four
from stage_five import run_stage_five
import json
import re
import logging
import os

# 设置日志，仅输出关键信息
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s', filename='debug.log')
logger = logging.getLogger(__name__)

def run_stage_one(api_key):
    print("🌟 欢迎来到形象对话系统 - 阶段一（自由引导对话）\n")

    history = [{"role": "system", "content": BASE_PROMPT}]
    conversation_log = {"user_id": "user_001", "stage_1": {}, "stage_2": {}, "stage_3": {}, "stage_4": {}, "stage_5": {}}
    field_keys = list(FIELD_MAPPING.keys())
    collected_fields = set()
    max_rounds = 7

    for round_num in range(max_rounds):
        if round_num == 0:
            try:
                ai_message = BASE_PROMPT.split("🟢 开场语：")[1].split("🟢")[0].strip()
            except IndexError:
                print("❌ BASE_PROMPT 格式错误，未找到开场语！")
                ai_message = "你好呀～我很高兴能陪你一起探索适合你的风格！如果用一句话描述，你现在最想通过形象改变解决什么问题呢？（顺便可以分享一下你的性别、年龄或身材情况哦，这样我能给出更贴合你的建议～）"
        else:
            user_input = conversation_log["stage_1"].get(list(conversation_log["stage_1"].keys())[-1], {}).get("user", "")
            # 检测终止信号
            termination_signals = ["不用", "没有了", "干嘛", "别问了", "不想说了", "够了", "算了"]
            if any(signal in user_input.lower() for signal in termination_signals):
                ai_message = "好的，我已经了解了你的需求！(温暖微笑) 接下来我们进入更具体的选择环节吧！"
                conversation_log["stage_1"]["summary"] = {
                    "ai": ai_message,
                    "user": user_input,
                    "collected_fields": list(collected_fields)
                }
                save_to_file(conversation_log)
                print("\n🌟 阶段一完成！已保存对话记录，接下来进入阶段二！")
                return conversation_log, history

            # 检查已收集字段
            prompt = f"""
            用户回答：{user_input}
            当前已收集字段：{list(collected_fields)}
            目标字段：{list(FIELD_MAPPING.keys())}
            请分析用户回答，判断是否包含以下信息：{FIELD_MAPPING}
            返回严格的 JSON 格式（无多余字符），包含：
            - collected_fields: 已收集的字段名列表（从{FIELD_MAPPING.keys()}中选择）
            - missing_fields: 未收集的字段名列表
            - response: 温柔的回应和追问（若有缺失字段，优先追问 gender, age, body_stats；避免询问预算和搭配时间）
            - terminate: 是否终止（true if 所有字段收集齐全或用户明确拒绝继续，如“不用”“没有了”“干嘛”“别问了”）
            示例：
            {{
              "collected_fields": ["gender", "age"],
              "missing_fields": ["body_stats", "motivation", "occupation", "pain_points", "lifestyle"],
              "response": "听起来你很想提升形象呢～可以告诉我你的身高体重吗？比如170cm/60kg这样～",
              "terminate": false
            }}
            """
            collected_info = call_deepseek(prompt, history, api_key)
            if "余额不足" in collected_info or "402" in collected_info:
                print("⚠️ DeepSeek API 余额不足，请充值后重试！")
                logger.error("DeepSeek API 余额不足")
                return None, None

            # 清理 API 响应，确保纯 JSON
            collected_info = re.sub(r'^```json\n|```$', '', collected_info).strip()
            try:
                info = json.loads(collected_info)
                collected_fields.update(info.get("collected_fields", []))
                ai_message = info.get("response", "感谢你的分享～可以告诉我你的身高体重吗？比如170cm/60kg这样～")
                terminate = info.get("terminate", False)
            except json.JSONDecodeError as e:
                print(f"⚠️ API 返回非 JSON 格式：{collected_info}")
                logger.error(f"JSON Decode Error: {str(e)}")
                ai_message = "感谢你的分享～可以告诉我你的身高体重吗？比如170cm/60kg这样～"
                terminate = False

            # 检查终止条件
            if terminate or len(collected_fields) >= len(FIELD_MAPPING):
                conversation_log["stage_1"]["summary"] = {
                    "ai": ai_message,
                    "user": user_input,
                    "collected_fields": list(collected_fields)
                }
                save_to_file(conversation_log)
                print("\n🌟 阶段一完成！已保存对话记录，接下来进入阶段二！")
                return conversation_log, history

        print(f"\n👩 AI：{ai_message}")
        user_input = input("👤 你：").strip()
        if not user_input:
            user_input = "用户未提供具体回答"

        field = field_keys[round_num] if round_num < len(field_keys) else f"additional_{round_num}"
        conversation_log["stage_1"][field] = {
            "ai": ai_message,
            "user": user_input
        }

        history.append({"role": "assistant", "content": ai_message})
        history.append({"role": "user", "content": user_input})

    # 达到最大轮数，强制结束
    ai_message = "感谢你的分享～我已经了解了不少你的需求！(温暖微笑) 接下来我们进入更具体的选择环节吧！"
    conversation_log["stage_1"]["summary"] = {
        "ai": ai_message,
        "user": "",
        "collected_fields": list(collected_fields)
    }
    save_to_file(conversation_log)
    print("\n🌟 阶段一完成！已保存对话记录，接下来进入阶段二！")
    return conversation_log, history

def run_stage_two(api_key, conversation_log, history):
    if not conversation_log or not history:
        print("❌ 阶段一未完成，无法进入阶段二！")
        return None, None

    print("\n🌟 进入阶段二（情境化精准定位）\n")

    history.append({"role": "system", "content": STAGE_TWO_PROMPT})
    print(f"\n👩 AI：{STAGE_TWO_INTRO}")

    for question in STAGE_TWO_QUESTIONS:
        q_text = question["question"]
        options = question["options"]
        print(f"\n👩 AI：{q_text}")
        for key, value in sorted(options.items()):  # 按 A/B/C/D/E 顺序
            print(f"{key}. {value}")

        while True:
            user_input = input("👤 你的选择（输入 A/B/C/D/E 或其他描述）：").strip().upper()
            if user_input in options or user_input.startswith("其他"):
                break
            print("⚠️ 请输入 A/B/C/D/E 或以‘其他’开头描述！")

        # 保存选项编号和完整内容
        answer_text = options.get(user_input, user_input) if user_input in options else user_input
        conversation_log["stage_2"][question["id"]] = {
            "question": q_text,
            "answer": user_input,
            "answer_text": answer_text
        }

        print(f"\n👩 AI：{STAGE_TWO_RESPONSE}")

        history.append({"role": "assistant", "content": f"{q_text}\n选项: {options}\n用户选择: {user_input}"})
        history.append({"role": "user", "content": user_input})

    save_to_file(conversation_log)
    print("\n🌟 阶段二完成！已保存对话记录，接下来进入阶段三！")
    return conversation_log, history

def run_stage_three(api_key, conversation_log, history):
    if not conversation_log or not history:
        print("❌ 阶段二未完成，无法进入阶段三！")
        return None, None

    print("\n🌟 进入阶段三（深入信息收集）\n")

    json_data = conversation_log  # 使用当前 conversation_log 作为 JSON 数据
    history.append({"role": "system", "content": STAGE_THREE_PROMPT})
    print(f"\n👩 AI：{STAGE_THREE_INTRO}")

    max_rounds = 5
    api_call_count = 0
    fuzzy_count = 0
    asked_questions = set()

    for round_num in range(max_rounds):
        # 动态生成问题
        prompt = f"""
        以下是用户的 JSON 数据（阶段一和阶段二）：
        {json.dumps(json_data, ensure_ascii=False, indent=2)}

        当前轮次：{round_num + 1}
        已问问题：{list(asked_questions)}

        请基于 JSON 数据和当前轮次，生成一个开放式问题，挖掘用户穿搭的深层动机、独特经历或潜在资源。
        问题要求：
        - 仅生成一个问题，聚焦以下主题（按轮次顺序，灵活调整以贴合用户背景）：
          - 轮次 1：难忘的穿搭时刻（例如“描述一次你觉得自己穿搭特别自信的时刻”）。
          - 轮次 2：理想的穿搭风格（例如“如果预算或他人期待不是问题，你最想尝试的穿搭风格是怎样的？”）。
          - 轮次 3：购物决策因素（例如“你在挑选衣服时最看重什么？比如价格、品质、便捷性？”）。
          - 轮次 4：场合形象期待（例如“在重要场合如演讲或聚会，你希望穿搭传递怎样的第一印象？”）。
          - 轮次 5：穿搭顾虑或期待（例如“有没有穿搭上的顾虑或特别期待，比如肤色搭配、配饰选择？”）。
        - 确保问题与已问问题（{list(asked_questions)}）不重复。
        - 语气温暖、共情，贴合用户背景（如性别、职业、社交需求）。
        - 避免重复阶段一二内容（如预算、搭配时间）。

        返回严格的 JSON 格式（无多余字符），包含：
        - question_id: 问题ID（如 question_1, question_2）
        - question: 生成的单个问题
        - response: 温柔的回应（若 round_num < 5，包含下一问题提示；若 round_num = 5，包含总结）
        - terminate: 是否终止（false 除非用户明确拒绝或连续两次模糊回答）

        示例：
        {{
          "question_id": "question_1",
          "question": "可以分享一次你觉得自己穿搭特别自信的时刻吗？比如当时的场合、衣服和感受？",
          "response": "好的，这让我更了解你的喜好啦！接下来我们继续聊聊其他细节～",
          "terminate": false
        }}
        """
        api_call_count += 1
        question_info = call_deepseek(prompt, history, api_key)

        if "余额不足" in question_info or "402" in question_info:
            print("⚠️ DeepSeek API 余额不足，请充值后重试！")
            logger.error("DeepSeek API 余额不足")
            return None, None

        # 清理 API 响应，确保纯 JSON
        question_info = re.sub(r'^```json\n|```$', '', question_info).strip()
        try:
            info = json.loads(question_info)
            q_id = info.get("question_id", f"question_{round_num + 1}")
            q_text = info.get("question", "可以分享一次你觉得自己穿搭特别自信的时刻吗？比如当时的场合、衣服和感受？")
            ai_response = info.get("response", STAGE_THREE_RESPONSE)
            terminate = info.get("terminate", False)
        except json.JSONDecodeError as e:
            print(f"⚠️ API 返回非 JSON 格式：{question_info}")
            logger.error(f"JSON Decode Error: {str(e)}")
            q_id = f"question_{round_num + 1}"
            q_text = "可以分享一次你觉得自己穿搭特别自信的时刻吗？比如当时的场合、衣服和感受？"
            ai_response = STAGE_THREE_RESPONSE
            terminate = False

        # 验证只输出一个问题
        if "\n" in q_text and "比如" not in q_text:
            print(f"⚠️ API 返回多个问题，仅保留第一个：{q_text.split('\n')[0]}")
            q_text = q_text.split('\n')[0]

        # 检查问题是否重复
        if q_text in asked_questions:
            print(f"⚠️ 检测到重复问题：{q_text}，生成默认问题")
            q_text = f"可以分享一下你在穿搭上还有什么特别的期待或顾虑吗？比如对颜色、版型或场合的考虑？"

        asked_questions.add(q_text)

        # 输出问题并等待用户输入
        print(f"\n👩 AI：{q_text}")
        user_input = input("👤 你：").strip()
        if not user_input:
            user_input = "用户未提供具体回答"

        # 保存问题
        conversation_log["stage_3"][q_id] = {
            "question": q_text,
            "user": user_input
        }

        # 检测终止信号
        termination_signals = ["算了", "不用", "没有了", "干嘛", "别问了", "不想说了", "够了", "？", "回答哪一个？",
                               "你问的是哪个问题？"]
        if any(signal.lower() in user_input.lower() for signal in termination_signals):
            fuzzy_count += 1
            if fuzzy_count >= 2 or user_input.lower() in ["算了", "不用", "没有了", "干嘛", "别问了", "不想说了",
                                                          "够了"]:
                ai_message = "好的，我已经了解了你的需求！(温暖微笑) 接下来我们可以进一步分析你的肤色，打造更适合的形象！"
                conversation_log["stage_3"]["summary"] = {
                    "ai": ai_message,
                    "user": user_input
                }
                save_to_file(conversation_log)
                print(f"\n🌟 阶段三完成！已保存对话记录，API 调用次数：{api_call_count}")
                return conversation_log, history
            else:
                ai_message = f"抱歉，我没太明白～可以具体说说你对{q_text.split('？')[0].split('你')[-1]}的想法吗？"
                conversation_log["stage_3"][q_id]["clarification"] = {
                    "ai": ai_message,
                    "user": ""
                }
                print(f"\n👩 AI：{ai_message}")
                user_input = input("👤 你：").strip()
                if not user_input:
                    user_input = "用户未提供具体回答"
                conversation_log["stage_3"][q_id]["clarification"]["user"] = user_input
                fuzzy_count += 1
                if fuzzy_count >= 2:
                    ai_message = "好的，我已经了解了你的需求！(温暖微笑) 接下来我们可以进一步分析你的肤色，打造更适合的形象！"
                    conversation_log["stage_3"]["summary"] = {
                        "ai": ai_message,
                        "user": user_input
                    }
                    save_to_file(conversation_log)
                    print(f"\n🌟 阶段三完成！已保存对话记录，API 调用次数：{api_call_count}")
                    return conversation_log, history

        # 输出回应
        print(f"\n👩 AI：{ai_response}")

        history.append({"role": "assistant", "content": q_text})
        history.append({"role": "user", "content": user_input})

        # 检查终止条件
        if terminate or round_num == max_rounds - 1:
            ai_message = "感谢你的详细分享！(温暖微笑) 接下来我们可以进一步分析你的肤色，打造更适合的形象！"
            conversation_log["stage_3"]["summary"] = {
                "ai": ai_message,
                "user": user_input
            }
            save_to_file(conversation_log)
            print(f"\n🌟 阶段三完成！已保存对话记录，API 调用次数：{api_call_count}")
            return conversation_log, history

    ai_message = "感谢你的详细分享！(温暖微笑) 接下来我们可以进一步分析你的肤色，打造更适合的形象！"
    conversation_log["stage_3"]["summary"] = {
        "ai": ai_message,
        "user": ""
    }
    save_to_file(conversation_log)
    print(f"\n🌟 阶段三完成！已保存对话记录，API 调用次数：{api_call_count}")
    return conversation_log, history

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

    save_to_file(conversation_log)  # 确保在阶段四后保存
    return conversation_log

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

def main():
    DEEPSEEK_API_KEY = "sk-f9ce8973572c423685e12cd9df8534ae"
    ARK_API_KEY = os.environ.get("ARK_API_KEY", "d6991184-c782-4142-b24b-df4bb7300400")  # 默认使用你的 API Key

    if DEEPSEEK_API_KEY == "YOUR_API_KEY_HERE":
        print("❌ 请在 main.py 中设置有效的 DeepSeek API Key！")
        return

    # 确保 test_images 目录存在
    if not os.path.exists("test_images"):
        os.makedirs("test_images")

    # 运行所有阶段
    conversation_log, history = run_stage_one(DEEPSEEK_API_KEY)
    if conversation_log and history:
        conversation_log, history = run_stage_two(DEEPSEEK_API_KEY, conversation_log, history)
        if conversation_log and history:
            conversation_log, history = run_stage_three(DEEPSEEK_API_KEY, conversation_log, history)
            if conversation_log:
                conversation_log = run_stage_four(ARK_API_KEY, conversation_log)
                if conversation_log["stage_4"].get("error"):
                    print("\n⚠️ 阶段四有错误，但已保存所有阶段数据！")
                else:
                    print("\n🌟 阶段四完成！已保存肤色检测结果！")
                conversation_log = run_stage_five(ARK_API_KEY, conversation_log)  # 使用 ARK_API_KEY
                if conversation_log["stage_5"].get("error"):
                    print("\n⚠️ 阶段五有错误，但已保存所有阶段数据！")
                else:
                    print("\n🌟 所有阶段完成！已保存完整对话记录和报告！")
                save_to_file(conversation_log)

if __name__ == "__main__":
    main()