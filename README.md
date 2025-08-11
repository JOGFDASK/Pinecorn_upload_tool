# 農業資料PDF ベクトルデータベース化システム

このシステムは、農業関連のPDF資料をPineconeベクトルデータベースにアップロードして、効率的な検索を可能にするためのツールです。

## 📁 ファイル構成

```
Pinecornアップロード用/
├── アップロード用/          # PDFファイルを格納するフォルダ（.gitignoreで除外）
├── summary.json作成.py      # PDFからテキスト抽出してJSON作成
├── dataupload.py           # セキュアなアップロードスクリプト（環境変数対応）
├── requirements.txt        # 必要なライブラリ一覧
├── env_example.txt         # 環境変数設定テンプレート
├── .gitignore              # Git除外設定
├── summary.json           # 生成される中間ファイル（.gitignoreで除外）
└── README.md              # このファイル
```

## 🚀 セットアップ手順

### 1. 必要なライブラリのインストール

```bash
pip install -r requirements.txt
```

### 2. APIキーの設定

#### 方法A: 直接設定（開発・テスト用）

`dataupload.py`の以下の箇所にAPIキーを設定してください：

```python
# === APIキーをハードコード（短期間利用用／セキュリティ注意） ===
OPENAI_API_KEY = "your-openai-api-key-here"
PINECONE_API_KEY = "your-pinecone-api-key-here"
```

#### 方法B: 環境変数使用（本番環境推奨）

1. `env_example.txt`を`.env`にコピー：
   ```bash
   cp env_example.txt .env
   ```

2. `.env`ファイルにAPIキーを設定：
   ```
   OPENAI_API_KEY=your-openai-api-key-here
   PINECONE_API_KEY=your-pinecone-api-key-here
   ```

3. スクリプトを実行：
   ```bash
   python dataupload.py
   ```

**⚠️ セキュリティ注意**: 本番環境では必ず環境変数を使用してください。

### 3. PDFファイルの配置

`アップロード用`フォルダに処理したいPDFファイルを配置してください。

**注意**: 大きなPDFファイル（100MB以上）はGitHubにアップロードされません。ローカル環境でのみ使用してください。

## 📋 実行手順

### Step 1: PDFからテキスト抽出とJSON作成

```bash
python summary.json作成.py
```

**処理内容**:
- `アップロード用`フォルダ内のPDFファイルを読み込み
- PyPDF2を使用してテキストを抽出
- `summary.json`ファイルを生成

**出力例**:
```
[INFO] 処理中: 01_共通編.pdf
[INFO] 処理中: 02_水稲編.pdf
...
[INFO] 24 件の資料を summary.json にまとめました。
```

### Step 2: ベクトル化とPineconeアップロード

```bash
python dataupload.py
```

**処理内容**:
- `summary.json`を読み込み
- OpenAIの埋め込みモデルでベクトル化
- Pineconeにアップロード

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
- 使用モデル: `text-embedding-ada-002` (1536次元)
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
  "sum": "PDFから抽出されたテキスト内容"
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
