🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · **한국어** · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *이 번역에는 오류가 있을 수 있습니다. 기준은 [영어 README](README.md)입니다. 수정은 언제나 환영합니다([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **클릭 한 번으로 고유한 코드**: 프로모션 코드, 라이선스 키, PIN 코드, 초대장, 티켓, 식별자…
> **기본적으로 안전**(`os.urandom`)하고 즉시 만들어지며, 모든 것이 내 컴퓨터에 남습니다: 계정도, 서버도, 인터넷도 필요 없습니다.

ChaosDigits는 `PROMO-XXXXX` 같은 패턴으로 원하는 만큼 서로 다른 코드를 만듭니다. 창 프로그램(Windows, Linux, macOS), 명령, 브라우저 페이지, 작은 Python 라이브러리로 쓸 수 있습니다. 선택 사항인 학습용 **카오스 모드**는 컴퓨터 센서의 엔트로피를 보여 줍니다.

![ChaosDigits 창과 ASCII 수족관](docs/captures/fenetre-en-linux.png)

| 옵션 | QR 코드 | 카오스 모드(자세히) |
|---|---|---|
| ![옵션 패널](docs/captures/options-linux.png) | ![QR 코드](docs/captures/qr-linux.png) | ![자세히 패널의 카오스 모드](docs/captures/mode-chaos-linux.png) |

| 프랑스어 | 일본어 | 아랍어 `--web` |
|---|---|---|
| ![프랑스어 창](docs/captures/fenetre-fr-linux.png) | ![일본어 창](docs/captures/fenetre-ja-linux.png) | ![아랍어 --web 페이지](docs/captures/web-ar.png) |

---

## 📦 설치

> ⚠️ **사전 릴리스**: **Releases** 탭의 다운로드는 *Pre-release*로 표시됩니다. 자동 테스트는 통과했지만 아직 버그가 있을 수 있습니다. 각 릴리스에는 파일의 SHA-256 체크섬이 함께 제공됩니다.

| 환경 | 방법 |
|---|---|
| Windows | **Releases** 탭에서 `ChaosDigits.exe`를 받아 두 번 클릭 |
| 데스크톱이 있는 Linux | `ChaosDigits-linux`를 받은 뒤 `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| Python 3.8+ (모든 시스템) | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits`(또는 `pip install …`) 후 `chaosdigits "EKL-XXXX" -n 10` |
| 소스 코드 | `pip install customtkinter` 후 `python main.py`(창) 또는 `python -m chaosdigits`(명령) |

Linux에서 소스 코드로 창을 열려면 `sudo apt install python3-tk`도 필요합니다. 엔진, 명령, `--web`은 Python만 있으면 됩니다.

---

## 🚀 3단계

1. **ChaosDigits 열기**: 시스템 언어로 시작합니다(10개 언어, 🌐 버튼, 선택은 기억됩니다).
2. **템플릿 고르기**: *숫자*, *프로모션 코드*, *라이선스 키*, *PIN 코드*, *문자 + 숫자*, *기억하기 쉬운*, *QR 티켓*.
3. **생성 누르기**: 코드가 바로 나타납니다. 코드를 누르면 복사되고, **모두 복사** / **저장**(텍스트, Excel용 CSV, 모든 QR 코드를 .zip으로)도 쓸 수 있습니다.

---

## 🏷️ 접두사, 구분 기호, 길이

세 칸이 패턴을 만들어 줍니다: **접두사** `PROMO` + **구분 기호** `-` + **길이** 5 = `PROMO-XXXXX`. 오른쪽의 회색 **예시**(`PROMO-7K3P9`)는 코드 모양만 보여 주며 절대 생성되지 않습니다.

사용자 패턴(**옵션**)에서는 `X`마다 무작위 문자, `#`마다 연속 번호가 되고, 나머지는 그대로 남습니다:

| 패턴 | 예시 |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `LOT-####-XXXX` | `LOT-0001-7MMV` |

---

## ✨ 기능

- **템플릿 7개**와 사용자 패턴. 헷갈리지 않도록 문자에 `0`, `O`, `1`, `I`를 쓰지 않습니다.
- **모두 다름**: 한 번에 만든 코드는 절대 겹치지 않고, 선택 사항인 **등록부**(로컬 SQLite)는 다시 시작한 뒤에도 같은 코드를 두 번 주지 않습니다.
- **부적절한 단어 필터**(en, fr, es, de, it, `0`/`1`/`3`/`4`/`5`로 쓴 경우 포함), 기본으로 켜짐.
- **검사 문자**(Damm 알고리즘): 한 글자 오타와 이웃한 두 글자가 바뀐 경우를 모두 잡아냅니다. **코드 확인**은 ✅ 또는 ❌로 답합니다.
- `#`와 *시작 번호*로 **번호 매기기**.
- `blue-tiger-4821` 같은 **기억하기 쉬운 코드**(영어 또는 프랑스어 단어).
- 순수 Python으로 만든 **QR 코드**: 코드마다 PNG 하나, 또는 모두 .zip으로.
- **Excel용 CSV**(번호, 코드, 날짜와 시간, BOM 포함 UTF-8).
- **10개 언어**: 영어, 프랑스어, 독일어, 아랍어(웹 페이지에서는 오른쪽에서 왼쪽), 일본어, 중국어, 한국어, 이탈리아어, 스페인어, 힌디어.
- 카드 뒤의 **ASCII 수족관**. 움직임 없는 창을 원하면 **자세히 → 효과 → 없음**(또는 `--no-effects`). 마우스 휠로 목록을 스크롤합니다.

---

## 🧩 라이브러리

```python
from chaosdigits import code, codes, verify, qr_png
codes("EKL-XXXX", 50)   # 서로 다른 코드 50개
```

옵션: `alphabet="digits"|"letters"|"alnum"`, `check=True`, `start=1`, `memorable=True`, `words=3`, `registry="codes.db"`, `safe=False`, `lang="ko"`, `mode="chaos"`. 오류는 한 문장 메시지가 담긴 `ValueError` 또는 `TypeError`입니다.

---

## ⌨️ 명령줄

```bash
python -m chaosdigits "EKL-XXXX" -n 50
python -m chaosdigits "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python -m chaosdigits --memorable -n 10
python -m chaosdigits --verify EKL-7K3P-F
python -m chaosdigits "TICKET-XXXXX" -n 20 --qr qr
```

한 줄에 코드 하나, 그 밖에는 아무것도 출력하지 않습니다. 다른 옵션: `--json`, `--alphabet digits|letters|alnum`, `--start N`, `--no-filter`, `--registry [FILE]`, `--words 2|3`, `--lang ko`, `--chaos`, `--help`. 성공하면 종료 코드 `0`, 오류면 `1`. pip/pipx로 설치하면 명령 이름은 그냥 `chaosdigits`입니다.

---

## 🌐 웹 모드

`python -m chaosdigits --web`은 같은 화면을 브라우저에서 엽니다. 내 컴퓨터가 `127.0.0.1`에서만 제공합니다(Ctrl+C로 중지): 템플릿, 옵션, QR 코드, CSV, .zip, 10개 언어. 모든 것이 패키지 안에 있습니다: CDN도 외부 파일도 없습니다.

다른 `--host`는 모두 거부됩니다. 일부러 네트워크에 열려면 `--host 0.0.0.0 --allow-remote`를 쓰세요. 그러면 주소에 무작위 토큰이 필요해지고, 경고가 표시되며, 원격 방문자에게는 카오스 모드가 꺼집니다.

---

## 🌀 카오스 모드

**자세히**에서 **카오스 모드**를 체크하거나(창이나 웹 페이지 모두), `--chaos` 또는 `mode="chaos"`를 쓰세요. 그러면 ChaosDigits가 컴퓨터의 센서(마우스, 시계, CPU 지터, 네트워크, 디스크…: Windows에서 33개, Linux에서 24개, macOS에서 7개 소스)를 읽고, 각 측정값을 ASCII로 바꾼 뒤, 수학 공식 27개로 된 "맷돌"에서 섞고, 소스마다 상태(OK / 실패)를 보여 줍니다. `python -m chaosdigits --diagnostic`은 같은 내용을 터미널에 보여 줍니다.

**카오스 모드는 학습용입니다. PC의 엔트로피를 보여 주지만 보안은 `os.urandom`에서 나옵니다.** 센서와 맷돌의 결과는 항상 `os.urandom(32)`과 함께 BLAKE2b로 섞이고, 문자는 그 혼합값으로 시드한 HMAC-DRBG(SHA-256)가 뽑습니다. DRBG는 생성할 때마다 `os.urandom`으로 새로 고쳐집니다. 카오스 모드가 아니면 센서는 하나도 읽지 않습니다.

---

## 🤖 AI와 함께 쓰기

추측할 화면이 없습니다: 패턴 하나, 개수 하나, 함수 하나 또는 명령 하나뿐입니다. [`AGENTS.md`](AGENTS.md)가 몇 줄로 모두 설명합니다. 도우미에게 "chaosdigits의 `codes("MY-PREFIX-XXXX", n)`을 써 줘"라고 말하세요.

---

## 🔒 보안

- 모든 코드는 `os.urandom`(`secrets` 모듈)에서 **치우침 없이**(기각 샘플링) 뽑습니다.
- 어떤 것도 컴퓨터 밖으로 나가지 않습니다. 웹 모드는 `--allow-remote`를 붙이지 않는 한 `127.0.0.1`에서만 기다립니다(붙이면 토큰 필요).
- 카오스 모드는 클립보드, 창 제목, 입력한 키를 절대 읽지 않습니다.
- ChaosDigits는 코드용이며 **비밀번호나 암호화 키용이 아닙니다**: 비밀번호 관리자(Bitwarden, KeePass 등)나 `secrets` 모듈을 쓰세요.

---

## 📄 라이선스와 만든 이

MIT 라이선스: 마음대로 쓰세요. VortexLabs Arts가 만들었습니다. ASCII 수족관, QR 인코더, PNG 작성기, 단어 목록은 ChaosDigits를 위해 직접 작성했습니다: 외부 코드는 없습니다. 번역과 기여: [CONTRIBUTING.md](CONTRIBUTING.md). 테스트: `python tests/test_v5.py`(그리고 `test_moulin.py`, `test_v3.py`, `test_v4.py`), 빌드: `build.bat`(Windows) 또는 `./build.sh`(Linux).
