import requests
from bs4 import BeautifulSoup
import os
import urllib.request

# 设置请求URL
url = "https://www.amazon.com/s?k=白色衬衫"

# 设置请求头
headers = {
    "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
    "accept-encoding": "gzip, deflate, br, zstd",
    "accept-language": "zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6,zh-TW;q=0.5",
    "cache-control": "max-age=0",
    "cookie": 'session-id=132-1591422-4212154; i18n-prefs=USD; ubid-main=133-4512369-5949036; lc-main=en_US; at-main=Atza|IwEBIIQqb9--YOTivtKhErUcBMJ2zUMQq412ByS5PymkwCUIem0A-ziJMwkVSqFs3KVKy4uTO-dKBFCcQNUIgjw1_QGZC6Pm7i4CHGGKjln-8KwNtT_NhuZ2E5kbsmAf3-3O6eJNaY5rxYcVEMeda6VhPtn5VGHl7uHqw8JB0XBa5gTpKziWU7Zu4Sjp7j8_i2MCkAnMlxJFxrnPabuiBQUQ5OurbSkXoiy-zPV2oMGxw1BczQ; sess-at-main="2eYh/iY7zqmZdrwIuW4q32+ECw2WGRezYXZbquEsueQ="; sst-main=Sst1|PQHfUkvBc_9hDHtgJdEftMDwCaD3ughnkKJ2U8wKWHsiJyYory7JEDJp-tuhSy2kddJTuW72rhqdcagbSnYEaX3VA0bAV26P6hMpGjh4pE2joCBUIFXzaGuYZt5HABJnP3jAq7fpmU3scdZbfbrCetqemoCfVxeEfCN6zyWyaMA2AUNsSGDehfdqeq83yF2FRN1FMpad6rYXCadYGpIhDsPJjYc2P23tjEmFjzjGzePVgV4qZzigJN23YrM_w8O90B79N3yWPhZMXaZjb7i0BXQcFwaJ-KLX3JvAXNLQPNnfIsQ; session-id-time=2082787201l; skin=noskin; sp-cdn="L5Z9:GB"; session-token=nRwHx4LouViKtmrQwUz88taRE5SmZ78yqccZHhxxTvpz9pJyA3h0Dc5eHY5ulZGq3kLzsQVYSH7JdYlHUfJZP0aFA38ChkOCuSFINFbfkCdhjbgohuXYHvx/JekijtfirpdZhOwK8r5i0x//jslNWNVV5bTdT2XLH0kd5okUWjM85cCjlkrL3M74VduUgLDgfwVnvHerNI7iaj2yil/FB5NltBaNfryZQ0b9C5G9PZXkTr4SYq9x+COPxrkxMMCZgEUnEu4sEi22oW/ORJJVR9+ZK19wdDXlqpI5U9Sbvz67vRx3XdSUZUcCPsKJF9iTGziyuFLFPHP1DlcSS83kzP5FvL8Zs8wUuq8K4Kftby8RF7M9TP8e8SAe9/OiRe; x-main="UQu@A0NRS09sVlQ6GIVj7k8Nb?TOws1Wln1xNXleSYk5S1RgllIJUCdcTVvL3C8@"; csm-hit=tb:9QADY37VX5FQT0CN96P5+s-A0JDA0B077334C122XFP|1755484894505&t:1755484894505&adb:adblk_no; rxc=AGZS4tcPSLt7TxsA8rE',
    "device-memory": "8",
    "downlink": "5.45",
    "dpr": "2",
    "ect": "4g",
    "priority": "u=0, i",
    "rtt": "150",
    "sec-ch-device-memory": "8",
    "sec-ch-dpr": "2",
    "sec-ch-ua": '"Not;A=Brand";v="99", "Microsoft Edge";v="139", "Chromium";v="139"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "sec-ch-ua-platform-version": '"15.0.0"',
    "sec-fetch-dest": "document",
    "sec-fetch-mode": "navigate",
    "sec-fetch-site": "same-origin",
    "sec-fetch-user": "?1",
    "upgrade-insecure-requests": "1",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36 Edg/139.0.0.0",
    "viewport-width": "604"
}

try:
    # 发送GET请求
    response = requests.get(url, headers=headers, timeout=10)

    # 检查响应状态码
    if response.status_code == 200:
        # 解析HTML内容
        soup = BeautifulSoup(response.text, 'html.parser')

        # 定位到所有 role="listitem" 的元素
        list_items = soup.find_all(attrs={"role": "listitem"})

        # 存储图片链接
        image_urls = []

        for item in list_items:
            # 在每个 listitem 中查找 img.s-image
            img_tag = item.select_one('img.s-image')
            if img_tag and img_tag.get('src'):
                image_urls.append(img_tag['src'])

        # 创建保存图片的目录
        save_dir = os.path.join('input', 'top')
        os.makedirs(save_dir, exist_ok=True)

        # 下载并保存图片
        if image_urls:
            print("开始下载商品图片：")
            for idx, url in enumerate(image_urls, 1):
                try:
                    # 生成文件名
                    file_name = f"image_{idx}.jpg"
                    file_path = os.path.join(save_dir, file_name)

                    # 下载图片
                    urllib.request.urlretrieve(url, file_path)
                    print(f"{idx}. {file_name} 下载成功")
                except Exception as e:
                    print(f"{idx}. 下载 {url} 失败: {e}")
        else:
            print("未找到任何商品图片链接（role='listitem' 或 img.s-image）。")
    else:
        print(f"请求失败，状态码: {response.status_code}")

except requests.exceptions.RequestException as e:
    print(f"请求出错: {e}")