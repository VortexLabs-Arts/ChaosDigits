🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · **日本語** · [中文](README.zh.md) · [한국어](README.ko.md) · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *この翻訳には誤りが含まれている可能性があります。基準となるのは[英語の README](README.md) です。修正は大歓迎です（[CONTRIBUTING.md](CONTRIBUTING.md)）。*

# 🎲 ChaosDigits

> **ワンクリックで重複しないコード**：クーポンコード、ライセンスキー、PIN コード、招待状、チケット、ID…
> すべてあなたのコンピューター（Windows、Linux、macOS）の中で完結します。アカウント不要、外部サーバーなし、インターネット不要。

![ChaosDigits のウィンドウと ASCII 水槽](docs/captures/fenetre-ja-linux.png)

ChaosDigits は **クーポンコード、ライセンス、招待状、チケット、ID** のためのツールです。**パスワード** にはパスワードマネージャー（Bitwarden、KeePass など）を使ってください。

| 言語メニュー | オプション | QR コード |
|---|---|---|
| ![言語メニュー](docs/captures/menu-langue-linux.png) | ![オプション](docs/captures/options-linux.png) | ![QR コード](docs/captures/qr-linux.png) |

| 英語 | フランス語 | アラビア語の `--web` |
|---|---|---|
| ![英語のウィンドウ](docs/captures/fenetre-en-linux.png) | ![フランス語のウィンドウ](docs/captures/fenetre-fr-linux.png) | ![アラビア語の --web ページ](docs/captures/web-ar.png) |

---

## 🚀 3ステップで使う

1. **ダウンロード**：**Releases** タブから `ChaosDigits.exe`（Windows）または `ChaosDigits-linux` を入手して、ダブルクリックします。
2. **テンプレートを選ぶ**：*数字*、*クーポン*、*ライセンスキー*、*PINコード*、*英字＋数字*、*覚えやすい*、*QRチケット*。
3. **「生成」をクリック**：すぐにコードが表示されます。コードをクリックするとコピーでき、**すべてコピー** / **保存**（テキスト、Excel 用 CSV、全 QR コードの .zip）も使えます。

ほかにやることはありません。ChaosDigits はシステムの言語で開き（10 言語、左上の 🌐 ボタン、選んだ言語は記憶されます）、乱数の準備をバックグラウンドで行います。

カードの後ろでは ASCII 文字でできた魚が泳いでいます（コードで描いた水槽で、画像は使っていません）。動かないウィンドウにしたい場合：**詳細 → エフェクト → なし**（記憶されます）、`python main.py --no-effects`、または `CHAOSDIGITS_EFFECTS=off`。

---

## 🧰 テンプレート

| テンプレート | 接頭辞 | 区切り文字 | 長さ | 例 |
|---|---|---|---|---|
| 数字 | （なし） | （なし） | 16 | `4821937560482193` |
| クーポン | `PROMO` | `-` | 5 | `PROMO-7K3P9` |
| ライセンスキー | （なし） | `-` | 20 | `7K3P9-QM4C2-HXR6T-WNF8J` |
| PINコード | （なし） | （なし） | 6 | `482193` |
| 英字＋数字 | （なし） | （なし） | 12 | `7K3P9QM4C2HX` |
| 覚えやすい | （なし） | `-` | 2 単語 | `blue-tiger-4821` |
| QRチケット | `TICKET` | `-` | 10 | `TICKET-7K3P9-QM4C2` ＋ QR コード |

---

## 🏷️ 接頭辞、区切り文字、長さ

メイン画面には 3 つのシンプルな入力欄があります：**接頭辞**（例：`PROMO`）、**区切り文字**（`-`、なし、スペース、`_`、`.`）、**長さ**。パターンは自動で組み立てられます：`PROMO` + `-` + 5 文字 = `PROMO-XXXXX`。`PROMO` を `SALE` に変えると、すべてが追従します。

右側には灰色の斜体で **例** が表示され、コードの見た目がわかります（`SALE-7K3P9`）。埋め草の文字はいつも同じで、この例そのものが生成されることはありません。

上級者向け：**オプション → カスタムパターン** でパターンを直接入力できます。`X` はランダムな文字、`#` は番号になり、それ以外はそのまま残ります。

| パターン | 結果の例 |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `INV-XXXXXX` | `INV-3PK7MQ` |

英字は大文字で、見間違いを防ぐため `0`、`O`、`1`、`I` は使いません。1 回の生成で作られるコードは必ずすべて異なります。**不適切な単語のフィルター**（初期状態で有効、オプション内）は、数字で書かれた場合（`0`=O、`1`=I、`3`=E、`4`=A、`5`=S）も含めて、悪い言葉になるコードを取り除きます。

