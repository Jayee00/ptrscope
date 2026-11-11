<div align="center">

# ptrscope

**See what your C++ program is really doing in memory, one line at a time.**

Stack frames, heap blocks, pointer arrows, and raw bytes from your actual code, in one page you can step through.

![C++20](https://img.shields.io/badge/C%2B%2B-20-89b4fa?style=flat-square)
![Python](https://img.shields.io/badge/Python-3.8%2B-cba6f7?style=flat-square)
![Works with any editor](https://img.shields.io/badge/editor-any-a6e3a1?style=flat-square)
![License: MIT](https://img.shields.io/badge/license-MIT-f9e2af?style=flat-square)

<img src="docs/demo.gif" alt="ptrscope stepping through a C++ program, with pointer arrows moving between the stack and heap" width="900">

[macOS](#macos) · [Linux](#linux) · [Windows](#windows) · [Using the page](#using-the-page) · [Options](#options) · [Editor setup](#use-it-from-your-editor) · [Troubleshooting](#troubleshooting)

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
| **Dangling pointers** | Pointers to freed memory get a dashed red arrow and a warning |
| **Unset variables** | Variables declared without a value show `?` until something is stored in them |
| **What changed** | Changed values get a yellow outline and show what they were before |
| **Guided or Raw** | Guided explains each line in plain English. Press `D` for Raw mode with addresses, sizes, and fewer words |
| **Raw bytes** | Press `B` to see how values are actually stored |
| **Crashes** | The page stops on the exact line that crashed and shows why |
| **Problems list** | Lists crashes, leaks, freed memory being used, variables used before they're set, and runs that never end. Click one to jump straight to it |
| **Event jumps** | Skip to the next function call, return, `new`, or `delete`, or click any code line to jump to when it runs |
| **Plain-English notes** | Each step tells you what just changed |

<div align="center">
<img src="docs/bytes.png" alt="Byte view showing each variable's individual bytes under its value" width="800">
</div>

## Quick start

Pick your system and follow only that section. Each one takes about five minutes.

[Check what you have](#check-what-you-already-have) · [macOS](#macos) · [Linux](#linux) · [Windows](#windows)

ptrscope needs Python 3.8 or newer, `clang++`, and LLDB. The steps below install all three. There's nothing to install with `pip`.

### Check what you already have

You might already have everything. Run each command in a terminal. If it prints a version at least as new as the one listed, that part is done.

| Tool | Check it with | You need |
|---|---|---|
| Python | `python3 --version` | 3.8 or newer |
| C++ compiler | `clang++ --version` | clang 10 or newer (Apple clang 12 or newer on a Mac) |
| LLDB debugger | `lldb --version` | Any recent version |
| Git | `git --version` | Any version |

Last, check that LLDB can talk to Python, which is the part most likely to be missing. On a Mac:

```bash
PYTHONPATH="$(lldb -P)" /usr/bin/python3 -c "import lldb; print('LLDB Python support works')"
```

On Linux or WSL:

```bash
PYTHONPATH="$(lldb -P)" python3 -c "import lldb; print('LLDB Python support works')"
```

If it prints `LLDB Python support works`, skip to downloading ptrscope in your system's steps below. If a command says `command not found` or shows an older version, follow the install step for your system.

On a Mac, use `/usr/bin/python3` exactly as written. If you've installed another Python, for example with Homebrew, plain `python3` can't load LLDB, but ptrscope always uses Apple's Python, so it still works.

### macOS

Tested on Apple Silicon. Intel Macs should work but haven't been tested yet.

**1. Install the tools.** Open Terminal and run the command below. If it says they're already installed, you're set.

```bash
xcode-select --install
```

**2. Download ptrscope.**

```bash
cd ~
git clone https://github.com/Jayee00/ptrscope.git
cd ptrscope
```

**3. Try an example.** Your browser opens with the trace. Press `→` to step through it.

```bash
./ptrscope examples/space_mission.cpp
```

**4. Use it on your own code.** Type `./ptrscope ` with a space, drag your `.cpp` file from Finder into the Terminal window, and press Enter.

**5. Optional: run it from any folder.** Run this from inside the `ptrscope` folder. It asks for your Mac password, which stays hidden as you type.

```bash
sudo mkdir -p /usr/local/bin
sudo ln -s "$PWD/ptrscope" /usr/local/bin/ptrscope
```

Open a new Terminal window, then use it anywhere with `ptrscope main.cpp`. Don't move or delete the `ptrscope` folder afterward, because the command points to it.

### Linux

Should work, but not tested yet. These commands are for Ubuntu and Debian.

**1. Install the tools.**

```bash
sudo apt update
sudo apt install git clang lldb python3-lldb
```

**2. Download ptrscope.**

```bash
cd ~
git clone https://github.com/Jayee00/ptrscope.git
cd ptrscope
```

**3. Try an example.** Your browser opens with the trace. Press `→` to step through it.

```bash
./ptrscope examples/space_mission.cpp
```

**4. Use it on your own code.**

```bash
./ptrscope ~/my_project/main.cpp
```

**5. Optional: run it from any folder.** Run this from inside the `ptrscope` folder.

```bash
sudo ln -s "$PWD/ptrscope" /usr/local/bin/ptrscope
```

Open a new terminal, then use it anywhere with `ptrscope main.cpp`. Don't move or delete the `ptrscope` folder afterward.

### Windows

Should work, but not tested yet. ptrscope runs inside WSL, Windows' built-in Linux, because LLDB's Python support doesn't work on regular Windows.

**1. Install WSL.** Open PowerShell as administrator, run this, then restart your computer.

```powershell
wsl --install
```

After restarting, open **Ubuntu** from the Start menu and create a username and password when it asks.

**2. Install the tools.** In the Ubuntu window, run:

```bash
sudo apt update
sudo apt install git clang lldb python3-lldb
```

**3. Download ptrscope.**

```bash
cd ~
git clone https://github.com/Jayee00/ptrscope.git
cd ptrscope
```

**4. Try an example.** WSL can't always open your Windows browser, so save the page to your Windows Desktop and open it from there. Replace `YourName` with your Windows username.

```bash
./ptrscope examples/space_mission.cpp --out /mnt/c/Users/YourName/Desktop/trace.html
```

Then double-click `trace.html` on your Desktop.

**5. Use it on your own code.** Your Windows files are under `/mnt/c`. For example, a file in your Documents folder:

```bash
./ptrscope /mnt/c/Users/YourName/Documents/my_project/main.cpp --out /mnt/c/Users/YourName/Desktop/trace.html
```

**6. Optional: run it from any folder.** Run this from inside the `ptrscope` folder, then open a new Ubuntu window.

```bash
sudo ln -s "$PWD/ptrscope" /usr/local/bin/ptrscope
```

### No Git?

On this repo's GitHub page, click **Code**, then **Download ZIP**, and unzip it where you'll keep it. Then skip the `git clone` step and `cd` into the unzipped folder. If you get `permission denied`, see [Troubleshooting](#troubleshooting).

## Using the page

| Key | Action |
|---|---|
| `→` / `←` | Next or previous step |
| `Space` | Play or pause |
| `B` | Show or hide raw bytes |
| `Shift` + `→` / `←` | Next or previous event: a function call, return, `new`, or `delete` |
| Click a code line | Jump to the next time that line runs |
| `D` | Switch between Guided and Raw mode |

The line marked ▶ is the one about to run, with a short note under it explaining what it does, and ▷ marks the line that just ran. **What just happened** explains the last step, and **Program output** shows anything your program printed so far. If ptrscope spots a problem, a red **⚠ problems** button appears at the top. Click it to see each one and jump to where it happens. Hover over a pointer to bring its arrow to the front.

| You see | It means |
|---|---|
| Yellow outline with "was …" | This value just changed |
| Orange arrow | A pointer used by the current line. Other pointers are drawn dimmer |
| Yellow arrow | A pointer this step just changed |
| Green block | Memory on the heap, made with `new` |
| Red dashed block marked ✕ | Freed memory |
| Red dashed block marked ⚠ Leak | Memory nothing points to anymore, so it can't be freed |
| Red dashed arrow | A dangling pointer, still aimed at freed memory |
| `?` | A variable with no value stored yet |

ptrscope starts in **Guided** mode, which hides addresses and sizes and explains each line. If you already know your way around, press `D` for **Raw** mode, which shows addresses, sizes, and full values with fewer words. ptrscope remembers your choice. The plain-English notes cover common statements, so some lines won't have one. The problems list is a best guess from the run and your code, so treat it as a lead to check, not a guarantee.

## Options

| Option | What it does |
|---|---|
| `-i`, `--input FILE` | Use this file as the program's typed input |
| `-o`, `--out FILE` | Save the page somewhere specific, such as to share it |
| `--max-steps N` | Stop after this many steps (default: 400) |
| `--no-open` | Save the page without opening a browser |
| `-h`, `--help` | Show every option |

**Programs that read input.** ptrscope can't type for you while it runs, so put the input in a text file first:

```bash
echo "21" > input.txt
ptrscope main.cpp --input input.txt
```

**Sharing a trace.** Each run replaces the last page, so traces don't pile up on your disk. To keep one, save it somewhere else. It's a single file, and anyone can open it in a browser with nothing to install.

```bash
ptrscope main.cpp --out ~/Desktop/my_trace.html
```

**Using another compiler.** Set `CXX`, as in `CXX=g++ ptrscope main.cpp`.

## Use it from your editor

ptrscope is a terminal command, so it works with anything that can run one. These setups assume you did the optional last step of the [Quick start](#quick-start), so `ptrscope` runs from any folder.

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

## Troubleshooting

<details>
<summary><b>ptrscope: command not found</b></summary>

Either run it from its folder as `./ptrscope`, or do the optional last step of the [Quick start](#quick-start) for your system and open a new terminal window. If you moved or deleted the folder afterward, run that step again from the new location.
</details>

<details>
<summary><b>permission denied: ./ptrscope</b></summary>

Run `chmod +x ptrscope` in the `ptrscope` folder, then try again.
</details>

<details>
<summary><b>ptrscope needs LLDB</b></summary>

LLDB isn't installed. Run the install-the-tools step for your system in the [Quick start](#quick-start).
</details>

<details>
<summary><b>No module named 'lldb'</b></summary>

LLDB is installed, but its Python support isn't. On Linux or WSL, run `sudo apt install python3-lldb`. On a Mac, run `xcode-select --install` again. To confirm it's fixed, run the LLDB check in [Check what you already have](#check-what-you-already-have).
</details>

<details>
<summary><b>Fix the compile errors above</b></summary>

Your code didn't compile, so there was nothing to run. The compiler's message above it says which line to fix.
</details>

<details>
<summary><b>The page says it stopped after 400 steps</b></summary>

Your program ran longer than the limit, often because of an infinite loop. If it's just a long program, raise the limit with `--max-steps 2000`.
</details>

<details>
<summary><b>The browser didn't open</b></summary>

The terminal prints where the page was saved. Open that file in any browser. On Windows, use `--out` to save it to your Desktop, as shown in the [Windows](#windows) steps.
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

## Uninstall

If you made `ptrscope` run from any folder, remove that shortcut, then delete the folder:

```bash
sudo rm /usr/local/bin/ptrscope
rm -rf ~/ptrscope
```

## Acknowledgments

Inspired by visual learning tools like [Python Tutor](https://pythontutor.com) and [Learn Git Branching](https://learngitbranching.js.org). Built with help from [Claude](https://claude.com/claude-code).

## License

[MIT](LICENSE)
