# ClipJuicer

Squeeze the juice out of your recordings. Give ClipJuicer meeting, interview, talk or
podcast recordings (or just their transcripts), and you get back:

- **Labels**: every moment tagged with your themes (insight, pain point, demo, …)
- **Summaries**: one markdown write-up per label, with quotes and timestamps
- **Clips and reels**: the best moments cut out, optionally with headline and subtitles

```
       1h Zoom   Teams dl   transcript
     ┌──────┐   ┌──────┐   ┌──────┐
     │ >1h  │   │ >45m │   │ .vtt │
     │ .mp4 │   │ .zip │   │"...."│
     └──┬───┘   └──┬───┘   └──┬───┘
        └──────────┼──────────┘
                   ▼
        ╔═════════════════════╗
        ║   ┌─────────────┐   ║
        ║   │▓▓▓▓▓▓▓▓▓▓▓▓▓│   ║==o   <- pull lever:
        ║   │░░ SQUEEZE ░░│   ║         $ clipjuicer run
        ║   └──────┬──────┘   ║
        ╚══════════╪══════════╝
                   │  transcribe → label → summarize → render
                   ▼
            ·  drip · drip · drip  ·
   ┌─────────┐ ┌─────────┐ ┌─────────┐   ┌──────────────┐
   │≈≈≈≈≈≈≈≈≈│ │≈≈≈≈≈≈≈≈≈│ │≈≈≈≈≈≈≈≈≈│   │ ░▒░▒░▒░▒░▒░▒ │
   │  clips  │ │summaries│ │  reels  │   │ pulp bin:    │
   │  *.mp4  │ │  *.md   │ │  *.mp4  │   │  off_topic,  │
   │ 0:12-42 │ │ quotes! │ │ 1/label │   │  "um, uh..." │
   └─────────┘ └─────────┘ └─────────┘   └──────────────┘
      100% fresh-squeezed insight · zero small talk added
```

## Choose your path

| I want to… | Use |
|------------|-----|
| Run it on my machine, script it, process many files | [**CLI**](#quick-start-cli) (needs an Anthropic API key) |
| Ask Claude, ChatGPT or another assistant to do it | [**AI skill**](#quick-start-ai-skill) (no API key) |

## Quick start: CLI

Needs Python 3.10+ and [FFmpeg](https://ffmpeg.org/download.html) 6+ (with `ffprobe`).

```bash
git clone https://github.com/vamelnyk/VideoInsightsLabeling && cd VideoInsightsLabeling
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[captions]"          # installs `clipjuicer` (alias `cj`)
export ANTHROPIC_API_KEY=sk-ant-...
```

```bash
# A Zoom/Teams download (folder or .zip), interview labels
clipjuicer run --videos ~/Downloads/zoom.zip --context "Customer interviews" --preset interview

# A folder of talks, with standalone captioned clips
clipjuicer run --videos ./talks/ --context "Dev conference day 1" --preset conference --export-clips --captions

# Your own labels
clipjuicer init-context --preset interview -o context.yaml   # edit it, then:
clipjuicer run --videos ./recordings/ --context context.yaml
```

Results land in `./output/`. → [All commands and flags](docs/cli.md)

## Quick start: AI skill

```bash
git clone https://github.com/vamelnyk/VideoInsightsLabeling && cd VideoInsightsLabeling
python tools/build_skill.py           # → dist/clipjuicer.zip
```

| App | Install |
|-----|---------|
| Claude.ai / Desktop | Settings → Capabilities → Skills → upload `dist/clipjuicer.zip` |
| Claude Code | `python tools/build_skill.py --install ~/.claude/skills` |
| ChatGPT / Codex | Add the zip or folder per OpenAI's skills docs (e.g. `~/.codex/skills`) |
| Other agents | Copy `dist/clipjuicer/` into the agent's skills folder |

Then share your files and ask, e.g. *"Here's yesterday's Zoom download. Find the main
pain points and cut a clip for each."* Web chats cap uploads (Claude.ai: 30 MB), so
share the transcript there; local agents can cut clips from full videos.
→ [Skill guide](docs/skill.md)

## Inputs at a glance

- Videos: `.mp4 .mov .mkv .avi .webm .m4v`, transcribed with Whisper if there's no transcript
- Transcripts: `.vtt` / `.srt` with speaker names (Zoom, Teams, …), used instead of Whisper
- Meeting downloads: whole Zoom/Teams folders or `.zip` files, matched up automatically
- A transcript or audio file without video: you get labels and summaries, no clips

→ [Inputs](docs/inputs.md)

## Outputs at a glance

```
output/
  <recording>/transcript.txt, labels.json
  summaries/<label>.md
  reels/<label>.mp4             one reel per label
  reels/<label>/01_….mp4        one clip per moment (--export-clips)
```

→ [Outputs](docs/outputs.md)

## Documentation

| Page | What's in it |
|------|--------------|
| [CLI guide](docs/cli.md) | Common tasks, every command and flag, resuming runs, configuration |
| [AI skill guide](docs/skill.md) | Install per app, usage, limits, how the skill works |
| [Context and labels](docs/context.md) | Presets, YAML reference, speakers, examples |
| [Inputs](docs/inputs.md) | Zoom/Teams/Meet layouts, pairing rules |
| [Outputs](docs/outputs.md) | Folder layout, `labels.json` format |
| [How it works](docs/how-it-works.md) | Pipeline stages, error handling, code layout |
