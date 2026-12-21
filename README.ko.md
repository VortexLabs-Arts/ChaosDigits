🌐 [English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [العربية](README.ar.md) · [日本語](README.ja.md) · [中文](README.zh.md) · **한국어** · [Italiano](README.it.md) · [Español](README.es.md) · [हिन्दी](README.hi.md)

> *이 번역에는 오류가 있을 수 있습니다. 기준은 [영어 README](README.md)입니다. 수정은 언제나 환영합니다([CONTRIBUTING.md](CONTRIBUTING.md)).*

# 🎲 ChaosDigits

> **클릭 한 번으로 중복 없는 코드**: 프로모션 코드, 라이선스 키, PIN 코드, 초대장, 티켓, 식별자…
> 모든 것이 내 컴퓨터(Windows, Linux, macOS) 안에 머뭅니다. 계정도, 원격 서버도, 인터넷도 필요 없습니다.

![ChaosDigits 창과 ASCII 수족관](docs/captures/fenetre-en-linux.png)

ChaosDigits는 **프로모션 코드, 라이선스, 초대장, 티켓, 식별자**를 위해 만들어졌습니다. **비밀번호**에는 비밀번호 관리자(Bitwarden, KeePass 등)를 쓰세요.

| 언어 메뉴 | 옵션 | QR 코드 |
|---|---|---|
| ![언어 메뉴](docs/captures/menu-langue-linux.png) | ![옵션 패널](docs/captures/options-linux.png) | ![QR 코드](docs/captures/qr-linux.png) |

| 프랑스어 | 일본어 | 아랍어 `--web` |
|---|---|---|
| ![프랑스어 창](docs/captures/fenetre-fr-linux.png) | ![일본어 창](docs/captures/fenetre-ja-linux.png) | ![아랍어 --web 페이지](docs/captures/web-ar.png) |

---

## 🚀 3단계 사용법

1. **내려받기**: **Releases** 탭에서 `ChaosDigits.exe`(Windows) 또는 `ChaosDigits-linux`를 받아 두 번 클릭합니다.
2. **템플릿 고르기**: *숫자*, *프로모션 코드*, *라이선스 키*, *PIN 코드*, *문자 + 숫자*, *기억하기 쉬운*, *QR 티켓*.
3. **생성 누르기**: 코드가 바로 나타납니다. 코드를 누르면 복사되고, **모두 복사** / **저장**(텍스트, Excel용 CSV, 모든 QR 코드를 .zip으로)도 쓸 수 있습니다.

그 밖에 할 일은 없습니다. ChaosDigits는 시스템 언어로 열리고(10개 언어, 왼쪽 위 🌐 버튼, 선택은 기억됩니다) 무작위 값을 백그라운드에서 준비합니다.

카드 뒤에서는 ASCII 문자로 만든 물고기가 헤엄칩니다(코드로 그린 수족관이며 이미지는 없습니다). 움직이지 않는 창을 원하면: **자세히 → 효과 → 없음**(기억됨), `python main.py --no-effects`, 또는 `CHAOSDIGITS_EFFECTS=off`.

---

## 🧰 템플릿

| 템플릿 | 접두사 | 구분 기호 | 길이 | 예시 |
|---|---|---|---|---|
| 숫자 | (없음) | (없음) | 16 | `4821937560482193` |
| 프로모션 코드 | `PROMO` | `-` | 5 | `PROMO-7K3P9` |
| 라이선스 키 | (없음) | `-` | 20 | `7K3P9-QM4C2-HXR6T-WNF8J` |
| PIN 코드 | (없음) | (없음) | 6 | `482193` |
| 문자 + 숫자 | (없음) | (없음) | 12 | `7K3P9QM4C2HX` |
| 기억하기 쉬운 | (없음) | `-` | 단어 2개 | `blue-tiger-4821` |
| QR 티켓 | `TICKET` | `-` | 10 | `TICKET-7K3P9-QM4C2` + QR 코드 |

---

## 🏷️ 접두사, 구분 기호, 길이

기본 화면에는 간단한 입력 칸 3개가 있습니다: **접두사**(예: `PROMO`), **구분 기호**(`-`, 없음, 공백, `_`, `.`), **길이**. 패턴은 자동으로 만들어집니다: `PROMO` + `-` + 5자 = `PROMO-XXXXX`. `PROMO`를 `SALE`로 바꾸면 모든 것이 따라 바뀝니다.

오른쪽에는 회색 기울임꼴 **예시**가 코드 모양을 보여 줍니다(`SALE-7K3P9`). 예시는 항상 같은 채움 문자를 쓰며, 생성기가 이 예시를 만들어 내는 일은 없습니다.

고급 사용자: **옵션 → 사용자 패턴**에서 패턴을 직접 입력할 수 있습니다. `X`는 무작위 문자, `#`은 번호가 되고, 나머지는 그대로 남습니다.

| 패턴 | 결과 예시 |
|---|---|
| `EKL-XXXX` | `EKL-7K3P` |
| `PROMO-XXXX-XXXX` | `PROMO-9QM4-C2HX` |
| `XXXXX-XXXXX-XXXXX` | `4F7TK-9QMC2-HXP6R` |
| `INV-XXXXXX` | `INV-3PK7MQ` |

문자는 대문자이며, 헷갈리지 않도록 `0`, `O`, `1`, `I`는 쓰지 않습니다. 한 번에 생성한 코드는 항상 모두 다릅니다. **부적절한 단어 거르기**(기본값 켜짐, 옵션에 있음)는 숫자로 쓴 경우(`0`=O, `1`=I, `3`=E, `4`=A, `5`=S)까지 포함해 욕설이 되는 코드를 걸러 냅니다.

---

## 🔢 번호 매기기

`#`은 이어지는 번호가 됩니다: `LOT-####-XXXX`는 `LOT-0001-7MMV`, `LOT-0002-CPB5`…가 됩니다. 첫 번호는 **옵션 → 시작 번호**(기본값 1)에서 고릅니다.

---

## 📱 QR 코드

코드마다 **QR** 버튼이 있어 큰 QR 코드와 **PNG로 저장**을 보여 줍니다. **저장 → 모든 QR을 .zip으로**는 한 번에 모두 저장합니다. *QR 티켓* 템플릿은 목록 바로 옆에 QR 코드를 보여 줍니다. QR 인코더와 PNG 작성기는 순수 Python으로 작성되었습니다(라이브러리 없음).

---

## 🧠 기억하기 쉬운 코드

*기억하기 쉬운* 템플릿은 `blue-tiger-4821` 같은 코드를 만듭니다: 쉬운 단어 2~3개와 숫자 4개로, 전화로 불러 주기 쉽습니다. 영어 단어 약 600개와 프랑스어 단어 약 600개를 쉽고 무해한 단어로 골랐으며, 인터페이스가 프랑스어일 때는 프랑스어 단어를 씁니다.

---

## ✅ 코드 확인

**옵션 → 검사 문자 추가**는 각 코드 끝에 문자 하나를 붙입니다(`EKL-7K3P-F`). 한 글자 오타와 이웃한 두 글자가 뒤바뀐 경우를 모두 잡아냅니다. **옵션 → 코드 확인**은 ✅ 유효 또는 ❌ 유효하지 않음을 알려 줍니다.

**옵션 → 이미 준 코드는 절대 반복하지 않기**는 작은 로컬 기록(SQLite, 사용자 폴더)을 유지합니다. 이미 준 코드는 다시 시작해도 다시 나오지 않습니다. **기록 비우기**는 먼저 확인을 받습니다.

---

## 🧩 내 프로젝트에서 (Python)

`chaosdigits.py`를 프로젝트에 복사하기만 하면 됩니다. 설치도, 의존성도 없습니다.

```python
from chaosdigits import code, codes, verify, qr_png
code("EKL-XXXX")                        # "EKL-7K3P"
codes("EKL-XXXX", 50)                   # 모두 다른 코드 50개
codes("XXXXXX", 10, alphabet="digits")  # PIN 코드 10개
codes("LOT-####-XXXX", 3, start=1)      # LOT-0001-…, LOT-0002-…, LOT-0003-…
codes(n=10, memorable=True)             # blue-tiger-4821, …
codes("EKL-XXXX", 5, check=True)        # EKL-7K3P-F, …
verify("EKL-7K3P-F")                    # True
qr_png("EKL-7K3P", "code.png")          # code.png를 쓰고 그 바이트를 돌려줌
```

다른 옵션: `alphabet="digits"`, `"letters"`, `"alnum"`(기본값), `safe=False`(단어 거르기 없음), `registry="codes.db"`, `words=3`, `lang="ko"`. 오류가 나면 한 문장으로 된 명확한 메시지와 함께 `ValueError` 또는 `TypeError`가 발생합니다.

---

## ⌨️ 명령줄

```bash
python chaosdigits.py "EKL-XXXX" -n 50
python chaosdigits.py "EKL-XXXX" -n 50 --json
python chaosdigits.py "LOT-####-XXXX" -n 100 --check --csv -o codes.csv
python chaosdigits.py --memorable -n 10
python chaosdigits.py --verify EKL-7K3P-F
python chaosdigits.py "TICKET-XXXXX" -n 20 --qr qr
```

한 줄에 코드 하나만 출력하므로 스크립트에 연결하기 쉽습니다. 다른 옵션: `--alphabet digits|letters|alnum`, `--start`, `--no-filter`, `--registry [파일]`, `--words 2|3`, `--lang ko`, `--help`. 성공하면 종료 코드 `0`, 오류면 `1`입니다. `--csv`는 번호, 코드, 날짜와 시간 열을 씁니다(파일에 쓸 때는 Excel용으로 BOM이 있는 UTF-8).

명령으로 설치: `pip install git+https://github.com/VortexLabs-Arts/ChaosDigits`(또는 `pipx install …`), 그다음 `chaosdigits "EKL-XXXX" -n 50`.

---

## 🐧 Linux와 🌐 `--web`

| 가진 환경 | 실행할 것 |
|---|---|
| 데스크톱(Ubuntu, Fedora, Mint 등) | `sudo apt install python3-tk`, `pip install customtkinter`, 그다음 `python3 main.py` |
| 데스크톱, 아무것도 설치하지 않고 | 실행 파일 **`ChaosDigits-linux`**: `chmod +x ChaosDigits-linux && ./ChaosDigits-linux` |
| 화면 없는 VM이나 서버 | `python3 chaosdigits.py --web` 또는 명령줄 |
| 명령만 | `pipx install git+https://github.com/VortexLabs-Arts/ChaosDigits` |

`python chaosdigits.py --web`은 **내 컴퓨터에서만**(`127.0.0.1`) 작은 서버를 띄우고 브라우저를 엽니다. 같은 템플릿, 같은 옵션, QR 코드, CSV, .zip을 10개 언어로 쓸 수 있습니다(아랍어는 오른쪽에서 왼쪽으로). 모든 것이 `chaosdigits.py` 안에 있어 CDN도 외부 파일도 없습니다. `--host 0.0.0.0`을 쓰면 페이지가 **비밀번호 없이** 네트워크에 보입니다(경고가 표시됩니다).

Linux에서 ChaosDigits는 `/proc`와 `/sys`에서 네이티브 센서 16개를 읽습니다(root 없이, 외부 명령 없이). 없는 것은 "실패"로 표시되고 나머지는 계속 동작합니다. `python chaosdigits.py --diagnostic`으로 각 소스의 상태를 볼 수 있습니다.

---

## 🤖 AI나 자동화 도구로 쓰기 쉬움

추측할 인터페이스가 없습니다. 함수 몇 개, 명령 하나, 패턴 하나, 숫자 하나뿐입니다. [`AGENTS.md`](AGENTS.md)가 몇 줄로 모든 것을 설명합니다. 도우미에게 "chaosdigits.py의 codes("MY-PREFIX-XXXX", n)을 써 줘"라고 말하기만 하면 됩니다.

---

## 🔬 무작위성은 어디서 오나요?

ChaosDigits는 컴퓨터의 센서(마우스, 시계, CPU 지터, 네트워크, 창 등)를 읽습니다: Windows에서 **소스 33개**, Linux에서 **24개**, macOS에서 **7개**. 각 측정값은 **ASCII**로 바뀌고, **27개의 수학 공식으로 된 분쇄기**에서 섞인 뒤, 항상 `os.urandom`과 섞입니다. 문자는 **치우침 없이** 뽑힙니다. **자세히** 버튼은 소스와 그 OK / 실패 상태를 보여 줍니다. 아무것도 컴퓨터 밖으로 나가지 않습니다. 클립보드 내용, 창 제목, 누른 키는 절대 읽지 않습니다.

---

## ✅ 프로젝트 진행 상황

- [x] 템플릿 7개: 숫자, 프로모션 코드, 라이선스 키, PIN 코드, 문자 + 숫자, 기억하기 쉬운, QR 티켓
- [x] 접두사, 구분 기호, 길이 칸과 실시간 회색 예시(생성되지 않음)
- [x] 10개 언어(en, fr, de, ar, ja, zh, ko, it, es, hi), 🌐 메뉴, 첫 실행 시 시스템 언어
- [x] 부적절한 단어 거르기(en, fr, es, de, it, 0/1/3/4/5 변형 포함)
- [x] 순수 Python QR 코드, 코드별 PNG, 모든 QR 코드를 .zip으로
- [x] 기억하기 쉬운 코드(단어 2~3개 + 숫자 4개, 영어와 프랑스어)
- [x] 검사 문자(Damm 알고리즘)와 "코드 확인"
- [x] 코드 절대 반복하지 않기(로컬 SQLite 기록)
- [x] `#`으로 번호 매기기와 "시작 번호"
- [x] Excel용 CSV(번호, 코드, 날짜와 시간, BOM이 있는 UTF-8)
- [x] `--web`에서도 같은 기능, 아랍어는 오른쪽에서 왼쪽으로
- [x] 창을 먼저 표시, 센서는 백그라운드에서 읽기, 마우스는 50ms마다 읽기
- [x] 라이브러리, 명령줄, `--diagnostic`, `pip`/`pipx`, `AGENTS.md`
- [x] Windows, Ubuntu, macOS와 tkinter 없는 Python 3.8 컨테이너에서 CI, 자동 스크린샷
- [ ] 원어민의 번역 검토([CONTRIBUTING.md](CONTRIBUTING.md) 참고)
- [ ] 아랍어용 Tk 창의 오른쪽에서 왼쪽 배치(`--web` 페이지는 이미 지원)
- [ ] 실제 Windows PC와 실제 Linux 노트북에서 소스 테스트
- [ ] `ChaosDigits.exe`와 `ChaosDigits-linux`(+ SHA-256) 릴리스

---

## 🛠️ 소스 코드에서

Python 3.8 이상과 창을 위한 의존성 하나(엔진, 명령줄, `--web`에는 의존성이 없음): `pip install customtkinter`, 그다음 `python main.py`. 빌드: `build.bat`(Windows) 또는 `./build.sh`(Linux). 테스트: `python tests/test_moulin.py`, `python tests/test_v3.py`, `python tests/test_v4.py`.

---

## 🙏 만든 이와 라이선스

VortexLabs Arts가 만들었습니다. ASCII 수족관, QR 인코더, PNG 작성기, 단어 목록은 ChaosDigits를 위해 작성되었으며 제3자 코드는 없습니다. 번역: [CONTRIBUTING.md](CONTRIBUTING.md) 참고.

MIT 라이선스: 마음껏 쓰세요!
