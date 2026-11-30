# Input layouts

`clipjuicer ingest` accepts any mix of files, folders (searched 3 levels deep) and
`.zip` archives (extracted to `<output>/inputs/`). It groups the files into
recordings as follows.

## Zoom cloud recording (web portal download)

All files share a `GMT<date>-<time>_` prefix:

| File | Meaning | Used as |
|------|---------|---------|
| `…_Recording_1920x1080.mp4` | Shared screen with active speaker | **video** (preferred) |
| `…_Recording_as_1920x1080.mp4` | Shared screen only | alternate video |
| `…_Recording_avo_1280x720.mp4` | Active speaker | alternate video |
| `…_Recording_gvo_…mp4` / `_gallery_…mp4` | Gallery view | alternate video |
| `…_Recording.m4a` | Audio only | audio |
| `…_Recording.transcript.vtt` | Audio transcript with speaker names | **transcript** (preferred) |
| `…_Recording.cc.vtt` | Closed captions | alternate transcript |
| `…_RecordingnewChat.txt` / `…chat…txt` | In-meeting chat | chat (context only) |

All views share one timeline, so labels made from the transcript apply to any of
them. To cut from another view, pass it to render:
`clipjuicer render … --videos <that view>.mp4` (its stem must match the output folder,
or copy `labels.json` into a folder named after it).

The transcript lines look like `Jane Doe: text`. The speaker names are kept and
show up in labels, summaries and captions.

## Zoom local recording

A folder per meeting, e.g. `2024-11-12 15.00.00 Weekly sync/`, containing
`video1234567890.mp4` (or `zoom_0.mp4`), `audio1234567890.m4a`, `chat.txt` and
`playback.m3u`. There is **no transcript**: transcribe with Whisper, or ask the
user for a cloud transcript. The folder name is used as the recording name.

## Microsoft Teams / Google Meet / others

A video plus a transcript whose name differs (`Meeting Recording.mp4` +
`Meeting transcript.vtt`). If the folder has exactly one video, the leftover
transcript is paired with it. Teams can export a `.docx` transcript. That format
is not supported, so ask for the `.vtt` download (Teams: *Transcript → Download → .vtt*).
Google Meet transcripts are Google Docs without per-line timestamps and cannot be
used for clips. Use Meet's captions `.vtt`/`.sbv`, or transcribe the video.

## Plain pairs

`talk.mp4` + `talk.vtt` / `talk.srt` / `talk.transcript.vtt` / `talk.en.vtt` are
paired by name. Several videos in one folder each get their own matching
transcript.

## Transcript only / audio only

A transcript without a video still gets labels and summaries. `can_render` is
`false` in `inputs.json`, so deliver a clip table with timestamps. An audio file
(`.m4a`, `.mp3`, `.wav`) with a transcript works the same way.

## inputs.json

```json
{"recordings": [{
  "stem": "GMT20241112-150000_Recording_1920x1080",
  "source": "zoom-cloud",
  "video": "/abs/…_Recording_1920x1080.mp4",
  "transcript": "/abs/…_Recording.transcript.vtt",
  "audio": "/abs/…_Recording.m4a",
  "chat": "/abs/…_RecordingnewChat.txt",
  "alternate_videos": ["…_gallery_1280x720.mp4"],
  "alternate_transcripts": ["…_Recording.cc.vtt"],
  "status": "ready",              // ready | needs_transcription | error
  "duration_s": 3412.0,
  "segments": 412,
  "speakers": ["Jane Doe", "Sam Lee"],
  "can_render": true,
  "notes": ["Picked … out of 3 camera views; …"]
}]}
```

The chat file is not parsed. Read it yourself if it adds context, such as links or questions asked in chat.
