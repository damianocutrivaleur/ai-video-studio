# AI Video Studio

Turn a folder of recordings into a local review editor. Compare audio takes, adjust color, correct captions and mark cuts across clips. Three agent skills cover editing, motion graphics and review.

**Start here** · [Italian quick start](INIZIA.md) · [Installation](SETUP.md) · [Terms](LICENSE.md) · [Third-party credits](NOTICES.md)

## First project

Extract the release ZIP into a permanent folder. Open a terminal in the folder containing VERSION. Read the scripts before running them. These commands use WinGet or Homebrew to install missing tools. Omit --tools if Python 3.11+ with Tk and FFmpeg are already available.

**Windows · PowerShell**

~~~powershell
.\SETUP.ps1 --tools --demo
.\SETUP.ps1 studio
~~~

**macOS · Terminal with Homebrew**

~~~sh
sh SETUP.sh --tools --demo
sh SETUP.sh studio
~~~

Choose a folder with MP4 clips. Pick a separate output location outside the kit. For the first run skip optional masks and custom LUTs. Open Editor.html in Chrome or Edge and keep its media directory beside it. The editor interface is in Italian. The demo is synthetic and temporary. Windows has been tested. Native macOS testing is pending.

## Workflows

- [Review](core/skills/video-review/STUDIO.md) covers playback, captions, notes, grading and multiple takes.
- [Interviews](core/skills/screen-recording-edit/INTERVIEWS.md) covers synchronization, cut suggestions and rendering approved edits. Review suggested cuts before exporting.
- [Motion graphics](core/skills/motion-video/PIPELINE.md) uses an optional Remotion starter. Install dependencies in a copy outside the toolkit.

The HTML editor can run locally without an AI account. Agent services, package downloads, online voices and web fonts can require a connection. Check permissions before sending footage, transcripts or other personal material to an external service.

## Updates

For ZIP installs, close the app and preserve the old folder as a backup. Extract the latest release into the same original path, then repeat setup. Keep personal projects outside that path. With Git, run git pull --ff-only in a clean checkout and repeat setup. New agent sessions will see the updated skills.
