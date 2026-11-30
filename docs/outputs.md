# Outputs

Everything ClipJuicer writes to the output directory. Back to the [README](../README.md).

## Folder layout

```
output/
  run.log                        # Full timestamped log

  talk1/
    transcript.json              # Structured transcript (machine-readable)
    transcript.txt               # Human-readable transcript with timestamps
    labels.json                  # Labeled segments with confidence and reasoning
    whisper_raw.json             # Raw Whisper output (for debugging)

  talk2/
    ...

  summaries/
    highlight.md                 # Markdown summary of all "highlight" segments
    demo.md
    qa.md

  reels/
    highlight.mp4                # Merged video of all "highlight" segments
    highlight_manifest.json      # Clip list with sources, timestamps and reasons
    highlight/                   # Standalone snippets (with --export-clips)
      01_talk1_000312-000358.mp4
    demo.mp4
    demo_manifest.json
    qa.mp4
    qa_manifest.json
```

Labels marked `include_in_output: false` (e.g. `off_topic`) produce no reel or summary.

## labels.json

```json
{
  "video": "talk1.mp4",
  "duration_s": 2712.4,
  "labeled_at": "2025-04-16T14:32:11+00:00",
  "label_summary": {
    "intro": { "count": 1, "total_duration_s": 312.1 },
    "demo":  { "count": 3, "total_duration_s": 847.6 }
  },
  "segments": [
    {
      "label_id": "intro",
      "start": 0.0,
      "end": 312.1,
      "duration": 312.1,
      "reason": "Speaker introduces herself and outlines three topics.",
      "title": "Speaker intro and agenda",
      "confidence": 0.97,
      "transcript_text": "Welcome everyone..."
    }
  ]
}
```
