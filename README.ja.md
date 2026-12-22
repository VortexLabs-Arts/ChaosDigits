🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · **日本語** · [中文](README.zh.md) · [한국어](README.ko.md) · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *この翻訳には誤りが含まれている可能性があります。基準となるのは[英語の README](README.md) です。修正は大歓迎です（[CONTRIBUTING.md](CONTRIBUTING.md)）。*

# 🎲 ChaosDigits

> **ワンクリックでユニークなコード**：クーポンコード、ライセンスキー、PINコード、招待状、チケット、ID…
> **標準で安全**（`os.urandom`）、すぐに生成、すべてあなたのコンピューターの中で完結：アカウント不要、サーバー不要、インターネット不要。

ChaosDigits は `PROMO-XXXXX` のようなパターンから、必要なだけ異なるコードを作ります。ウィンドウ（Windows、Linux、macOS）、コマンド、ブラウザのページ、そして小さな Python ライブラリとして使えます。オプションの学習用 **カオスモード** では、コンピューターのセンサーのエントロピーを見ることができます。

![ChaosDigits のウィンドウと ASCII 水槽](docs/captures/fenetre-ja-linux.png)

| オプション | QR コード | カオスモード（詳細） |
|---|---|---|
| ![オプション](docs/captures/options-linux.png) | ![QR コード](docs/captures/qr-linux.png) | ![詳細パネルのカオスモード](docs/captures/mode-chaos-linux.png) |

| 英語 | フランス語 | アラビア語の `--web` |
|---|---|---|
| ![英語のウィンドウ](docs/captures/fenetre-en-linux.png) | ![フランス語のウィンドウ](docs/captures/fenetre-fr-linux.png) | ![アラビア語の --web ページ](docs/captures/web-ar.png) |

---

## 📦 インストール

> ⚠️ **プレリリース版**：**Releases** タブのダウンロードは *Pre-release* と表示されています。自動テストには合格していますが、まだ不具合が残っている可能性があります。各リリースにはファイルの SHA-256 ハッシュ値が付いています。

| 環境 | 手順 |
|---|---|
| Windows | **Releases** タブから `ChaosDigits.exe` をダウンロードしてダブルクリック |
| デスクトップのある Linux | `ChaosDigits-linux` をダウンロードして `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Python 3.8+（どの OS でも） | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits`（または `pip install …`）、その後 `chaosdigits "EKL-XXXX" -n 10` |
| ソースコード | `pip install customtkinter` のあと `python main.py`（ウィンドウ）または `python -m chaosdigits`（コマンド） |

Linux でソースコードからウィンドウを開くには `sudo apt install python3-tk` も必要です。エンジン、コマンド、`--web` は Python だけで動きます。

---

## 🚀 3ステップ

1. **ChaosDigits を開く**：システムの言語で起動します（10 言語、🌐 ボタン、選択は保存されます）。
2. **テンプレートを選ぶ**：*数字*、*クーポン*、*ライセンスキー*、*PINコード*、*英字＋数字*、*覚えやすい*、*QRチケット*。
3. **「生成」をクリック**：すぐにコードが表示されます。コードをクリックするとコピーでき、**すべてコピー** / **保存**（テキスト、Excel 用 CSV、全 QR コードの .zip）も使えます。

---

## 🏷️ 接頭辞、区切り文字、長さ

3 つの欄でパターンが作られます：**接頭辞** `PROMO` ＋ **区切り文字** `-` ＋ **長さ** 5 ＝ `PROMO-XXXXX`。右側のグレーの **例**（`PROMO-7K3P9`）はコードの形を示すだけで、生成されることはありません。

カスタムパターン（**オプション**）では、`X` はランダムな文字に、`#` は連番になり、それ以外はそのまま残ります：

| パターン | 例 |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `LOT-####-XXXX` | `LOT-0001-7MMV` |

---

## ✨ 機能

- **7 つのテンプレート** とカスタムパターン。見間違いを防ぐため、文字に `0`、`O`、`1`、`I` は使いません。
- **すべて異なる**：一度の生成でコードが重複することはありません。オプションの **登録簿**（ローカル SQLite）を使えば、再起動後も同じコードは二度と出ません。
- **不適切な単語のフィルター**（en、fr、es、de、it、`0`/`1`/`3`/`4`/`5` を使った書き方も含む）、標準でオン。
- **チェック文字**（Damm アルゴリズム）：1 文字の入力ミスと隣り合う 2 文字の入れ替えをすべて見つけます。**コードを確認** は ✅ か ❌ で答えます。
- `#` と *開始番号* による **連番**。
- `blue-tiger-4821` のような **覚えやすいコード**（英語またはフランス語の単語）。
- 純粋な Python による **QR コード**：コードごとの PNG、またはすべてを .zip に。
- **Excel 用 CSV**（番号、コード、日付と時刻、BOM 付き UTF-8）。
- **10 言語**：英語、フランス語、ドイツ語、アラビア語（Web ページでは右から左）、日本語、中国語、韓国語、イタリア語、スペイン語、ヒンディー語。
- カードの後ろに **ASCII 水槽**。動きのないウィンドウにするには **詳細 → エフェクト → なし**（または `--no-effects`）。マウスホイールでリストをスクロールできます。

