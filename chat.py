import os
from dotenv import load_dotenv
from openai import OpenAI

# 加载 .env 中的环境变量
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")
base_url = os.getenv("OPENAI_BASE_URL")
model_name = os.getenv("MODEL_NAME")

if not api_key:
    raise ValueError("未找到 OPENAI_API_KEY，请检查 .env 文件")

client = OpenAI(
    api_key=api_key,
    base_url=base_url
)

def ask_llm(
    question: str,
    system_prompt: str = "你是一名高中家教辅助老师，回答要清晰、准确、适合高中生理解。",
) -> str:
    response = client.with_options(timeout=30.0, max_retries=0).chat.completions.create(
        model=model_name,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": question
            }
        ],
        temperature=0.3
    )

    content = response.choices[0].message.content if response.choices else None
    if not content:
        raise ValueError("模型返回了空内容")
    return content

if __name__ == "__main__":
    question = input("请输入你的问题：")
    answer = ask_llm(question)
    print("\nAI 回答：")
    print(answer)
