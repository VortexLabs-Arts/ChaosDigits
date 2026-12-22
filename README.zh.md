🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · **中文** · [한국어](README.ko.md) · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *此翻译可能有错误：以[英文 README](README.md) 为准。欢迎指正（[CONTRIBUTING.md](CONTRIBUTING.md)）。*

# 🎲 ChaosDigits

> **一键生成唯一代码**：优惠码、许可证密钥、PIN 码、邀请码、门票、标识符……
> **默认安全**（`os.urandom`），即时生成，一切都留在你的电脑上：无需账号，无需服务器，无需联网。

ChaosDigits 能把 `PROMO-XXXXX` 这样的格式变成任意数量、互不相同的代码。它既是一个窗口程序（Windows、Linux、macOS），也是一个命令、一个浏览器页面和一个小巧的 Python 库。可选的教学用 **混沌模式** 会展示你电脑传感器的熵。

![ChaosDigits 窗口及其 ASCII 水族箱](docs/captures/fenetre-en-linux.png)

| 选项 | 二维码 | 混沌模式（详情） |
|---|---|---|
| ![选项面板](docs/captures/options-linux.png) | ![一个二维码](docs/captures/qr-linux.png) | ![详情面板中的混沌模式](docs/captures/mode-chaos-linux.png) |

| 法语 | 日语 | 阿拉伯语的 `--web` |
|---|---|---|
| ![法语窗口](docs/captures/fenetre-fr-linux.png) | ![日语窗口](docs/captures/fenetre-ja-linux.png) | ![阿拉伯语的 --web 页面](docs/captures/web-ar.png) |

---

## 📦 安装

> ⚠️ **预发布版本**：**Releases** 标签页中的下载均标记为 *Pre-release*。它们已通过自动测试，但仍可能存在错误。每个版本都附有文件的 SHA-256 校验值。

| 你的环境 | 这样做 |
|---|---|
| Windows | 在 **Releases** 标签页下载 `ChaosDigits.exe`，双击运行 |
| 带桌面的 Linux | 下载 `ChaosDigits-linux`，然后 `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Python 3.8+（任意系统） | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits`（或 `pip install …`），然后 `chaosdigits "EKL-XXXX" -n 10` |
| 源代码 | `pip install customtkinter`，然后 `python main.py`（窗口）或 `python -m chaosdigits`（命令） |

在 Linux 上从源代码打开窗口还需要 `sudo apt install python3-tk`。引擎、命令和 `--web` 只需要 Python。

---

## 🚀 三步上手

1. **打开 ChaosDigits**：它会以系统语言启动（10 种语言，🌐 按钮，选择会被记住）。
2. **选择模板**：*数字*、*优惠码*、*许可证密钥*、*PIN 码*、*字母＋数字*、*易记* 或 *二维码票*。
3. **点击“生成”**：代码立即出现。点击某个代码即可复制，也可以使用 **全部复制** / **保存**（文本、Excel 用 CSV、所有二维码打包为 .zip）。

---

## 🏷️ 前缀、分隔符、长度

三个输入框会帮你组成格式：**前缀** `PROMO` ＋ **分隔符** `-` ＋ **长度** 5 ＝ `PROMO-XXXXX`。右侧灰色的 **示例**（`PROMO-7K3P9`）只展示代码的样子，永远不会被生成。

在自定义格式（**选项**）中，每个 `X` 变成一个随机字符，每个 `#` 变成连续编号，其余内容原样保留：

| 格式 | 示例 |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `LOT-####-XXXX` | `LOT-0001-7MMV` |

---

## ✨ 功能

- **7 个模板** 和自定义格式；为避免混淆，字母中不含 `0`、`O`、`1`、`I`。
- **互不相同**：同一次生成的代码绝不重复；可选的 **登记簿**（本地 SQLite）即使重启后也不会再给出同一个代码。
- **不雅词过滤**（en、fr、es、de、it，包括用 `0`/`1`/`3`/`4`/`5` 写出的变体），默认开启。
- **校验字符**（Damm 算法）：能发现任何单个字符的输入错误和任何相邻两字符的互换；**验证代码** 会回答 ✅ 或 ❌。
- 用 `#` 和 *起始编号* 进行 **编号**。
- **易记代码**，如 `blue-tiger-4821`（英语或法语单词）。
- 纯 Python 实现的 **二维码**：每个代码一个 PNG，或全部打包为 .zip。
- **Excel 用 CSV**（编号、代码、日期和时间，带 BOM 的 UTF-8）。
- **10 种语言**：英语、法语、德语、阿拉伯语（网页中从右到左）、日语、中文、韩语、意大利语、西班牙语、印地语。
- 卡片后面有 **ASCII 水族箱**；想要静止的窗口，选择 **详情 → 特效 → 无**（或 `--no-effects`），鼠标滚轮可以滚动列表。

