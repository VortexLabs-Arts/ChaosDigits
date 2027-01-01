# Contributing to ShintMikuji

Thank you for wanting to help! ShintMikuji stays small on purpose. The package `shintmikuji/` keeps its layers apart:

- `core.py`: generation (`secrets`, HMAC-DRBG), patterns, alphabets, filter, check character, numbering. Standard library only, no system-specific code.
- `chaos.py`, `sensors_common.py`, `sensors_windows.py`, `sensors_linux.py`: Chaos mode, loaded only when it is used.
- `qr.py`, `registry.py`, `words.py`, `i18n.py`, `export.py`, `cli.py`, `web.py`.
- `ui/` (window, theme, aquarium): the only place that uses customtkinter. `main.py` starts the window, `python -m shintmikuji` the command.

## 🌐 Native speakers wanted

ShintMikuji speaks 10 languages: English, Français, Deutsch, العربية, 日本語, 中文, 한국어, Italiano, Español and हिन्दी. The translations were written without a native speaker's review, so they may contain errors or sound unnatural. If one of these languages is yours, your corrections are very welcome.

**Interface texts** live in a single dictionary, `TEXTES`, in `shintmikuji/i18n.py`: one block per language, the same keys everywhere.

1. Find your language block (for example `"ja": {`) and change the text on the right of each key.
2. Keep every placeholder in braces exactly as it is (`{n}`, `{code}`, `{max}`, `{file}`…), and keep words such as `digits`, `letters`, `alnum`, `--web`, `os.urandom` or `SHINTMIKUJI_EFFECTS=off`: they are values the program understands.
3. Keep button labels short: the 7 preset buttons share one row.
4. Run the tests: `python tests/test_v4.py` checks that no key or placeholder is missing in any language.

**The README** is in English only.

**Arabic**: the `--web` page is right to left. The Tk window shapes Arabic letters itself on Linux, but its layout stays left to right: help is welcome there too.

**A new language?** Add its code to `LANGUES`, its own name to `NOMS_LANGUES`, a block to `TEXTES`, and, if it needs a special font in the window, a list of font names to `POLICES` in `shintmikuji/ui/fenetre.py`.

## 🧪 Before a pull request

```bash
python tests/test_moulin.py
python tests/test_v3.py
python tests/test_v4.py
python tests/test_v5.py
python tests/test_v6.py
python tests/test_page.py
python tests/test_reprise.py
python tests/test_fenetre.py
python -m pyflakes shintmikuji tests main.py shintmikuji.py
```

The rules that never change:
- the engine uses only the Python standard library and works on Python 3.8+, Windows, Linux and macOS;
- by default every code comes from `os.urandom` and no sensor is read; `import shintmikuji` loads neither ctypes nor tkinter and takes under 50 ms;
- Chaos mode is educational: its sensors are always mixed with `os.urandom`, never used alone;
- 1000 codes in under 0.5 s;
- no question asked to the user, and a source that fails shows "Failed" without crashing;
- nothing leaves the computer.

## 📄 License

By contributing, you agree that your contribution is published under the MIT license of the project.
