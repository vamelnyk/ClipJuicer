# AI skill guide

ClipJuicer ships as an [Agent Skill](https://agentskills.io): a folder with a `SKILL.md`
file that Claude, ChatGPT/Codex and many other agents can load. In skill mode the
assistant you're chatting with does the labeling and writes the summaries itself. You
need **no API key**. The bundled CLI handles the mechanical parts: finding files,
parsing transcripts, checking labels and cutting video with ffmpeg.

For the short version, see [Quick start: AI skill](../README.md#quick-start-ai-skill).

## Build

```bash
git clone https://github.com/vamelnyk/VideoInsightsLabeling && cd VideoInsightsLabeling
python tools/build_skill.py          # → dist/clipjuicer/ and dist/clipjuicer.zip
```

The build copies `skill/clipjuicer/` together with the Python sources, so the skill runs
without `pip install -e .`.

## Install

| App | How | What works |
|-----|-----|------------|
| **Claude.ai / Claude Desktop** | Settings → Capabilities → Skills → upload `dist/clipjuicer.zip`. Code execution must be on | Analysis, labels and summaries. Clips only for videos under the 30 MB upload limit |
| **Claude Code** | `python tools/build_skill.py --install ~/.claude/skills`, or copy into a project's `.claude/skills/` | Everything, on local files of any size |
| **ChatGPT / Codex** | Add the folder or zip as described in OpenAI's skills docs. Codex reads a skills folder such as `~/.codex/skills` | Desktop app and CLI see local files: everything |
| **Other agents** (Cursor, Gemini CLI, Copilot, …) | Copy `dist/clipjuicer/` into the agent's skills directory | Depends on the agent's shell and file access |

Menu names and skill folder locations change between app versions. Check the app's
current docs if a path above doesn't match.

## Use

Share the recording, the transcript or the whole meeting download, then ask in plain
words:

> Here's the Zoom download from yesterday's customer interview. Find the main pain
> points and cut a short clip for each.

> Summarize these three podcast transcripts by topic and give me the best quotes with
> timestamps.

The assistant then works through these steps:
1. Finds the recordings.
2. Asks briefly what they are about and which labels to use.
3. Labels the transcript.
4. Writes summaries.
5. Renders clips when it has the video and ffmpeg.

## Good to know

- **Large videos.** Chat apps cap uploads (Claude.ai: 30 MB per file), and an hour of
  meeting video is usually bigger. Upload just the transcript (`.vtt`). You'll get the
  analysis and a clip table, plus a `clipjuicer render` command to cut the clips on your
  own machine. Local agents (Claude Code, Codex CLI) render directly.
- **ffmpeg** is needed to render. `scripts/setup.sh` checks for it and installs the
  Python dependencies (`click pydantic pyyaml rich pillow`).
- **No transcript** means Whisper (`pip install faster-whisper`). That's slow on CPU, so
  it's only practical with local agents. Prefer exporting the transcript from Zoom or
  Teams.
- **`scripts/clipjuicer`** runs the bundled sources and falls back to an installed
  `clipjuicer`.

## How it works

The skill drives the [agent-mode commands](cli.md#agent-mode-commands):

```
ingest → prepare-labels → (assistant writes labels_draft.json) → apply-labels
       → prepare-summaries → (assistant writes summaries/*.md) → render
```

The assistant gets the same labeling rules as the API pipeline, so both modes produce
the same kind of output. The skill's own instructions are in
[`skill/clipjuicer/SKILL.md`](../skill/clipjuicer/SKILL.md).

## Edit the skill

Edit `skill/clipjuicer/` (instructions and references) or `src/` (code), then rebuild
with `python tools/build_skill.py` and re-upload or reinstall.
