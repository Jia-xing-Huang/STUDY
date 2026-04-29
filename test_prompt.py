import os
from openai import OpenAI
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()
client = OpenAI(api_key=os.getenv("DEEPSEEK_API_KEY"), base_url="https://api.deepseek.com")

def test_socratic_prompt(text):
    print(f"正在测试节点内容: {text}...")
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "你是一个苏格拉底式的助教。根据用户提供的知识点，提一个引导性的问题，帮助学生思考，不要直接给出解释。确保问题简短有力。"},
                {"role": "user", "content": text}
            ]
        )
        print("\n--- AI 生成的引导问题 ---")
        print(response.choices[0].message.content)
        print("--------------------------")
    except Exception as e:
        print(f"调用失败: {e}")

if __name__ == '__main__':
    # 你可以修改这里的文字来测试不同效果
    test_socratic_prompt("城市规划中的容积率定义")