---

## 🔢 連番

`#` は連続した番号になります：`LOT-####-XXXX` は `LOT-0001-7MMV`、`LOT-0002-CPB5`… となります。最初の番号は **オプション → 開始番号**（初期値 1）で選べます。

---

## 📱 QR コード

各コードには **QR** ボタンがあり、大きな QR コードと **PNGで保存** を表示します。**保存 → すべてのQRを .zip で** なら一度にすべて保存できます。*QRチケット* テンプレートでは、リストのすぐ横に QR コードが表示されます。QR エンコーダーと PNG の書き出しは純粋な Python で書かれています（ライブラリなし）。

---

## 🧠 覚えやすいコード

*覚えやすい* テンプレートは `blue-tiger-4821` のようなコードを作ります：簡単な単語 2〜3 個と数字 4 桁で、電話でも読み上げやすい形です。英単語約 600 語、フランス語約 600 語から、簡単で無難な単語を選んでいます。インターフェースがフランス語のときはフランス語の単語を使います。

---

## ✅ コードを確認する

**オプション → チェック文字を追加する** で、各コードの末尾に 1 文字が付きます（`EKL-7K3P-F`）。1 文字の打ち間違いや、隣り合う 2 文字の入れ替わりをすべて検出します。**オプション → コードを確認** は ✅ 有効 か ❌ 無効 を表示します。

**オプション → 一度出したコードを二度と出さない** は、小さなローカル記録（SQLite、ユーザーフォルダー内）を保持します。一度出したコードは再起動後も二度と出ません。**記録を消去** は事前に確認を求めます。

---

## 🧩 自分のプロジェクトで使う（Python）

`chaosdigits.py` をプロジェクトにコピーするだけです。インストールも依存関係も不要です。

```python
from chaosdigits import code, codes, verify, qr_png
code("EKL-XXXX")                        # "EKL-7K3P"
codes("EKL-XXXX", 50)                   # すべて異なる 50 個のコード
codes("XXXXXX", 10, alphabet="digits")  # PIN コード 10 個
codes("LOT-####-XXXX", 3, start=1)      # LOT-0001-…, LOT-0002-…, LOT-0003-…
codes(n=10, memorable=True)             # blue-tiger-4821, …
codes("EKL-XXXX", 5, check=True)        # EKL-7K3P-F, …
verify("EKL-7K3P-F")                    # True
qr_png("EKL-7K3P", "code.png")          # code.png を書き出し、そのバイト列を返す
```

その他のオプション：`alphabet="digits"`、`"letters"`、`"alnum"`（初期値）、`safe=False`（単語フィルターなし）、`registry="codes.db"`、`words=3`、`lang="ja"`。エラー時は、1 文で明確なメッセージを持つ `ValueError` または `TypeError` が返ります。

---

## ⌨️ コマンドライン

```bash
python chaosdigits.py "EKL-XXXX" -n 50
python chaosdigits.py "EKL-XXXX" -n 50 --json
python chaosdigits.py "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python chaosdigits.py --memorable -n 10
python chaosdigits.py --verify EKL-7K3P-F
python chaosdigits.py "TICKET-XXXXX" -n 20 --qr qr
```

1 行に 1 コードだけを出力するので、スクリプトに組み込みやすくなっています。その他のオプション：`--alphabet digits|letters|alnum`、`--start`、`--no-filter`、`--registry [ファイル]`、`--words 2|3`、`--lang ja`、`--help`。成功時の終了コードは `0`、エラー時は `1` です。`--csv` は番号、コード、日時の列を書き出します（ファイルに書くときは Excel 用に BOM 付き UTF-8）。

コマンドとしてインストール：`pip install git+https://github.com/VortexLabs-Arts/ChaosDigits`（または `pipx install …`）、その後 `chaosdigits "EKL-XXXX" -n 50`。

---

## 🐧 Linux と 🌐 `--web`

| 環境 | 実行するもの |
|---|---|
| デスクトップ（Ubuntu、Fedora、Mint など） | `sudo apt install python3-tk`、`pip install customtkinter`、その後 `python3 main.py` |
| デスクトップで、何もインストールしない | バイナリ **`ChaosDigits-linux`**：`chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| 画面のない VM やサーバー | `python3 chaosdigits.py --web` またはコマンドライン |
| コマンドだけ | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` |

