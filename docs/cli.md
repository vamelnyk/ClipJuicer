# CLI guide

Every `clipjuicer` command, grouped by what you want to do. For first-time setup, see
[Quick start: CLI](../README.md#quick-start-cli).

`cj` is a short alias for `clipjuicer`. `vil` (the old name) still works.

**Contents:** [Common tasks](#common-tasks) · [`run`](#run--full-pipeline) ·
[`ingest`](#ingest--inspect-inputs) · [`transcribe`](#transcribe) ·
[`import-transcript`](#import-transcript) · [`label`](#label) · [`render`](#render) ·
[Agent-mode commands](#agent-mode-commands) · [`init-context`](#init-context) ·
[Resuming runs](#resuming-runs) · [Configuration](#configuration)

---

## Common tasks

```bash
# A Zoom/Teams download (folder or .zip) with the default interview labels
clipjuicer run --videos ~/Downloads/zoom.zip --context "Customer interviews" --preset interview

# Every video in a folder, using a custom YAML context
clipjuicer run --videos ./recordings/ --context context.yaml

# Mix individual files and folders
clipjuicer run --videos keynote.mp4 --videos ./day2_talks/ --context context.yaml

# Standalone clips with burned-in headline and subtitles
clipjuicer run --videos ./recordings/ --context context.yaml --export-clips --captions

# See what would happen, without running anything
clipjuicer run --videos ./recordings/ --context context.yaml --dry-run

# Transcribe and label only: no summaries, no video output
clipjuicer run --videos *.mp4 --context context.yaml --skip-reels --no-summaries

# Re-render after hand-editing labels.json
clipjuicer run --videos *.mp4 --context context.yaml --skip-transcription --skip-labeling

# Only the highlight reel (repeat --labels for more)
clipjuicer render --output ./output --context context.yaml --labels highlight
```

---

## `run` — full pipeline

Transcribe, label, summarize and render in one command. It needs `ANTHROPIC_API_KEY`
for labeling and summaries.

```bash
clipjuicer run --videos talk1.mp4 interview.mp4 --context context.yaml --output ./output
```

| Flag | Description |
|------|-------------|
| `--videos`, `-v` | Video files, folders or `.zip` downloads (required, repeatable) |
| `--context`, `-c` | YAML file, markdown file or inline text (required). See [context.md](context.md) |
| `--preset` | Label preset. Required when the context is text or markdown |
| `--output`, `-o` | Output directory (default `./output`) |
| `--whisper-model` | Whisper model size (default `large-v3`) |
| `--skip-transcription` | Reuse existing transcripts |
| `--skip-labeling` | Reuse existing labels |
| `--skip-reels` | Don't render video |
| `--no-summaries` | Don't write summaries |
| `--labels` | Only these label IDs. Repeat the flag: `--labels highlight --labels qa` |
| `--dry-run` | Print the plan without running it |
| `--force` | Ignore cached results and rerun everything |
| `--export-clips` | Also save every segment as its own file in `reels/<label>/` |
| `--fast-cuts` | Stream-copy instead of re-encoding. Faster, but clip starts snap to the previous keyframe |
| `--captions` | Burn a headline and subtitles into every clip. Needs `pip install -e .[captions]` |

Folders and `.zip` files are read as meeting downloads: one video per meeting, paired
with its transcript. When a transcript is found, Whisper is skipped and the real speaker
names are kept. See [inputs.md](inputs.md).

---

## `ingest` — inspect inputs

Doesn't need an API key.

```bash
clipjuicer ingest ~/Downloads/zoom.zip ./teams-export/ notes.vtt --output ./output
```

It finds recordings, imports their transcripts and writes `output/inputs.json`. For each
recording, that file lists the chosen video, transcript, audio, chat, alternates,
speakers and duration, and whether it can be rendered. Run it first when you aren't sure
what a download contains.

## `transcribe`

Runs Whisper only. Needs no API key or context.

```bash
clipjuicer transcribe --videos ./recordings/ --output ./output
```

## `import-transcript`

Uses a `.vtt`/`.srt` file from a meeting tool instead of Whisper, and keeps the speaker
names.

```bash
clipjuicer import-transcript --video interview.mp4 --transcript interview.vtt --output ./output
clipjuicer run --videos interview.mp4 --context context.yaml --skip-transcription
```

You rarely need this command. `run` and `ingest` already pick up a transcript next to
the video, even when its name differs.

## `label`

Labels existing transcripts with Claude (needs `ANTHROPIC_API_KEY`).

```bash
clipjuicer label --output ./output --context context.yaml
```

## `render`

Cuts reels from existing labels.

```bash
clipjuicer render --output ./output --context context.yaml
clipjuicer render --output ./output --context context.yaml --labels highlight --labels demo

# Source videos stored elsewhere, plus one file per snippet
clipjuicer render --output ./output --context context.yaml \
  --videos ~/Downloads/interview.mp4 --export-clips
```

- **Exact cuts.** Every clip is re-encoded, so cuts land on the exact timestamp. Screen
  recordings (Zoom, Teams) often have a keyframe only every 30 seconds or more, so
  `--fast-cuts` can start far too early.
- **Captions.** `--captions` scales the video down and frames it between a header band
  (the segment `title`, or `reason` when there's no title) and a subtitle band, so the
  captions never cover the picture. Interviewers are shown in amber with their first
  name. The captions are drawn with Pillow, so they work even with ffmpeg builds that
  lack libass/drawtext. Set `CAPTION_FONT=/path/to/font.ttf` to change the font.

---

## Agent-mode commands

These commands let an AI assistant do the labeling and summaries itself, with no API
key. The [AI skill](skill.md) runs them for you.

```bash
clipjuicer prepare-labels    --output ./output --context ctx.yaml   # → <stem>/labeling_prompt.md
# the assistant writes <stem>/labels_draft.json
clipjuicer apply-labels      --output ./output --context ctx.yaml   # validate + repair → labels.json
clipjuicer prepare-summaries --output ./output --context ctx.yaml   # → summaries/<label>.prompt.md
# the assistant writes summaries/<label>.md
clipjuicer render --output ./output --context ctx.yaml --export-clips
```

`apply-labels` handles messy drafts:
- It accepts JSON wrapped in code fences.
- It maps unknown label IDs to the closest valid one.
- It assigns any stretch the draft skipped to the catch-all label, so highlight clips never grow to cover it.

## `init-context`

Writes a starter YAML context to edit. See [context.md](context.md).

```bash
clipjuicer init-context --preset interview -o context.yaml
```

---

## Resuming runs

Re-running with the same output directory skips finished work:

- `transcript.json` exists → transcription is skipped
- `labels.json` exists → labeling is skipped
- the reel `.mp4` exists → rendering is skipped

Use `--force` to redo everything, or `--skip-transcription` / `--skip-labeling` for
explicit control.

## Configuration

All settings come from environment variables. CLI flags override them where both exist.

| Variable | Default | Description |
|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | — | Needed for `run`, `label` and summaries. Not needed for skill/agent mode |
| `CLAUDE_MODEL` | `claude-sonnet-4-6` | Model for labeling and summaries |
| `WHISPER_MODEL` | `large-v3` | Whisper model size (`tiny`/`base` for quick tests) |
| `WHISPER_DEVICE` | `auto` | `auto`, `cpu`, `cuda`, `mps` |
| `WHISPER_COMPUTE_TYPE` | `auto` | `auto`, `float16`, `int8` |
| `MAX_PARALLEL_TRANSCRIPTIONS` | `2` | Concurrent transcription workers |
| `FFMPEG_PATH` | `ffmpeg` | Path to ffmpeg (ffprobe is expected next to it) |
| `CAPTION_FONT` | a system font | Font used for `--captions` |
| `KEEP_AUDIO_FILES` | `false` | Keep extracted `audio.wav` files |
| `LOG_LEVEL` | `INFO` | Logging level |
| `HF_TOKEN` | — | Hugging Face token for speaker diarization |

Speaker diarization is used only for recordings without a transcript, when the context
defines speakers:

```bash
pip install -e ".[diarization]"
export HF_TOKEN=hf_...
```
