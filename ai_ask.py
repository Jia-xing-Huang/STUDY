import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# 初始化客户端（新版标准）
client = OpenAI(
    api_key=os.getenv("DEEPSEEK_API_KEY"),
    base_url="https://api.deepseek.com"
)

def ask_ai(node_text: str, node_label: str = None):
    # 构建提示词
    system_prompt = "你是一个苏格拉底式的助教。针对用户提供的知识点提一个启发性问题，不要直接给答案。"
    
    # 调用新版接口
    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"节点标签: {node_label}, 内容: {node_text}"}
        ]
    )
    return response.choices[0].message.content
