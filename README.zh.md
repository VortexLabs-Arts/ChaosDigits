🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · **中文** · [한국어](README.ko.md) · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *此翻译可能有错误：以[英文 README](README.md) 为准。欢迎指正（[CONTRIBUTING.md](CONTRIBUTING.md)）。*

# 🎲 ChaosDigits

> **一键生成唯一代码**：优惠码、许可证密钥、PIN 码、邀请码、门票、标识符……
> 一切都留在你的电脑上（Windows、Linux 或 macOS）：无需账号，没有远程服务器，不用联网。

![ChaosDigits 窗口及其 ASCII 水族箱](docs/captures/fenetre-en-linux.png)

ChaosDigits 专为 **优惠码、许可证、邀请码、门票和标识符** 而设计。**密码** 请使用密码管理器（Bitwarden、KeePass……）。

| 语言菜单 | 选项 | 二维码 |
|---|---|---|
| ![语言菜单](docs/captures/menu-langue-linux.png) | ![选项面板](docs/captures/options-linux.png) | ![一个二维码](docs/captures/qr-linux.png) |

| 法语 | 日语 | 阿拉伯语的 `--web` |
|---|---|---|
| ![法语窗口](docs/captures/fenetre-fr-linux.png) | ![日语窗口](docs/captures/fenetre-ja-linux.png) | ![阿拉伯语的 --web 页面](docs/captures/web-ar.png) |

---

## 🚀 三步上手

1. **下载**：在 **Releases** 标签页获取 `ChaosDigits.exe`（Windows）或 `ChaosDigits-linux`，然后双击运行。
2. **选择模板**：*数字*、*优惠码*、*许可证密钥*、*PIN 码*、*字母＋数字*、*易记* 或 *二维码票*。
3. **点击“生成”**：代码立即出现。点击某个代码即可复制，也可以使用 **全部复制** / **保存**（文本、Excel 用 CSV，或把所有二维码打包为 .zip）。

无需其他操作。ChaosDigits 会以系统语言打开（10 种语言，左上角的 🌐 按钮，选择会被记住），并在后台准备随机数。

卡片后面游着几条由 ASCII 字符组成的鱼（由代码绘制的水族箱，不使用图片）。想要静止的窗口：**详情 → 特效 → 无**（会被记住）、`python main.py --no-effects` 或 `CHAOSDIGITS_EFFECTS=off`。

---

## 🧰 模板

| 模板 | 前缀 | 分隔符 | 长度 | 示例 |
|---|---|---|---|---|
| 数字 | （无） | （无） | 16 | `4821937560482193` |
| 优惠码 | `PROMO` | `-` | 5 | `PROMO-7K3P9` |
| 许可证密钥 | （无） | `-` | 20 | `7K3P9-QM4C2-HXR6T-WNF8J` |
| PIN 码 | （无） | （无） | 6 | `482193` |
| 字母＋数字 | （无） | （无） | 12 | `7K3P9QM4C2HX` |
| 易记 | （无） | `-` | 2 个单词 | `blue-tiger-4821` |
| 二维码票 | `TICKET` | `-` | 10 | `TICKET-7K3P9-QM4C2` + 它的二维码 |

---

## 🏷️ 前缀、分隔符、长度

主界面有 3 个简单的输入框：**前缀**（例如 `PROMO`）、**分隔符**（`-`、无、空格、`_` 或 `.`）和 **长度**。格式会自动生成：`PROMO` + `-` + 5 个字符 = `PROMO-XXXXX`。把 `PROMO` 改成 `SALE`，一切随之更新。

右侧以灰色斜体显示的 **示例** 展示代码的样子（`SALE-7K3P9`）。它始终使用相同的填充字符，生成器永远不会生成这个示例。

高级用户：**选项 → 自定义格式** 可以直接输入格式。每个 `X` 变成一个随机字符，每个 `#` 变成一个编号，其余保持不变。

| 格式 | 结果示例 |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `INV-XXXXXX` | `INV-3PK7MQ` |

字母均为大写，并且不使用 `0`、`O`、`1`、`I` 以免混淆。同一次生成的代码总是互不相同。**不雅词语过滤**（默认开启，在“选项”中）会剔除拼出脏话的代码，包括用数字书写的情况（`0`=O、`1`=I、`3`=E、`4`=A、`5`=S）。

