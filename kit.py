"""Local workstation management for the AI Video Studio. Python 3.11+."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
ENV = ROOT.parent / (ROOT.name + "-env")
PY = ENV / ("Scripts/python.exe" if WINDOWS else "bin/python")
STUDIO = ROOT / "core/skills/video-review/scripts"
SKILLS = ["motion-video", "screen-recording-edit", "video-review"]


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def run(*args, cwd=ROOT, capture=False):
    result = sp.run(args, cwd=cwd, check=True, stdout=sp.PIPE if capture else None,
                    text=True, encoding="utf-8", errors="replace")
    return result.stdout.strip() if capture else None


def version():
    return (ROOT / "VERSION").read_text().strip()


def plan(agent, core_only, home):
    sources = [ROOT / "core/skills" / name for name in SKILLS]
    legacy = home / ".codex/skills"
    modern = home / ".agents/skills"
    codex = modern
    if any(os.path.lexists(legacy / s.name) for s in sources):
        codex = legacy
        require(not any(os.path.lexists(modern / s.name) for s in sources)
                or agent == "claude", "Duplicate Codex locations. Reconcile before linking.")
    paths = {"codex": codex, "claude": home / ".claude/skills"}
    links = []
    for key, parent in paths.items():
        if agent not in ("both", key):
            continue
        for source in sources:
            require((source / "SKILL.md").is_file(), f"Missing skill {source}")
            dest = parent / source.name
            if os.path.lexists(dest):
                require(dest.resolve() == source.resolve(),
                        f"Conflict at {dest}. Compare existing work first. Nothing replaced.")
                print("Linked", dest)
            else:
                print("Missing", dest)
                links.append((dest, source))
    return links


def link(links):
    for dest, source in links:
        dest.parent.mkdir(parents=True, exist_ok=True)
        if WINDOWS:
            run("powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
                "$ErrorActionPreference='Stop'; New-Item -ItemType Junction -Path '"
                + str(dest).replace("'", "''") + "' -Target '"
                + str(source).replace("'", "''") + "' | Out-Null")
        else:
            dest.symlink_to(source, target_is_directory=True)
        require(dest.resolve() == source.resolve(), f"Link failed at {dest}")


def setup(args):
    links = plan(args.agent, args.core_only, Path.home())
    for tool in ["ffmpeg", "ffprobe"]:
        require(shutil.which(tool), f"Missing {tool}. See SETUP.md.")
        run(tool, "-version", capture=True)
    require(not ENV.is_symlink() and ENV.resolve() == ENV, "Unexpected environment link.")
    if ENV.exists():
        require((ENV / ".kit-environment").is_file(), f"Existing external environment {ENV}. Inspect it before setup.")
    if not ENV.exists():
        run(sys.executable, "-m", "venv", ENV)
        (ENV / ".kit-environment").write_text("AI Video Studio")
    require((ENV / "pyvenv.cfg").is_file() and PY.is_file(), f"Inspect existing folder {ENV}")
    run(PY, "-c", "import tkinter,sys; assert sys.version_info >= (3,11)")
    deps = ["-r", ROOT / "core/requirements.txt"]
    if args.onnx:
        deps.append("onnxruntime")
    run(PY, "-m", "pip", "install", *deps)
    run(PY, "-m", "pip", "check")
    run(PY, "-c", "import PIL,numpy,scipy,tkinter" + (",onnxruntime" if args.onnx else ""))
    if args.motion:
        npm = shutil.which("npm.cmd" if WINDOWS else "npm")
        require(npm and shutil.which("node"), "Install Node.js LTS with npm first.")
        starter = ROOT / "core/skills/motion-video/starter"
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "starter"
            shutil.copytree(starter, copy, ignore=shutil.ignore_patterns("node_modules", "out", ".venv"))
            run(npm, "ci", cwd=copy)
            run(npm, "run", "typecheck", cwd=copy)
    if args.demo:
        with tempfile.TemporaryDirectory() as tmp:
            inputs, review = Path(tmp) / "samples", Path(tmp) / "review"
            run(PY, "-B", STUDIO / "studio_demo.py", inputs)
            run(PY, "-B", STUDIO / "studio.py", inputs, review, "--project", "Demo", "--version", "V1")
            require((review / "Editor.html").is_file(), "Missing demo editor.")
    link(links)
    print("Setup complete.", PY, "Start a new agent session.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest="action", required=True)
    for name in ["setup", "check"]:
        sub = cmds.add_parser(name)
        sub.add_argument("--agent", choices=["codex", "claude", "both", "none"], default="both")
        sub.add_argument("--core-only", action="store_true")
        if name == "setup":
            for opt in ["demo", "onnx", "motion"]:
                sub.add_argument("--" + opt, action="store_true")
    cmds.add_parser("studio")
    args = parser.parse_args()
    print("AI Video Studio", version(), flush=True)
    if args.action == "setup":
        setup(args)
    elif args.action == "studio":
        require(PY.is_file(), "Run setup first.")
        run(PY, "-B", STUDIO / "studio_start.py")
    else:
        links = plan(args.agent, args.core_only, Path.home())
        for tool in ["ffmpeg", "ffprobe", "node", "npm"]:
            print(tool, shutil.which(tool) or "missing")
        print("Python environment", PY)
        require(PY.is_file(), "Run setup first.")
        run(PY, "-c", "import PIL,numpy,scipy,tkinter")
        require(not links and shutil.which("ffmpeg") and shutil.which("ffprobe"), "Run setup.")


if __name__ == "__main__":
    try:
        main()
    except sp.CalledProcessError as exc:
        sys.exit(f"{Path(exc.cmd[0]).name} failed ({exc.returncode}). See output above.")