---

## 🧩 ライブラリ

```python
from chaosdigits import code, codes, verify, qr_png
codes("EKL-XXXX", 50)   # すべて異なる 50 個のコード
```

オプション：`alphabet="digits"|"letters"|"alnum"`、`check=True`、`start=1`、`memorable=True`、`words=3`、`registry="codes.db"`、`safe=False`、`lang="ja"`、`mode="chaos"`。エラーは 1 文のメッセージ付きの `ValueError` または `TypeError` です。

---

## ⌨️ コマンドライン

```bash
python -m chaosdigits "EKL-XXXX" -n 50
python -m chaosdigits "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python -m chaosdigits --memorable -n 10
python -m chaosdigits --verify EKL-7K3P-F
python -m chaosdigits "TICKET-XXXXX" -n 20 --qr qr
```

1 行に 1 コード、それ以外は何も出力しません。その他のオプション：`--json`、`--alphabet digits|letters|alnum`、`--start N`、`--no-filter`、`--registry [FILE]`、`--words 2|3`、`--lang ja`、`--chaos`、`--help`。成功時の終了コードは `0`、エラー時は `1`。pip/pipx でインストールすると、コマンド名は単に `chaosdigits` です。

---

## 🌐 Web モード

`python -m chaosdigits --web` は同じ画面をブラウザで開きます。配信するのはあなた自身のコンピューターで、`127.0.0.1` のみです（Ctrl+C で停止）：テンプレート、オプション、QR コード、CSV、.zip、10 言語。すべてパッケージに含まれています：CDN も外部ファイルもありません。

それ以外の `--host` は拒否されます。意図してネットワークに公開するには `--host 0.0.0.0 --allow-remote`。このときアドレスにランダムなトークンが必要になり、警告が表示され、リモートの訪問者にはカオスモードが無効になります。

---

## 🌀 カオスモード

**詳細** で **カオスモード** にチェックを入れるか（ウィンドウでも Web ページでも）、`--chaos` または `mode="chaos"` を使います。すると ChaosDigits はコンピューターのセンサー（マウス、時計、CPU のゆらぎ、ネットワーク、ディスクなど：Windows で 33、Linux で 24、macOS で 7 のソース）を読み取り、各測定値を ASCII に変換し、27 個の数式でできた「ミル」でかき混ぜ、各ソースの状態（OK / 失敗）を一覧表示します。`python -m chaosdigits --diagnostic` は同じ内容をターミナルに表示します。

**カオスモードは学習用です。PC のエントロピーを見せますが、安全性は `os.urandom` によるものです。** センサーとミルの結果は必ず `os.urandom(32)` と BLAKE2b で混ぜられ、文字はその混合でシードされた HMAC-DRBG（SHA-256）が引きます。DRBG は生成のたびに `os.urandom` で更新されます。カオスモードを使わなければ、センサーは一つも読み取られません。

---

## 🤖 AI と一緒に使う

推測すべき画面はありません：パターン、数、1 つの関数か 1 つのコマンドだけです。[`AGENTS.md`](AGENTS.md) が数行ですべてを説明しています。アシスタントには「chaosdigits の `codes("MY-PREFIX-XXXX", n)` を使って」と伝えてください。

---

## 🔒 セキュリティ

- すべてのコードは `os.urandom`（`secrets` モジュール）から、**偏りなく**（棄却サンプリング）生成されます。
- データはコンピューターの外に出ません。Web モードは `--allow-remote` を付けない限り `127.0.0.1` でのみ待ち受けます（付けた場合はトークンが必要）。
- カオスモードは、クリップボード、ウィンドウのタイトル、入力されたキーを決して読みません。
- ChaosDigits はコード用です。**パスワードや暗号鍵には使わないでください**：パスワードマネージャー（Bitwarden、KeePass など）か `secrets` モジュールを使いましょう。

---

## 📄 ライセンスとクレジット

MIT ライセンス：自由に使ってください。制作：VortexLabs Arts。ASCII 水槽、QR エンコーダー、PNG 書き出し、単語リストは ChaosDigits のために書かれたもので、サードパーティのコードは含みません。翻訳と貢献：[CONTRIBUTING.md](CONTRIBUTING.md)。テスト：`python tests/test_v5.py`（ほかに `test_moulin.py`、`test_v3.py`、`test_v4.py`）、ビルド：`build.bat`（Windows）または `./build.sh`（Linux）。