`python chaosdigits.py --web` は **あなたのコンピューターだけ**（`127.0.0.1`）で小さなサーバーを起動し、ブラウザを開きます。同じテンプレート、同じオプション、QR コード、CSV、.zip を 10 言語で使えます（アラビア語は右から左）。すべて `chaosdigits.py` の中にあり、CDN も外部ファイルも使いません。`--host 0.0.0.0` を使うとページが **パスワードなしで** ネットワークに公開されます（警告が表示されます）。

Linux では、ChaosDigits は `/proc` と `/sys` から 16 個のネイティブセンサーを読み取ります（root 不要、外部コマンドなし）。足りないものは「失敗」と表示され、残りは動き続けます。`python chaosdigits.py --diagnostic` で各ソースの状態がわかります。

---

## 🤖 AI や自動化ツールから簡単に使える

推測が必要なインターフェースはありません。いくつかの関数、1 つのコマンド、パターン、数だけです。[`AGENTS.md`](AGENTS.md) が数行ですべてを説明しています。アシスタントには「chaosdigits.py の codes("MY-PREFIX-XXXX", n) を使って」と伝えるだけです。

---

## 🔬 乱数はどこから来るのか？

ChaosDigits はコンピューターのセンサー（マウス、時計、CPU ジッター、ネットワーク、ウィンドウなど）を読み取ります：Windows で **33 ソース**、Linux で **24**、macOS で **7**。各測定値は **ASCII** に変換され、**27 個の数式でできたミル** でかき混ぜられ、常に `os.urandom` と混ぜ合わされます。文字は **偏りなく** 選ばれます。**詳細** ボタンで各ソースと OK / 失敗 の状態を一覧できます。何もコンピューターの外に出ません。クリップボードの内容、ウィンドウのタイトル、入力したキーは一切読み取りません。

---

## ✅ プロジェクトの進捗

- [x] 7 つのテンプレート：数字、クーポン、ライセンスキー、PINコード、英字＋数字、覚えやすい、QRチケット
- [x] 接頭辞、区切り文字、長さの入力欄と、灰色のライブ例（生成されることはない）
- [x] 10 言語（en、fr、de、ar、ja、zh、ko、it、es、hi）、🌐 メニュー、初回起動時はシステムの言語
- [x] 不適切な単語のフィルター（en、fr、es、de、it、0/1/3/4/5 の置き換えにも対応）
- [x] 純粋な Python による QR コード、コードごとの PNG、全 QR コードの .zip
- [x] 覚えやすいコード（2〜3 単語 + 数字 4 桁、英語とフランス語）
- [x] チェック文字（Damm アルゴリズム）と「コードを確認」
- [x] コードを二度と繰り返さない（ローカルの SQLite 記録）
- [x] `#` による連番と「開始番号」
- [x] Excel 用 CSV（番号、コード、日時、BOM 付き UTF-8）
- [x] `--web` でも同じ機能、アラビア語は右から左
- [x] ウィンドウを先に表示、センサーはバックグラウンドで読み取り、マウスは 50 ms ごとに取得
- [x] ライブラリ、コマンドライン、`--diagnostic`、`pip`/`pipx`、`AGENTS.md`
- [x] Windows、Ubuntu、macOS、tkinter なしの Python 3.8 コンテナでの CI、スクリーンショットの自動撮影
- [ ] ネイティブ話者による翻訳の見直し（[CONTRIBUTING.md](CONTRIBUTING.md) を参照）
- [ ] アラビア語用に Tk ウィンドウを右から左のレイアウトにする（`--web` ページは対応済み）
- [ ] 実際の Windows PC と Linux ノート PC でのソースのテスト
- [ ] `ChaosDigits.exe` と `ChaosDigits-linux`（+ SHA-256）のリリース

---

## 🛠️ ソースコードから

Python 3.8 以上と、ウィンドウ用の依存関係 1 つだけ（エンジン、コマンドライン、`--web` は依存関係なし）：`pip install customtkinter`、その後 `python main.py`。ビルド：`build.bat`（Windows）または `./build.sh`（Linux）。テスト：`python tests/test_moulin.py`、`python tests/test_v3.py`、`python tests/test_v4.py`。

---

## 🙏 クレジットとライセンス

VortexLabs Arts が制作しました。ASCII 水槽、QR エンコーダー、PNG の書き出し、単語リストは ChaosDigits のために書かれたもので、第三者のコードは使っていません。翻訳については [CONTRIBUTING.md](CONTRIBUTING.md) を参照してください。

MIT ライセンス：自由に使ってください！