---

## 🧩 库

```python
from chaosdigits import code, codes, verify, qr_png
codes("EKL-XXXX", 50)   # 50 个互不相同的代码
```

选项：`alphabet="digits"|"letters"|"alnum"`、`check=True`、`start=1`、`memorable=True`、`words=3`、`registry="codes.db"`、`safe=False`、`lang="zh"`、`mode="chaos"`。出错时会得到 `ValueError` 或 `TypeError`，附带一句话的说明。

---

## ⌨️ 命令行

```bash
python -m chaosdigits "EKL-XXXX" -n 50
python -m chaosdigits "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python -m chaosdigits --memorable -n 10
python -m chaosdigits --verify EKL-7K3P-F
python -m chaosdigits "TICKET-XXXXX" -n 20 --qr qr
```

每行一个代码，没有别的输出。其他选项：`--json`、`--alphabet digits|letters|alnum`、`--start N`、`--no-filter`、`--registry [FILE]`、`--words 2|3`、`--lang zh`、`--chaos`、`--help`。成功时退出码为 `0`，出错时为 `1`。用 pip/pipx 安装后，命令就叫 `chaosdigits`。

---

## 🌐 网页模式

`python -m chaosdigits --web` 会在浏览器中打开同样的界面，由你自己的电脑提供，只在 `127.0.0.1` 上（按 Ctrl+C 停止）：模板、选项、二维码、CSV、.zip、10 种语言。所有内容都在软件包中：没有 CDN，没有外部文件。

其他任何 `--host` 都会被拒绝。如果确实要对局域网开放：`--host 0.0.0.0 --allow-remote`。此时地址中必须带有一个随机令牌，会显示警告，远程访客无法使用混沌模式。

---

## 🌀 混沌模式

在 **详情** 中勾选 **混沌模式**（窗口或网页均可），或使用 `--chaos` 或 `mode="chaos"`。这时 ChaosDigits 会读取电脑的传感器（鼠标、时钟、CPU 抖动、网络、磁盘……：Windows 上 33 个来源，Linux 上 24 个，macOS 上 7 个），把每个测量值转换成 ASCII，在由 27 个数学公式组成的“磨坊”中搅拌，并列出每个来源的状态（正常 / 失败）。`python -m chaosdigits --diagnostic` 会在终端中显示同样的内容。

**混沌模式用于教学：它展示你电脑的熵，但安全性来自 `os.urandom`。** 传感器和磨坊的结果总是与 `os.urandom(32)` 一起放进 BLAKE2b 混合，然后由用这个混合值播种的 HMAC-DRBG（SHA-256）抽取字符，每次生成时还会用 `os.urandom` 刷新。不开混沌模式时，不会读取任何传感器。

---

## 🤖 与 AI 一起使用

没有需要猜的界面：一个格式、一个数量、一个函数或一条命令。[`AGENTS.md`](AGENTS.md) 用几行字说明了一切。只要告诉你的助手：“使用 chaosdigits 的 `codes("MY-PREFIX-XXXX", n)`”。

---

## 🔒 安全

- 每个代码都来自 `os.urandom`（`secrets` 模块），并且**无偏**抽取（拒绝采样）。
- 任何内容都不会离开你的电脑。网页模式只监听 `127.0.0.1`，除非你加上 `--allow-remote`（这时需要令牌）。
- 混沌模式绝不读取剪贴板、窗口标题或按下的键。
- ChaosDigits 用于生成代码，**不适合密码或加密密钥**：请使用密码管理器（Bitwarden、KeePass……）或 `secrets` 模块。

---

## 📄 许可证与致谢

MIT 许可证：随意使用。由 VortexLabs Arts 制作。ASCII 水族箱、二维码编码器、PNG 写入器和单词表都是为 ChaosDigits 编写的：不含第三方代码。翻译与贡献：[CONTRIBUTING.md](CONTRIBUTING.md)。测试：`python tests/test_v5.py`（以及 `test_moulin.py`、`test_v3.py`、`test_v4.py`）；构建：`build.bat`（Windows）或 `./build.sh`（Linux）。