---

## 🔢 编号

每个 `#` 会变成连续编号：`LOT-####-XXXX` 生成 `LOT-0001-7MMV`、`LOT-0002-CPB5`……在 **选项 → 起始编号**（默认 1）中选择第一个编号。

---

## 📱 二维码

每个代码都有一个 **QR** 按钮：显示大尺寸二维码和 **保存为 PNG**。**保存 → 所有二维码打包为 .zip** 可一次全部保存。*二维码票* 模板会在列表旁直接显示二维码。二维码编码器和 PNG 写入器均用纯 Python 编写（不依赖任何库）。

---

## 🧠 易记代码

*易记* 模板生成类似 `blue-tiger-4821` 的代码：2 或 3 个简单单词加 4 位数字，方便电话中念出。约 600 个英语单词和 600 个法语单词，均挑选为简单无害的词；界面为法语时使用法语单词。

---

## ✅ 验证代码

**选项 → 添加校验字符** 会在每个代码末尾添加一个字符（`EKL-7K3P-F`）。它能发现任何单个字符的输入错误，以及任何相邻两个字符的调换。**选项 → 验证代码** 会显示 ✅ 有效 或 ❌ 无效。

**选项 → 绝不重复已发放的代码** 会保存一个小型本地记录（SQLite，位于你的用户文件夹）：已发放的代码永远不会再出现，重启后也一样。**清空记录** 前会先请求确认。

---

## 🧩 在你的项目中使用（Python）

把 `chaosdigits.py` 复制到你的项目中即可：无需安装，没有依赖。

```python
from chaosdigits import code, codes, verify, qr_png
code("EKL-XXXX")                        # "EKL-7K3P"
codes("EKL-XXXX", 50)                   # 50 个互不相同的代码
codes("XXXXXX", 10, alphabet="digits")  # 10 个 PIN 码
codes("LOT-####-XXXX", 3, start=1)      # LOT-0001-…, LOT-0002-…, LOT-0003-…
codes(n=10, memorable=True)             # blue-tiger-4821, …
codes("EKL-XXXX", 5, check=True)        # EKL-7K3P-F, …
verify("EKL-7K3P-F")                    # True
qr_png("EKL-7K3P", "code.png")          # 写入 code.png 并返回其字节
```

其他选项：`alphabet="digits"`、`"letters"` 或 `"alnum"`（默认）、`safe=False`（不过滤词语）、`registry="codes.db"`、`words=3`、`lang="zh"`。出错时会得到一个带有清晰一句话说明的 `ValueError` 或 `TypeError`。

---

## ⌨️ 命令行

```bash
python chaosdigits.py "EKL-XXXX" -n 50
python chaosdigits.py "EKL-XXXX" -n 50 --json
python chaosdigits.py "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python chaosdigits.py --memorable -n 10
python chaosdigits.py --verify EKL-7K3P-F
python chaosdigits.py "TICKET-XXXXX" -n 20 --qr qr
```

每行一个代码，没有其他内容，便于接入脚本。其他选项：`--alphabet digits|letters|alnum`、`--start`、`--no-filter`、`--registry [文件]`、`--words 2|3`、`--lang zh`、`--help`。成功时退出码为 `0`，出错时为 `1`。`--csv` 输出编号、代码、日期和时间列（写入文件时为带 BOM 的 UTF-8，方便 Excel 打开）。

作为命令安装：`pip install git+https://github.com/VortexLabs-Arts/ChaosDigits`（或 `pipx install …`），然后运行 `chaosdigits "EKL-XXXX" -n 50`。

---

## 🐧 Linux 与 🌐 `--web`

| 你的环境 | 运行方式 |
|---|---|
| 桌面系统（Ubuntu、Fedora、Mint……） | `sudo apt install python3-tk`、`pip install customtkinter`，然后 `python3 main.py` |
| 桌面系统，不想安装任何东西 | 二进制文件 **`ChaosDigits-linux`**：`chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| 没有屏幕的虚拟机或服务器 | `python3 chaosdigits.py --web` 或命令行 |
| 只要命令 | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` |

