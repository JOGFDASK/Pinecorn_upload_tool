import json
import numpy as np
import re
import uuid
import time
import openai
from pinecone import Pinecone
from openai import OpenAI
import os
from dotenv import load_dotenv

# 環境変数を読み込み（.env を優先して上書き）
load_dotenv(override=True)

# === 環境変数からAPIキーを取得（セキュア） ===
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "nougyo01")
PINECONE_CLOUD = os.getenv("PINECONE_CLOUD", "aws")
PINECONE_REGION = os.getenv("PINECONE_REGION", "us-east-1")
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "10"))
MAX_TEXT_LENGTH = int(os.getenv("MAX_TEXT_LENGTH", "2000"))

# APIキーの検証
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY が設定されていません。.envファイルを確認してください。")
if not PINECONE_API_KEY:
    raise ValueError("PINECONE_API_KEY が設定されていません。.envファイルを確認してください。")

client = OpenAI(api_key=OPENAI_API_KEY)
openai.api_key = OPENAI_API_KEY

# Pineconeの設定
pc = Pinecone(api_key=PINECONE_API_KEY)

# 既存のインデックスを削除（存在する場合）
try:
    pc.delete_index(PINECONE_INDEX_NAME)
    print(f"既存のインデックス '{PINECONE_INDEX_NAME}' を削除しました。")
    time.sleep(5)  # 削除完了を待つ
except Exception as e:
    print(f"インデックス削除エラー（存在しない可能性）: {e}")

# 新しいインデックスを作成（1536次元）
try:
    pc.create_index(
        name=PINECONE_INDEX_NAME,
        dimension=1536,  # text-embedding-ada-002の次元
        metric="cosine",
        spec={
            "serverless": {
                "cloud": PINECONE_CLOUD,
                "region": PINECONE_REGION
            }
        }
    )
    print(f"新しいインデックス '{PINECONE_INDEX_NAME}' を作成しました。")
    time.sleep(10)  # 作成完了を待つ
except Exception as e:
    print(f"インデックス作成エラー: {e}")

index = pc.Index(PINECONE_INDEX_NAME)

# Pineconeで使用できるASCII IDのみ許容するためのサニタイズ関数
def sanitize_chunk_id(value: str) -> str:
    return re.sub(r'[^\x00-\x7f]', 'x', value)

# UTF-8エンコードを確認・修正する関数
def sanitize_text(text):
    try:
        return text.encode("utf-8").decode("utf-8")
    except UnicodeEncodeError:
        return text.encode("utf-8", errors="ignore").decode("utf-8")

# 埋め込みの生成関数
def generate_embedding(text):
    response = client.embeddings.create(
        input=text,
        model="text-embedding-3-small"  # 1536次元のベクトル
    )
    return response.data[0].embedding

# ベクトル正規化関数
def normalize_vector(vector):
    norm = np.linalg.norm(vector)
    if norm != 0:
        return vector / norm
    return vector

# summary.jsonの読み込み
current_dir = os.path.dirname(os.path.abspath(__file__))
summary_path = os.path.join(current_dir, 'summary.json')
print("Trying to open:", summary_path)

with open(summary_path, 'r', encoding='utf-8') as file:
    data = json.load(file)

vectors = []
total_items = len(data)
print(f"Found {total_items} items in summary.json.")

# データからベクトルを生成
for i, item in enumerate(data, start=1):
    # 元の chunk_id
    original_chunk_id = item["chunk_id"]
    # PineconeにアップロードするためにASCII文字のみにサニタイズ
    sanitized_id = sanitize_chunk_id(original_chunk_id)

    description = sanitize_text(item["資料説明"])

    print(f"[{i}/{total_items}] Generating embedding for chunk_id: {original_chunk_id} (sanitized: {sanitized_id}) ...")

    embedding = generate_embedding(description)
    embedding = normalize_vector(embedding).tolist()

    vectors.append({
        # PineconeへのアップロードIDはASCII化したIDを使用
        "id": sanitized_id,
        "values": embedding,
        "metadata": {
            # メタデータには元のchunk_idと資料説明を保存
            "chunk_id": original_chunk_id,
            "sum": description,
            "file_name": item.get("file_name", "")
        }
    })

# Pineconeへのアップロード (設定可能なバッチサイズ)
try:
    for start_idx in range(0, len(vectors), BATCH_SIZE):
        end_idx = start_idx + BATCH_SIZE
        chunk = vectors[start_idx:end_idx]
        print(f"Uploading items {start_idx+1} through {min(end_idx, len(vectors))} of {len(vectors)} total...")
        index.upsert(vectors=chunk)
        print(f"Uploaded {len(chunk)} vectors.")

    print(f"\nAll done! Total {len(vectors)} vectors upserted to index '{PINECONE_INDEX_NAME}'.")
except Exception as e:
    print("データアップロード中にエラーが発生しました:", str(e))
