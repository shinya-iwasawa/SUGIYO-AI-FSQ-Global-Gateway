import os
from google import genai

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("エラー: GEMINI_API_KEY がセットされていません。")
else:
    client = genai.Client(api_key=api_key)
    print("--- 利用可能な全モデル名 ---")
    try:
        # フィルターをかけずに名前だけを出す
        for m in client.models.list():
            print(m.name)
    except Exception as e:
        print(f"エラーが発生しました: {e}")
    print("----------------------------")