`python chaosdigits.py --web` 会 **仅在你的电脑上**（`127.0.0.1`）启动一个小服务器并打开浏览器：同样的模板、同样的选项、二维码、CSV 和 .zip，支持 10 种语言（阿拉伯语从右到左）。一切都在 `chaosdigits.py` 里：没有 CDN，没有外部文件。`--host 0.0.0.0` 会让页面在你的网络中 **无需密码** 即可访问（会显示警告）。

在 Linux 上，ChaosDigits 从 `/proc` 和 `/sys` 读取 16 个原生传感器（无需 root，不调用外部命令）。缺失的项显示“失败”，其余照常运行。`python chaosdigits.py --diagnostic` 会显示每个来源的状态。

---

## 🤖 便于 AI 或自动化使用

没有需要猜测的界面：几个函数、一个命令、一个格式、一个数量。[`AGENTS.md`](AGENTS.md) 用几行就说明了一切。只需告诉你的助手：“用 chaosdigits.py 的 codes("MY-PREFIX-XXXX", n)”。

---

## 🔬 随机性从哪里来？

ChaosDigits 读取你电脑的传感器（鼠标、时钟、CPU 抖动、网络、窗口……）：Windows 上 **33 个来源**，Linux 上 **24 个**，macOS 上 **7 个**。每个测量值都会转换为 **ASCII**，经过一个 **由 27 个数学公式组成的搅拌器** 混合，并始终与 `os.urandom` 混合。字符的抽取 **没有偏差**。**详情** 按钮会列出各个来源及其正常 / 失败状态。任何数据都不会离开你的电脑：剪贴板内容、窗口标题和按下的按键永远不会被读取。

---

## ✅ 项目进度

- [x] 7 个模板：数字、优惠码、许可证密钥、PIN 码、字母＋数字、易记、二维码票
- [x] 前缀、分隔符和长度输入框，配有实时更新的灰色示例（永不生成）
- [x] 10 种语言（en、fr、de、ar、ja、zh、ko、it、es、hi），🌐 菜单，首次启动使用系统语言
- [x] 不雅词语过滤（en、fr、es、de、it，含 0/1/3/4/5 变体）
- [x] 纯 Python 二维码，每个代码一个 PNG，所有二维码打包为 .zip
- [x] 易记代码（2 或 3 个单词 + 4 位数字，英语和法语）
- [x] 校验字符（Damm 算法）和“验证代码”
- [x] 绝不重复代码（本地 SQLite 记录）
- [x] 用 `#` 编号和“起始编号”
- [x] Excel 用 CSV（编号、代码、日期和时间，带 BOM 的 UTF-8）
- [x] `--web` 中功能相同，阿拉伯语从右到左
- [x] 先显示窗口，后台读取传感器，每 50 毫秒读取一次鼠标
- [x] 库、命令行、`--diagnostic`、`pip`/`pipx`、`AGENTS.md`
- [x] 在 Windows、Ubuntu、macOS 以及无 tkinter 的 Python 3.8 容器上运行 CI，自动截图
- [ ] 由母语者审校翻译（见 [CONTRIBUTING.md](CONTRIBUTING.md)）
- [ ] 为阿拉伯语实现 Tk 窗口的从右到左布局（`--web` 页面已支持）
- [ ] 在真实的 Windows 电脑和 Linux 笔记本上测试各来源
- [ ] 发布 `ChaosDigits.exe` 和 `ChaosDigits-linux`（+ SHA-256）

---

## 🛠️ 从源代码运行

需要 Python 3.8+，以及仅供窗口使用的一个依赖（引擎、命令行和 `--web` 没有任何依赖）：`pip install customtkinter`，然后 `python main.py`。构建：`build.bat`（Windows）或 `./build.sh`（Linux）。测试：`python tests/test_moulin.py`、`python tests/test_v3.py`、`python tests/test_v4.py`。

---

## 🙏 致谢与许可证

由 VortexLabs Arts 制作。ASCII 水族箱、二维码编码器、PNG 写入器和单词表都是为 ChaosDigits 编写的：没有第三方代码。翻译：见 [CONTRIBUTING.md](CONTRIBUTING.md)。

MIT 许可证：随你使用！
