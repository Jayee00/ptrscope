<div align="center">

# ptrscope

**See what your C++ program is really doing in memory, one line at a time.**

Stack frames, heap blocks, pointer arrows, and raw bytes from your actual code, in one page you can step through.

![C++20](https://img.shields.io/badge/C%2B%2B-20-89b4fa?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.8%2B-cba6f7?style=flat-square)
![Works with any editor](https://img.shields.io/badge/editor-any-a6e3a1?style=flat-square)
![License: MIT](https://img.shields.io/badge/license-MIT-f9e2af?style=flat-square)

<img src="docs/demo.gif" alt="ptrscope stepping through a C++ program, with pointer arrows moving between the stack and heap" width="900">

[Install](#install) · [Usage](#usage) · [Editor setup](#use-it-from-your-editor) · [How it works](#how-it-works) · [Limits](#limits)

</div>

## Why

Pointers are hard to picture. A debugger shows you a list of values, and print statements show you even less. ptrscope runs your real program with a real compiler and draws what happened, so you can move forward and backward through time and watch memory change.

## What you can see

| | |
|---|---|
| **Stack frames** | Each function call appears with its variables, then disappears when it returns |
| **Pointer arrows** | Every pointer draws an arrow to the thing it points at |
| **Heap blocks** | Memory from `new` shows up as it's created, including what's inside |
| **Leaks and freed memory** | Deleted blocks turn red, and blocks nothing points to get flagged as leaks |
| **Raw bytes** | Press `B` to see how values are actually stored |
| **Crashes** | The page stops on the exact line that crashed and shows why |
| **Plain-English notes** | Each step tells you what just changed |

<div align="center">
<img src="docs/bytes.png" alt="Byte view showing each variable's individual bytes under its value" width="800">
</div>

## Install

You need Python 3.8 or newer, `clang++`, and LLDB. There are no packages to install with `pip`.

| System | Setup | Status |
|---|---|---|
| **macOS (Apple Silicon)** | `xcode-select --install` | Tested |
| **macOS (Intel)** | `xcode-select --install` | Should work, not tested yet |
| **Linux** | `sudo apt install clang lldb python3-lldb` | Should work, not tested yet |
| **Windows** | Use [WSL](https://learn.microsoft.com/windows/wsl/install), then follow the Linux steps | Should work, not tested yet |

Then download ptrscope and make the command available everywhere:

```bash
git clone https://github.com/Jayee00/ptrscope.git
cd ptrscope
sudo mkdir -p /usr/local/bin
sudo ln -s "$PWD/ptrscope" /usr/local/bin/ptrscope
```

## Usage

```bash
ptrscope my_program.cpp
```

The page opens in your browser. Try one of the included programs:

```bash
ptrscope examples/space_mission.cpp
```

| Key | Action |
|---|---|
| `→` / `←` | Next or previous step |
| `Space` | Play or pause |
| `B` | Show or hide raw bytes |

| Option | What it does |
|---|---|
| `-i`, `--input FILE` | Use this file as the program's typed input |
| `-o`, `--out FILE` | Save the page somewhere specific, such as to share it |
| `--max-steps N` | Stop after this many steps (default: 400) |
| `--no-open` | Save the page without opening a browser |

To use a different compiler, set `CXX`, as in `CXX=g++ ptrscope my_program.cpp`.

Each run replaces the last page, so traces don't pile up on your disk. The page is a single file with nothing else required, so to share one, save it with `--out` and send it to a friend.

## Use it from your editor

ptrscope is a terminal command, so it works with anything that can run one.

<details>
<summary><b>VS Code</b></summary>

Add this to `.vscode/tasks.json`, then run it with **Tasks: Run Task**:

```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "ptrscope",
      "type": "shell",
      "command": "ptrscope \"${file}\"",
      "problemMatcher": []
    }
  ]
}
```
</details>

<details>
<summary><b>Zed</b></summary>

Add this to your `tasks.json`:

```json
[
  {
    "label": "ptrscope",
    "command": "ptrscope \"$ZED_FILE\""
  }
]
```
</details>

<details>
<summary><b>CLion and other JetBrains IDEs</b></summary>

Go to **Settings > Tools > External Tools** and add a tool with `ptrscope` as the program and `"$FilePath$"` as the arguments.
</details>

<details>
<summary><b>Vim and Neovim</b></summary>

```vim
:!ptrscope %
```
</details>

## How it works

```mermaid
flowchart LR
    A[your .cpp file] --> B[clang++ with debug info]
    B --> C[LLDB steps through each line]
    C --> D[Python records memory at every step]
    D --> E[one HTML page you can explore]
```

ptrscope compiles your file with debug info, then uses LLDB to run it one line at a time. At each stop it records every variable, follows pointers into the heap, and notes each `new` and `delete`. All of that goes into one HTML file.

## Limits

- It traces one `.cpp` file at a time.
- It only follows code in that file, so standard library internals are skipped.
- Long programs stop at 400 steps unless you raise `--max-steps`.
- Programs waiting for typed input need `--input`.
- Multithreaded programs aren't supported.

ptrscope compiles and runs the code you give it, so only use it on code you trust.

## Acknowledgments

Inspired by visual learning tools like [Python Tutor](https://pythontutor.com) and [Learn Git Branching](https://learngitbranching.js.org). Built with help from [Claude](https://claude.com/claude-code).

## License

[MIT](LICENSE)
