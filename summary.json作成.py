import os
import json
import uuid
import PyPDF2
import re
from typing import List

# 追加: PDF抽出失敗時のフォールバック用
try:
    from pdfminer.high_level import extract_text as pdfminer_extract_text
except Exception:  # ランタイム未導入でも動作継続可能に
    pdfminer_extract_text = None

# 追加: Excel対応
try:
    from openpyxl import load_workbook
except Exception:
    load_workbook = None

# === 設定 ===
INPUT_FOLDER = "./アップロード用"  # まとめたい資料を入れるフォルダのパス
OUTPUT_FILE = "summary.json"  # 出力先ファイル

# === PDFからテキスト抽出関数 ===
def extract_text_from_pdf(file_path: str) -> str:
    # まずは PyPDF2 で試行
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            text_parts: List[str] = []
            for page in pdf_reader.pages:
                page_text = page.extract_text() or ""
                text_parts.append(page_text)
            text = "\n".join(text_parts).strip()
            if text:
                return text
    except Exception as e:
        print(f"[WARN] {os.path.basename(file_path)} のPDF読み込みに失敗 (PyPDF2): {e}")

    # フォールバック: pdfminer.six が利用可能なら使用
    if pdfminer_extract_text is not None:
        try:
            text = pdfminer_extract_text(file_path) or ""
            return text.strip()
        except Exception as e:
            print(f"[WARN] {os.path.basename(file_path)} のPDF読み込みに失敗 (pdfminer): {e}")

    return ""


# === Excel(xlsx/xlsm) からテキスト抽出関数 ===
def extract_text_from_excel(file_path: str) -> str:
    if load_workbook is None:
        print("[ERROR] openpyxl がインストールされていないため Excel を読めません。requirements.txt に openpyxl を追加し、インストールしてください。")
        return ""
    try:
        wb = load_workbook(filename=file_path, read_only=True, data_only=True)
        sheet_texts: List[str] = []
        for sheet in wb.worksheets:
            rows_text: List[str] = []
            for row in sheet.iter_rows(values_only=True):
                # None を空文字に変換し、タブ区切りで結合
                cells = [("" if v is None else str(v)) for v in row]
                # 行がすべて空ならスキップ
                if not any(cells):
                    continue
                rows_text.append("\t".join(cells).strip())
            if rows_text:
                sheet_block = f"[Sheet] {sheet.title}\n" + "\n".join(rows_text)
                sheet_texts.append(sheet_block)
        return "\n\n".join(sheet_texts).strip()
    except Exception as e:
        print(f"[WARN] {os.path.basename(file_path)} のExcel読み込みに失敗: {e}")
        return ""

# === サマリー生成関数 ===
def create_summary_from_folder(folder_path):
    summary_list = []
    # 対象拡張子: PDF, XLSX, XLSM（Excelの一時ファイル ~$.xxx は除外）
    targets = {'.pdf', '.xlsx', '.xlsm'}
    file_list = []
    for f in os.listdir(folder_path):
        if not os.path.isfile(os.path.join(folder_path, f)):
            continue
        if f.startswith('~$'):
            # Excelのロック/一時ファイルはスキップ
            continue
        ext = os.path.splitext(f)[1].lower()
        if ext in targets:
            file_list.append(f)

    for file_name in file_list:
        file_path = os.path.join(folder_path, file_name)
        print(f"[INFO] 処理中: {file_name}")
        
        ext = os.path.splitext(file_name)[1].lower()
        if ext == '.pdf':
            content = extract_text_from_pdf(file_path)
        else:  # .xlsx / .xlsm
            content = extract_text_from_excel(file_path)
        
        if not content:
            print(f"[WARN] {file_name} からテキストを抽出できませんでした")
            continue

        # ファイル1つ分のレコードを生成（dataupload.pyと統一した構造）
        record = {
            "chunk_id": str(uuid.uuid4()),
            "資料説明": content[:2000],  # 長すぎる場合は先頭2000文字に制限
            "file_name": file_name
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
