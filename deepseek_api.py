# deepseek_api.py
import requests
import json
import re
import os
import base64
from openai import OpenAI

def call_deepseek(prompt, history, api_key):
    url = "https://api.deepseek.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    messages = history + [{"role": "user", "content": prompt}]

    payload = {
        "model": "deepseek-chat",
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 500,
        "stream": False
    }

    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status()
        response_data = response.json()
        content = response_data["choices"][0]["message"]["content"]
        # 清理响应，去除 markdown 标记和不可见字符
        content = re.sub(r'^```json\n|```$', '', content).strip()
        content = content.replace("```json", "").replace("```", "").strip()
        return content
    except requests.exceptions.RequestException as e:
        if response.status_code == 402:
            return "余额不足：DeepSeek API 返回 402 错误，请检查账户余额！"
        return f"API 调用失败：{str(e)}"

def call_volcengine(api_key, prompt, image_path=None):
    client = OpenAI(
        base_url="https://ark.cn-beijing.volces.com/api/v3",
        api_key=api_key
    )

    if image_path:
        if not os.path.exists(image_path):
            return json.dumps({"error": "图片文件未找到"})
        if not image_path.lower().endswith(('.jpg', '.jpeg')):
            return json.dumps({"error": "仅支持 JPG/JPEG 格式"})
        if os.path.getsize(image_path) > 2 * 1024 * 1024:
            return json.dumps({"error": "图片大小超过 2MB"})

        with open(image_path, "rb") as image_file:
            base64_image = base64.b64encode(image_file.read()).decode('utf-8')

        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{base64_image}"
                        }
                    },
                    {"type": "text", "text": prompt}
                ]
            }
        ]
    else:
        messages = [{"role": "user", "content": prompt}]

    try:
        response = client.chat.completions.create(
            model="doubao-1-5-thinking-vision-pro-250428",
            messages=messages
        )
        content = response.choices[0].message.content
        # 确保返回 JSON 格式
        return content
    except Exception as e:
        return json.dumps({"error": f"模型处理失败：{str(e)}"})