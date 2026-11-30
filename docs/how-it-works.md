# How it works

Pipeline internals, error handling and code layout. Back to the [README](../README.md).

## Pipeline stages

### 1. Transcription

Each video is processed in parallel (up to `MAX_PARALLEL_TRANSCRIPTIONS` workers):

1. **Audio extraction** — FFmpeg converts the video to 16kHz mono WAV
2. **Whisper transcription** — `faster-whisper` produces word-level timestamps with VAD filtering
3. **Speaker diarization** (optional) — When the context defines speakers, `pyannote.audio` identifies who is speaking at each moment and labels each transcript segment with a speaker ID
4. **Post-processing** — Segments shorter than 3 seconds are merged into neighbors (only if same speaker); filler tokens (`[BLANK_AUDIO]`, `[MUSIC]`, `(applause)`) are removed; whitespace is normalized

The Whisper model is loaded once and reused across videos.

To enable speaker diarization, install the optional dependency and set a HuggingFace token:

```bash
pip install "clipjuicer[diarization]"
export HF_TOKEN=hf_...
```

Diarization activates automatically when `speakers` are defined in the context. Without `pyannote.audio` installed, Claude will still attempt to infer speakers from conversational patterns.

### 2. Labeling

Each video is labeled sequentially (to manage API rate limits):

1. A **multi-part prompt** is assembled: system instructions, project context, speaker definitions (if any), label taxonomy, and the full transcript with timestamps and speaker labels
2. Claude returns a **JSON array** of labeled time segments, each with a label ID, start/end times, speaker, confidence score, and one-sentence reasoning. When speakers are defined, Claude is instructed to prioritize interviewee content for insight and highlight labels.
3. The response is **validated and repaired**:
   - Unknown label IDs are fuzzy-matched to the closest valid ID
   - Overlapping segments are resolved by keeping the higher-confidence assignment
   - Coverage gaps are filled by extending the nearest segment
4. For videos longer than ~90 minutes (>100k transcript characters), the transcript is split into **45-minute chunks with 5-minute overlap**. Each chunk is labeled independently, then merged with overlap resolution

### 3. Summaries

For each label with `include_in_output: true`, Claude receives all matching segments across all videos and generates a structured markdown summary. Summaries reference specific timestamps and video filenames.

### 4. Rendering

For each output label, FFmpeg creates a merged reel:

1. Each matching segment is **trimmed** from its source video and re-encoded (H.264), so cuts are frame-exact. `--fast-cuts` uses stream copy instead
2. Clips with the same codec and resolution are **concatenated** with the FFmpeg concat demuxer
3. Clips that differ in format are **normalized** first
4. A **manifest JSON** is written alongside each reel documenting the source clips

Adjacent segments with the same label are merged before rendering (if `merge_adjacent: true`).

## Error handling

- **Startup errors** (missing context, missing videos, no ffmpeg, no API key) are fatal — the tool exits immediately
- **Per-video errors** (transcription or labeling failure) are non-fatal — the video is skipped and processing continues
- **Render errors** (FFmpeg failure) are non-fatal — an error log is written and the reel is skipped
- A **run summary** is printed at the end showing success/failure counts and warnings
- The tool exits with code 1 if any errors occurred, 0 otherwise

## Code layout

```
main.py                       # Fallback entry point (python main.py ...)
pyproject.toml                # Dependencies and metadata
src/
  main.py                     # CLI commands and pipeline orchestration
  agent_mode.py               # Prompts and label validation for skill (agent) mode
  config.py                   # Settings from environment variables
  context.py                  # YAML loading, validation, preset templates
  models.py                   # Pydantic data models
  workers.py                  # Parallel transcription orchestration
  pipeline/
    audio.py                  # FFmpeg audio extraction
    transcription.py          # Whisper wrapper and post-processing
    labeling.py               # Claude prompt builder and response validator
    summarizer.py             # Per-label summary generation
    renderer.py               # FFmpeg trim and concat for reels
    bundles.py                # Recording discovery: Zoom/Teams downloads, zips, pairing
    subtitles.py              # .vtt/.srt transcript import
    captions.py               # Burned-in headlines and subtitles
  utils/
    timestamps.py             # Timestamp formatting helpers
    ffmpeg.py                 # FFmpeg/ffprobe subprocess wrapper
    files.py                  # Path helpers and output directory management
```

Also: `skill/clipjuicer/` (the Agent Skill: SKILL.md, references, scripts),
`tools/build_skill.py` (packages the skill into `dist/`), `tests/` (pytest), `docs/` (these pages).
