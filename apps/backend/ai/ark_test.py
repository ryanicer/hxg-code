import os
from openai import OpenAI

client = OpenAI(
    base_url=os.environ.get('ARK_BASE_URL'),
    api_key=os.environ.get('ARK_API_KEY')
)

try:
    completion = client.chat.completions.create(
        model=os.environ.get('ARK_LLM_MODEL'),
        messages=[{"role": "user", "content": "测试"}]
    )
    print('测试成功:', completion.choices[0].message.content)
except Exception as e:
    print('测试失败:', str(e))
