# Install the AI Video Studio

Extract the ZIP or use a clone. Keep the folder in a permanent, writable location. Open a terminal in the directory containing VERSION. For ZIP installs you need no GitHub account. No agent subscription is required for the standalone HTML editor.

## Automatic prerequisites

For a first installation use .\SETUP.ps1 --tools --demo on Windows with WinGet or sh SETUP.sh --tools --demo on macOS with Homebrew. Put --tools first. This explicitly requests system packages as needed for setup. Add --motion for Node.js and the starter test. Accept package manager prompts only after reviewing them. If PATH has not refreshed, reopen the terminal and repeat without --tools. For manual prerequisites follow the platform instructions below.

## Windows

Use Python 3.13 with Tk and the Python launcher, FFmpeg and ffprobe. For a new workstation with WinGet, run the following for missing prerequisites and reopen PowerShell.

~~~powershell
winget install --id Python.Python.3.13 -e
winget install --id Gyan.FFmpeg -e
~~~

~~~powershell
.\SETUP.ps1 --demo
.\SETUP.ps1 check
.\SETUP.ps1 studio
~~~

If scripts are restricted, use py -3.13 kit.py setup --demo, py -3.13 kit.py check and py -3.13 kit.py studio. Leave your system execution policy unchanged.

## macOS

With [Homebrew](https://brew.sh) available, install missing prerequisites and run the helper from Terminal.

~~~sh
brew install python@3.13 python-tk@3.13 ffmpeg
sh SETUP.sh --demo
sh SETUP.sh check
sh SETUP.sh studio
~~~

## What gets installed

Setup selects Python 3.11+ and creates an isolated environment next to the kit with the suffix -env. It installs Pillow, NumPy and SciPy with pip. Internet access is needed for uncached packages. The demo generates temporary landscape and portrait clips and checks that the HTML editor builds. For real work select an MP4 folder and a separate output directory outside the kit. Open Editor.html in Chrome or Edge with WebGL 2. Keep its media folder beside it.

Setup links skills to both agents by default. It uses ~/.agents/skills on new Codex installations, preserves existing ~/.codex/skills links and uses ~/.claude/skills for Claude Code. It stops on conflicts. Compare existing files before moving any aside. Restart the agent after setup. Use --agent codex or --agent claude for one agent only. Use --agent none for standalone editing without skill links. Repeat the same selection with check. These options leave existing links intact.

Append --onnx to setup for ONNX Runtime. Supply compatible model files separately. Append --motion to test the Remotion starter with Node.js LTS and npm installed. This runs npm ci and typecheck on a temporary copy. Copy the starter into each new project and run npm ci there. The score generator has its own pinned requirements in starter/requirements.txt. Use a separate compatible Python environment for those pins.

Rerun setup after dependency changes. Use check for a read-only local diagnostic. Existing environments are reused. If you moved the folder, inspect old links and recreate the environment before continuing.
