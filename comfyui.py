import json
import os
import random
import time
import uuid
import requests
from PIL import Image
from io import BytesIO
import urllib.request
from datetime import datetime

# ComfyUI 服务器地址
server_address = "192.168.235.94:8000"
client_id = str(uuid.uuid4())

# 输入和输出文件夹
input_folder = "input"
output_folder = "output"
os.makedirs(output_folder, exist_ok=True)

# 子文件夹
model_folder = os.path.join(input_folder, "model")
top_folder = os.path.join(input_folder, "top")
bottom_folder = os.path.join(input_folder, "bottom")

# 工作流文件
workflow_file = "catvton_example.json"

# 加载工作流
with open(workflow_file, 'r', encoding='utf-8') as f:
    prompt = json.load(f)

# 上传图片到 ComfyUI
def upload_image(input_path):
    try:
        with open(input_path, 'rb') as file:
            files = {
                'image': (os.path.basename(input_path), file),
                'type': (None, 'input'),
                'overwrite': (None, 'true')
            }
            response = requests.post(f"http://{server_address}/upload/image", files=files)
            response.raise_for_status()
            print(f"成功上传图片: {input_path}")
            return response.json()
    except Exception as e:
        print(f"上传图片 {input_path} 失败: {e}")
        raise

# 队列任务
def queue_prompt(prompt, client_id):
    try:
        p = {"prompt": prompt, "client_id": client_id}
        data = json.dumps(p).encode('utf-8')
        req = urllib.request.Request(f"http://{server_address}/prompt", data=data, headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req) as response:
            return json.loads(response.read())
    except Exception as e:
        print(f"队列任务失败: {e}")
        raise

# 获取历史记录
def get_history(prompt_id):
    try:
        with urllib.request.urlopen(f"http://{server_address}/history/{prompt_id}") as response:
            return json.loads(response.read())
    except Exception as e:
        print(f"获取历史记录失败: {e}")
        raise

# 获取图片
def get_image(filename, subfolder, folder_type):
    try:
        data = {"filename": filename, "subfolder": subfolder, "type": folder_type}
        url_values = urllib.parse.urlencode(data)
        with urllib.request.urlopen(f"http://{server_address}/view?{url_values}") as response:
            return response.read()
    except Exception as e:
        print(f"获取图片 {filename} 失败: {e}")
        raise

# 检查输入文件夹和文件
if not os.path.exists(model_folder) or not os.path.exists(top_folder) or not os.path.exists(bottom_folder):
    raise FileNotFoundError("请确保 input 文件夹中包含 model、top 和 bottom 子文件夹")

# 获取模特图片（只应有一个文件）
model_images = [f for f in os.listdir(model_folder) if f.endswith(('.png', '.jpg'))]
if len(model_images) != 1:
    raise ValueError(f"model 文件夹应只包含一张图片，当前包含 {len(model_images)} 张")
model_image = os.path.join(model_folder, model_images[0])

# 获取 top 和 bottom 文件夹中的图片列表
top_images = [f for f in os.listdir(top_folder) if f.endswith(('.png', '.jpg'))]
bottom_images = [f for f in os.listdir(bottom_folder) if f.endswith(('.png', '.jpg'))]

# 确保 top 和 bottom 图片数量相等
if len(top_images) != len(bottom_images):
    raise ValueError(f"top 文件夹 ({len(top_images)} 张图片) 和 bottom 文件夹 ({len(bottom_images)} 张图片) 的图片数量不一致，请确保一一对应")

# 上传模特图片（仅一次）
upload_image(model_image)
prompt["2"]["inputs"]["image"] = model_images[0]

# 遍历 top 和 bottom 图片，逐一配对运行
for top_img, bottom_img in zip(top_images, bottom_images):
    print(f"处理配对: {top_img} 和 {bottom_img}")

    # 上传上衣和裤子图片
    top_image_path = os.path.join(top_folder, top_img)
    bottom_image_path = os.path.join(bottom_folder, bottom_img)
    upload_image(top_image_path)
    upload_image(bottom_image_path)

    # 设置工作流中的图片文件名
    prompt["21"]["inputs"]["image"] = top_img
    prompt["27"]["inputs"]["image"] = bottom_img

    # 设置随机种子
    prompt["1"]["inputs"]["seed"] = random.randint(1, 2**64 - 1)
    prompt["29"]["inputs"]["seed"] = random.randint(1, 2**64 - 1)

    # 使用时间戳作为文件名
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    prompt["32"]["inputs"]["filename_prefix"] = f"final_output_{timestamp}"

    # 执行任务
    prompt_info = queue_prompt(prompt, client_id)
    prompt_id = prompt_info['prompt_id']
    print(f"任务已加入队列，Prompt ID: {prompt_id}")

    # 等待任务完成
    while True:
        history = get_history(prompt_id)
        if history:
            break
        print(f"等待任务 {prompt_id} 完成...")
        time.sleep(1)

    # 获取并保存输出图片
    output_images = {}
    for node_id in history[prompt_id]['outputs']:
        node_output = history[prompt_id]['outputs'][node_id]
        if 'images' in node_output:
            images_output = []
            for image in node_output['images']:
                image_data = get_image(image['filename'], image['subfolder'], image['type'])
                images_output.append(image_data)
            output_images[node_id] = images_output

    # 保存最终输出
    save_node_id = "32"
    if save_node_id in output_images:
        for idx, image_data in enumerate(output_images[save_node_id]):
            image = Image.open(BytesIO(image_data))
            output_path = os.path.join(output_folder, f"final_output_{timestamp}_{idx}.png")
            image.save(output_path)
            print(f"保存最终图片到 {output_path}")
    else:
        print(f"未找到输出图片（Prompt ID: {prompt_id}），请检查工作流或服务器状态")