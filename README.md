# 農業資料PDF ベクトルデータベース化システム

このシステムは、農業関連のPDF/Excel（.xlsx/.xlsm）資料をテキスト化し、Pineconeベクトルデータベースにアップロードして、効率的な検索を可能にするためのツールです。

## 📁 ファイル構成

```
Pinecornアップロード用/
├── アップロード用/          # 資料（PDF, XLSX, XLSM）を格納するフォルダ（.gitignoreで除外）
├── summary.json作成.py      # PDF/Excel からテキスト抽出して JSON 作成（pdfminer フォールバック対応）
├── dataupload.py           # セキュアなアップロードスクリプト（.env 環境変数対応）
├── requirements.txt        # 必要なライブラリ一覧
├── .gitignore              # Git除外設定
├── summary.json            # 生成される中間ファイル（.gitignoreで除外）
└── README.md               # このファイル
```

## 🚀 セットアップ手順

### 1. 必要なライブラリのインストール

```bash
pip install -r requirements.txt
```

### 2. APIキーの設定（.env を使用・推奨）

プロジェクト直下に `.env` を作成し、以下を記載してください。

```
OPENAI_API_KEY=your-openai-api-key-here
PINECONE_API_KEY=your-pinecone-api-key-here

# Pinecone インデックス設定（必要に応じて変更）
PINECONE_INDEX_NAME=nougyo01
PINECONE_CLOUD=aws
PINECONE_REGION=us-east-1

# 実行設定（任意）
BATCH_SIZE=10
MAX_TEXT_LENGTH=2000
```

`dataupload.py` は `load_dotenv(override=True)` により `.env` を優先して読み込みます。

実行:
```bash
python dataupload.py
```

**⚠️ セキュリティ注意**: `.env` は `.gitignore` 済みです。公開リポジトリに実キーを含めないでください。

### 3. 資料ファイル（PDF/Excel）の配置

`アップロード用` フォルダに処理したい資料ファイルを配置してください。
- 対応拡張子: `.pdf`, `.xlsx`, `.xlsm`

**注意**: 大きなPDFファイル（100MB以上）はGitHubにアップロードされません。ローカル環境でのみ使用してください。

## 📋 実行手順

### Step 1: 資料からテキスト抽出して JSON 作成

```bash
python summary.json作成.py
```

**処理内容**:
- `アップロード用` フォルダ内の PDF / XLSX / XLSM を読み込み
- PDF: PyPDF2 で抽出し、失敗・文字化け時は pdfminer.six にフォールバック
- Excel: openpyxl で全シート・全セルを走査してテキスト化
- `summary.json` を生成（各レコードには `chunk_id`, `資料説明`, `file_name` を格納）

**出力例**:
```
[INFO] 処理中: 01_共通編.pdf
[INFO] 処理中: 02_水稲編.pdf
...
[INFO] 24 件の資料を summary.json にまとめました。
```

### Step 2: ベクトル化と Pinecone へアップロード

```bash
python dataupload.py
```

**処理内容**:
- `summary.json` を読み込み
- OpenAI の埋め込みモデル `text-embedding-3-small`（1536次元）でベクトル化
- ベクトルを正規化して Pinecone にアップロード（メタデータに `chunk_id`, `sum`, `file_name` を保存）

**出力例**:
```
新しいインデックス 'nougyo01' を作成しました。
Found 24 items in summary.json.
[1/24] Generating embedding for chunk_id: ...
...
All done! Total 24 vectors upserted to index 'nougyo01'.
```

## ⚠️ 重要な注意点

### 1. Pineconeライブラリのバージョン問題

**問題**: `pinecone-client`と`pinecone`の混在によるエラー

**解決方法**:
```bash
# 古いライブラリを削除
pip uninstall pinecone-client -y

# 新しいライブラリをインストール
pip install pinecone
```

**エラーメッセージ例**:
```
Exception: The official Pinecone python package has been renamed from `pinecone-client` to `pinecone`
```

### 2. ベクトル次元の不一致

**問題**: 埋め込みモデルとPineconeインデックスの次元が合わない

**現在の設定**:
- 使用モデル: `text-embedding-3-small` (1536次元)
- Pineconeインデックス: 1536次元

**エラーメッセージ例**:
```
Vector dimension 3072 does not match the dimension of the index 1024
```

**解決方法**: `dataupload.py`でインデックスを自動的に再作成するように設定済み

### 3. PDFファイルの読み込みエラー

**問題**: 一部のPDFファイルでテキスト抽出が失敗

**対処方法**:
- エラーログを確認
- 問題のあるPDFファイルを手動で確認
- 必要に応じてPDFファイルを再作成

### 4. API制限とレート制限

**OpenAI API**:
- 埋め込み生成にはAPIコストが発生
- 大量のファイル処理時はレート制限に注意

**Pinecone API**:
- インデックス作成・削除には時間がかかる
- アップロード時のバッチサイズは10件に設定済み

## 🔧 トラブルシューティング

### よくあるエラーと解決方法

#### 1. インポートエラー
```
ModuleNotFoundError: No module named 'pinecone'
```
**解決**: `pip install pinecone`を実行

#### 2. API認証エラー
```
AuthenticationError: Invalid API key
```
**解決**: APIキーが正しく設定されているか確認

#### 3. インデックス作成エラー
```
Pinecone.create_index() missing 1 required positional argument: 'spec'
```
**解決**: 最新のPineconeライブラリを使用

#### 4. メモリ不足エラー
```
MemoryError: Unable to allocate array
```
**解決**: 大きなPDFファイルを分割するか、バッチサイズを小さくする

## 📊 処理結果の確認

### Pineconeコンソールでの確認

1. [Pinecone Console](https://app.pinecone.io/)にログイン
2. `nougyo01`インデックスを選択
3. ベクトル数とメタデータを確認

### メタデータ構造

各ベクトルには以下のメタデータが含まれます：
```json
{
  "chunk_id": "元のチャンクID",
  "sum": "PDF/Excelから抽出されたテキスト内容",
  "file_name": "元ファイル名（例: document.xlsx）"
}
```

## 🔄 再実行時の注意

### インデックスの再作成

既存のインデックスを削除して新しく作成する場合：
- `dataupload.py`は自動的に既存インデックスを削除して再作成
- 削除・作成には時間がかかるため、処理完了まで待機

### データの重複回避

同じデータを重複してアップロードしないよう注意：
- 既存のインデックスを確認してから実行
- 必要に応じて`summary.json`を削除して再生成

## 📞 サポート

問題が発生した場合は、以下を確認してください：

1. エラーメッセージの詳細
2. 使用しているライブラリのバージョン
3. APIキーの有効性
4. ネットワーク接続状況

## 📝 更新履歴

- 2025年8月: 初回作成
- Pineconeライブラリの最新版に対応
- エラーハンドリングの強化
- セキュアな環境変数対応版に統合
- GitHubリポジトリ対応（.gitignore追加）
- 2025年8月: Excel（.xlsx/.xlsm）対応、PDF抽出フォールバック（pdfminer）追加、`file_name` メタデータ追加、`.env` 優先読み込み、埋め込みモデルを `text-embedding-3-small` に更新
