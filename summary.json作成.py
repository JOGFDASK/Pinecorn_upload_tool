import os
import json
import uuid
import PyPDF2
import re

# === 設定 ===
INPUT_FOLDER = "./アップロード用"  # まとめたい資料を入れるフォルダのパス
OUTPUT_FILE = "summary.json"  # 出力先ファイル

# === PDFからテキスト抽出関数 ===
def extract_text_from_pdf(file_path):
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text.strip()
    except Exception as e:
        print(f"[WARN] {os.path.basename(file_path)} のPDF読み込みに失敗: {e}")
        return ""

# === サマリー生成関数 ===
def create_summary_from_folder(folder_path):
    summary_list = []
    file_list = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f)) and f.lower().endswith('.pdf')]

    for file_name in file_list:
        file_path = os.path.join(folder_path, file_name)
        print(f"[INFO] 処理中: {file_name}")
        
        # PDFからテキストを抽出
        content = extract_text_from_pdf(file_path)
        
        if not content:
            print(f"[WARN] {file_name} からテキストを抽出できませんでした")
            continue

        # ファイル1つ分のレコードを生成（dataupload.pyと統一した構造）
        record = {
            "chunk_id": str(uuid.uuid4()),
            "資料説明": content[:2000]  # 長すぎる場合は先頭2000文字に制限
        }
        summary_list.append(record)

    return summary_list

if __name__ == "__main__":
    if not os.path.exists(INPUT_FOLDER):
        print(f"[ERROR] 入力フォルダが見つかりません: {INPUT_FOLDER}")
        exit(1)

    summaries = create_summary_from_folder(INPUT_FOLDER)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as out_file:
        json.dump(summaries, out_file, ensure_ascii=False, indent=2)

    print(f"[INFO] {len(summaries)} 件の資料を {OUTPUT_FILE} にまとめました。")
