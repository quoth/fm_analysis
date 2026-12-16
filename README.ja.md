# FM Analysis

[English](README.md) | **日本語**

Python・Streamlit・Plotly・Apache ECharts で構築された Football Manager セーブデータ分析ダッシュボードです。リーグ順位表の確認、クラブ成績の比較（散布図・Savant風パーセンタイル・シーズン推移）、リーグ全体のプレースタイル比較、選手パーセンタイルレーダーチャートをインタラクティブに分析できます。

---

## ステップ 1: `uv` をインストールする

このプロジェクトでは Python 本体と必要なライブラリを自動管理するために **[uv](https://docs.astral.sh/uv/)** を使用しています。事前に手動で Python をインストールする必要はありません。`uv` がこのプロジェクトに必要な Python バージョン（`3.14`）を自動でダウンロードします。

詳しい手順は公式インストールガイドも参照してください：
- **[uv 公式インストールガイド（macOS / Windows / Linux）](https://docs.astral.sh/uv/getting-started/installation/)**

### macOS (OSX)

**ターミナル（Terminal）** アプリを開き、以下のいずれかのコマンドを実行してください：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

[Homebrew](https://brew.sh/) を利用している場合はこちらでもインストールできます：

```bash
brew install uv
```

### Windows

**PowerShell** を開き、以下のいずれかのコマンドを実行してください：

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

`winget` を利用する場合はこちらでもインストールできます：

```powershell
winget install --id=astral-sh.uv -e
```

### インストールの確認

ターミナル / PowerShell を**一度閉じて開き直し**、以下のコマンドで `uv` が使えることを確認します：

```bash
uv --version
```

`uv 0.x.x` のようなバージョン番号が表示されれば準備完了です。

---

## ステップ 2: 依存ライブラリをインストールする

ターミナル / PowerShell でプロジェクトフォルダに移動し、`uv sync` を実行します：

```bash
cd fm_analysis
uv sync
```

ローカルの仮想環境（`.venv`）が自動作成され、必要な Python 本体と依存ライブラリ（`fmsave`・`streamlit`・`plotly`・`pandas` など）が一括でインストールされます。

---

## ステップ 3: アプリケーションを起動する

以下のコマンドで Streamlit ダッシュボードを起動します：

```bash
uv run streamlit run src/app.py
```

自動的にブラウザが開き、**http://localhost:8501** が表示されます（開かない場合は手動でブラウザに URL を入力してください）。

- **初回読み込みについて:** 最初にコンペティションを選択した際、`.fm` セーブファイルの解析に 20〜30 秒ほどかかります。2 回目以降はキャッシュされるため、リーグやグラフの切り替えは高速に動作します。
- **アプリの終了方法:** ターミナル / PowerShell 上で `Ctrl + C` を押してください。

---

## 自分の Football Manager セーブファイルを使う場合

デフォルトではサンプルのセーブファイル `data/example_26_27.fm` を読み込みます。

ご自身の `.fm` セーブファイルを指定して起動する場合は、引数にファイルパスを渡します：

**macOS (OSX):**

```bash
uv run streamlit run src/app.py "$HOME/Library/Application Support/Sports Interactive/Football Manager 27/games/your_save.fm"
```

**Windows (PowerShell):**

```powershell
uv run streamlit run src/app.py "$env:USERPROFILE\Documents\Sports Interactive\Football Manager 27\games\your_save.fm"
```

※ `your_save.fm` は実際のセーブファイル名に置き換えてください。

---

## トラブルシューティング

- **`uv: command not found` / `'uv' は認識されていません` と表示される場合**: `uv` インストール後にターミナル / PowerShell を再起動し、`PATH` の変更を反映させてください。
- **ポート `8501` がすでに使用中の場合**: 別のポート番号を指定して起動してください：
  ```bash
  uv run streamlit run src/app.py --server.port 8502
  ```
- **最新コードを取得した後にライブラリを更新したい場合**: 再度 `uv sync` を実行してください。
