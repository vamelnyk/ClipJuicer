# Inputs

What you can feed ClipJuicer, and how it matches up the files in a meeting download.
Pass any mix of files, folders and `.zip` archives to `clipjuicer run --videos …` or
`clipjuicer ingest …`.

| You have | What happens |
|----------|--------------|
| A video | It's transcribed with Whisper, then labeled, summarized and rendered |
| A video plus a `.vtt`/`.srt` transcript | The transcript is used instead of Whisper (faster, with real speaker names) |
| A Zoom/Teams/Meet download (folder or `.zip`) | Each meeting becomes one recording: the best video plus its transcript |
| Only a transcript | You get labels and summaries, plus a clip table instead of video |
| An audio file (`.m4a`, `.mp3`, `.wav`) plus a transcript | Same as transcript only |

Videos: `.mp4 .mov .mkv .avi .webm .m4v`. Transcripts: `.vtt .srt`.

## Meeting downloads

- **Zoom cloud** (`GMT…_Recording_1920x1080.mp4`, `…_gallery_….mp4`, `….transcript.vtt`,
  `….cc.vtt`, `….m4a`, chat).
  - It uses the shared-screen view and the `.transcript.vtt`, which has speaker names.
  - The other camera views and the closed captions are kept as alternates.
  - All views share one timeline.
- **Zoom local** (a dated folder with `video123.mp4`, `audio123.m4a` and `chat.txt`).
  - There is no transcript, so Whisper runs.
  - The folder name becomes the recording name.
- **Teams / Meet / others.** A video and a transcript with a different name are paired
  when the video is the only one in its folder.
  - Teams `.docx` transcripts aren't supported. Download the `.vtt` instead.
  - Google Meet transcripts (Google Docs) lack per-line timestamps. Use the captions
    file or let Whisper transcribe.
- **Plain pairs.** `talk.mp4` matches `talk.vtt`, `talk.srt`, `talk.en.vtt` or
  `talk.transcript.vtt`.

## Check what was found

```bash
clipjuicer ingest ~/Downloads/zoom.zip --output ./output
```

This prints every recording with the video and transcript it picked, the speakers it
found and any notes. It also writes `output/inputs.json`. That file's full format and
every layout rule are in the skill reference
[`skill/clipjuicer/references/inputs.md`](../skill/clipjuicer/references/inputs.md),
the single source for these details.
