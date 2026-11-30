---
name: clipjuicer
description: ClipJuicer squeezes meeting, interview, talk or podcast recordings into labeled insights, per-label summaries and short highlight clips or reels. Use when the user shares a video or audio recording and/or its transcript (a Zoom download with .mp4 + .transcript.vtt, a Teams/Meet export, a .vtt/.srt file, or a .zip of these) and asks for highlights, key quotes, themes, research insights, clips, a reel or a summary by topic.
compatibility: Needs Python 3.10+ and a shell. Rendering clips also needs ffmpeg/ffprobe. Transcripts can be analysed without either video or ffmpeg.
metadata:
  version: "0.2.0"
---

# ClipJuicer

You label every part of one or more recordings with a label taxonomy, write a
summary per label, and cut the labeled moments into clips and one reel per
label. The bundled `clipjuicer` CLI handles the deterministic steps: discovering files,
parsing transcripts, validating labels and running ffmpeg. **You** label and
summarize. Never ask for an Anthropic/OpenAI API key; you are the model.

All commands below use `scripts/clipjuicer` relative to this skill's folder. Run it with
the skill folder's absolute path, e.g. `bash /path/to/clipjuicer/scripts/clipjuicer ingest …`.

## 0. Setup (once per environment)

```bash
bash scripts/setup.sh        # installs click, pydantic, pyyaml, rich (+ pillow); checks ffmpeg
```

If setup reports ffmpeg is missing, analysis still works but rendering is not
possible. Tell the user, and offer the clip list (step 6) instead.

## 1. Find the inputs

Users often hand over a whole meeting download rather than one file. Pass
everything they gave you (files, folders or `.zip`) to `ingest`:

```bash
bash scripts/clipjuicer ingest <file-or-folder-or-zip> [...] --output ./clipjuicer-output
```

It pairs each video with its transcript even when the names differ, picks the
best Zoom camera view, and imports the transcript with speaker names. It writes
`clipjuicer-output/inputs.json` and `clipjuicer-output/<stem>/transcript.txt`. Read its output
and tell the user what was found, especially the `notes`. See
[references/inputs.md](references/inputs.md) for the Zoom/Teams/Meet layouts.

- **Transcript present.** Use it; it has real speaker names.
- **Video only, no transcript.** Transcription needs Whisper (`pip install faster-whisper`,
  slow on CPU). On a local machine, offer to run
  `bash scripts/clipjuicer transcribe --videos <video> --output ./clipjuicer-output`. In a chat sandbox,
  ask the user for the meeting tool's transcript export instead.
- **Transcript only, no video.** Do the analysis and summaries, and list clip timestamps instead of rendering.
- **Video too big to upload.** Chat apps cap uploads (Claude.ai: 30 MB per file),
  and an hour of meeting video is usually larger. Ask for the transcript (`.vtt`)
  plus, if they want clips, a run on their own machine (see the end of this file).

## 2. Agree on the context

Ask briefly (one message) what the recordings are and what the user wants out of
them, unless they already said. Then pick one of:

- An inline description plus a preset: `--context "Customer interviews about onboarding" --preset interview`
- A YAML file with custom labels and speakers. Generate one with
  `bash scripts/clipjuicer init-context --preset interview -o ./clipjuicer-output/context.yaml`, then edit it.

Presets: `conference`, `tutorial`, `interview`, `podcast`, `sales-call`, `event`.
Use speaker names from `ingest` output in the YAML `speakers` list, and set
`role: interviewer` / `interviewee` when it is an interview. See
[references/context.md](references/context.md).

Use the same `--context` (and `--preset`) for every later step.

## 3. Label

```bash
bash scripts/clipjuicer prepare-labels --output ./clipjuicer-output --context <ctx> [--preset <p>]
```

For each recording, read `clipjuicer-output/<stem>/labeling_prompt.md`. It holds the
rules, the label taxonomy and the transcript with `[start–end]` seconds. Follow
it and write the JSON array to `clipjuicer-output/<stem>/labels_draft.json`. Long
transcripts: work through them in parts, but write a single array per recording.

```bash
bash scripts/clipjuicer apply-labels --output ./clipjuicer-output --context <ctx> [--preset <p>]
```

This validates, repairs gaps and overlaps, and writes `labels.json`, printing
every output clip. If it reports an error, fix the draft and run it again.

## 4. Summarize

```bash
bash scripts/clipjuicer prepare-summaries --output ./clipjuicer-output --context <ctx> [--preset <p>]
```

For each printed `summaries/<label>.prompt.md`, write the summary it asks for to
`summaries/<label>.md`.

## 5. Render clips and reels (needs the video + ffmpeg)

```bash
bash scripts/clipjuicer render --output ./clipjuicer-output --context <ctx> [--preset <p>] --export-clips [--captions]
```

- `--export-clips`: one file per moment in `reels/<label>/`, in addition to the reel `reels/<label>.mp4`.
- `--captions`: burns the clip title and speaker-colored subtitles into each clip (needs Pillow).
- `--labels insight --labels story`: render only some labels (repeat the flag).

Rendering re-encodes. Budget about real-time ÷ 5 on a laptop. In a sandbox with
time limits, render one label at a time.

## 6. Deliver

Report back in this order:
1. What was analysed (recordings, durations, speakers) and anything skipped.
2. The top moments per label: title, speaker, `HH:MM:SS–HH:MM:SS`, and one line on why.
3. Links or paths to `summaries/*.md`, `reels/*.mp4` and `reels/<label>/` clips.

Without rendering, give a clip table and this command for the user to run locally:
`clipjuicer render --output <dir> --context <ctx> --videos <their video> --export-clips`.

## Running on the user's machine instead

In a local agent (Claude Code, Codex CLI, Cursor, Gemini CLI, …) with the repo
installed (`pip install -e .`), `clipjuicer` is on PATH and `scripts/clipjuicer` uses it
automatically. With an `ANTHROPIC_API_KEY` set, `clipjuicer run --videos <folder> --context <ctx>`
does everything in one go. Prefer the step-by-step flow above when the user
wants to review the labels before rendering.
