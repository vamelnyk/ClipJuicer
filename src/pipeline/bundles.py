"""Discover recordings and their transcripts in meeting-tool downloads.

Users rarely hand over a neat "video + transcript with the same name" pair.
A Zoom cloud download, for example, is a folder (or zip) like:

    GMT20241112-150000_Recording_1920x1080.mp4          shared screen + speaker
    GMT20241112-150000_Recording_gallery_1280x720.mp4   gallery view
    GMT20241112-150000_Recording_avo_1280x720.mp4       active speaker
    GMT20241112-150000_Recording.m4a                    audio only
    GMT20241112-150000_Recording.transcript.vtt         audio transcript
    GMT20241112-150000_Recording.cc.vtt                 closed captions
    GMT20241112-150000_RecordingnewChat.txt             chat

A local Zoom recording is a folder per meeting with `video1234567890.mp4`,
`audio1234567890.m4a` and `chat.txt` (no transcript). Teams and Google Meet
exports put a video next to a `.vtt` whose name does not match the video.

`discover_recordings` turns any mix of files, folders and zips into one
`Recording` per meeting: the best video, the best transcript, plus the audio,
chat and alternate camera views for reference.
"""

from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from src.pipeline.subtitles import SUBTITLE_EXTENSIONS
from src.utils.files import SUPPORTED_EXTENSIONS

AUDIO_EXTENSIONS = {".m4a", ".mp3", ".wav", ".aac", ".ogg", ".flac"}
# Transcripts we recognise but cannot import yet
UNSUPPORTED_TRANSCRIPT_EXTENSIONS = {".docx", ".doc", ".pdf"}

_ZOOM_CLOUD = re.compile(r"^(GMT\d{8}-\d{6})_", re.IGNORECASE)
_RESOLUTION = re.compile(r"_(\d{3,4})x(\d{3,4})$")
# Zoom view tokens, best first. No token = shared screen with active speaker.
_ZOOM_VIEWS = ["", "as", "avo", "gvo", "gallery"]
# Suffixes stripped from transcript stems before matching a video stem
_TRANSCRIPT_SUFFIX = re.compile(r"(\.(transcript|cc|captions|subtitles|[a-z]{2}(-[A-Za-z]{2})?))+$", re.IGNORECASE)
_SKIP_DIRS = {"__MACOSX", ".git", "output", "reels", "summaries", "tmp"}


@dataclass
class Recording:
    """One meeting/recording and the files that belong to it."""

    stem: str
    video: Path | None = None
    transcript: Path | None = None
    audio: Path | None = None
    chat: Path | None = None
    alternate_videos: list[Path] = field(default_factory=list)
    alternate_transcripts: list[Path] = field(default_factory=list)
    source: str = "generic"  # zoom-cloud | zoom-local | generic
    notes: list[str] = field(default_factory=list)

    @property
    def media(self) -> Path | None:
        """File to transcribe or cut from: the video, else the audio."""
        return self.video or self.audio

    def to_dict(self) -> dict:
        def s(p: Path | None) -> str | None:
            return str(p.resolve()) if p else None

        return {
            "stem": self.stem,
            "source": self.source,
            "video": s(self.video),
            "transcript": s(self.transcript),
            "audio": s(self.audio),
            "chat": s(self.chat),
            "alternate_videos": [s(p) for p in self.alternate_videos],
            "alternate_transcripts": [s(p) for p in self.alternate_transcripts],
            "notes": self.notes,
        }


def discover_recordings(inputs: list[str] | tuple[str, ...], extract_dir: Path) -> list[Recording]:
    """Group files, folders and zip archives into recordings."""
    files: list[Path] = []
    for raw in inputs:
        p = Path(raw).expanduser()
        if p.is_file() and p.suffix.lower() == ".zip":
            files.extend(_walk(_extract_zip(p, extract_dir)))
        elif p.is_dir():
            files.extend(_walk(p))
        elif p.is_file():
            files.append(p)

    by_dir: dict[Path, list[Path]] = {}
    seen: set[Path] = set()
    for f in files:
        r = f.resolve()
        if r in seen:
            continue
        seen.add(r)
        by_dir.setdefault(f.parent, []).append(f)

    recordings: list[Recording] = []
    for _, dir_files in sorted(by_dir.items(), key=lambda kv: str(kv[0])):
        recordings.extend(_group_directory(sorted(dir_files)))

    _dedupe_stems(recordings)
    return recordings


# ── File collection ───────────────────────────────────────────────────────────


def _extract_zip(path: Path, extract_dir: Path) -> Path:
    target = extract_dir / path.stem
    marker = target / ".extracted"
    if not marker.exists():
        target.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path) as zf:
            for member in zf.infolist():
                # Refuse absolute paths and ".." entries (zip slip)
                dest = (target / member.filename).resolve()
                if not str(dest).startswith(str(target.resolve())):
                    continue
                zf.extract(member, target)
        marker.touch()
    return target


def _walk(root: Path, depth: int = 3) -> list[Path]:
    out: list[Path] = []
    for child in sorted(root.iterdir()):
        if child.name.startswith(".") or child.name in _SKIP_DIRS:
            continue
        if child.is_dir() and depth > 0:
            out.extend(_walk(child, depth - 1))
        elif child.is_file() and _kind(child):
            out.append(child)
    return out


def _kind(p: Path) -> str | None:
    ext = p.suffix.lower()
    if ext in SUPPORTED_EXTENSIONS:
        return "video"
    if ext in SUBTITLE_EXTENSIONS:
        return "transcript"
    if ext in AUDIO_EXTENSIONS:
        return "audio"
    if ext == ".txt" and "chat" in p.name.lower():
        return "chat"
    if ext in UNSUPPORTED_TRANSCRIPT_EXTENSIONS and "transcript" in p.name.lower():
        return "unsupported_transcript"
    return None


# ── Grouping ──────────────────────────────────────────────────────────────────


def _group_directory(files: list[Path]) -> list[Recording]:
    recordings: list[Recording] = []

    zoom: dict[str, list[Path]] = {}
    rest: list[Path] = []
    for f in files:
        m = _ZOOM_CLOUD.match(f.name)
        if m:
            zoom.setdefault(m.group(1), []).append(f)
        else:
            rest.append(f)

    for key, group in zoom.items():
        recordings.append(_build_zoom_cloud(key, group))

    if rest:
        recordings.extend(_build_generic(rest))
    return recordings


def _build_zoom_cloud(key: str, files: list[Path]) -> Recording:
    rec = Recording(stem=f"{key}_Recording", source="zoom-cloud")
    videos = [f for f in files if _kind(f) == "video"]
    transcripts = [f for f in files if _kind(f) == "transcript"]

    if videos:
        videos.sort(key=_zoom_video_rank)
        rec.video, rec.alternate_videos = videos[0], videos[1:]
        rec.stem = rec.video.stem
        if rec.alternate_videos:
            rec.notes.append(
                f"Picked {rec.video.name} out of {len(videos)} camera views; "
                f"pass another view explicitly to use it instead."
            )
    if transcripts:
        transcripts.sort(key=_transcript_rank)
        rec.transcript, rec.alternate_transcripts = transcripts[0], transcripts[1:]

    _attach_extras(rec, files)
    return rec


def _zoom_video_rank(p: Path) -> tuple[int, int]:
    stem = p.stem
    res = _RESOLUTION.search(stem)
    pixels = int(res.group(1)) * int(res.group(2)) if res else 0
    base = _RESOLUTION.sub("", stem)
    token = base.rsplit("_Recording", 1)[-1].strip("_").lower()
    view = _ZOOM_VIEWS.index(token) if token in _ZOOM_VIEWS else len(_ZOOM_VIEWS)
    return (view, -pixels)


def _transcript_rank(p: Path) -> tuple[int, str]:
    name = p.name.lower()
    if ".transcript." in name or "transcript" in name:
        rank = 0  # speaker-attributed meeting transcript
    elif p.suffix.lower() == ".vtt" and ".cc." not in name:
        rank = 1
    elif ".cc." in name:
        rank = 2  # closed captions: usually no speaker names
    else:
        rank = 3
    return (rank, name)


def _build_generic(files: list[Path]) -> list[Recording]:
    videos = [f for f in files if _kind(f) == "video"]
    transcripts = [f for f in files if _kind(f) == "transcript"]
    audios = [f for f in files if _kind(f) == "audio"]

    recordings: list[Recording] = []
    for v in videos:
        rec = Recording(stem=v.stem, video=v)
        if re.match(r"^(video\d+|zoom_\d+)$", v.stem, re.IGNORECASE):
            # Local Zoom recordings: the folder carries the date and topic
            rec.source = "zoom-local"
            rec.stem = v.parent.name or v.stem
        recordings.append(rec)

    # 1) transcript whose stem matches a video (talk.mp4 + talk.vtt / talk.transcript.vtt)
    unmatched: list[Path] = []
    for t in sorted(transcripts, key=_transcript_rank):
        base = _transcript_base(t)
        match = next((r for r in recordings if r.video and r.video.stem.lower() == base.lower()), None)
        if match is None:
            unmatched.append(t)
        elif match.transcript is None:
            match.transcript = t
        else:
            match.alternate_transcripts.append(t)

    # 2) one video and leftover transcripts in the same folder (Teams, Meet)
    lonely = [r for r in recordings if r.transcript is None]
    if len(lonely) == 1 and unmatched and lonely[0].video is not None:
        rec = lonely[0]
        rec.transcript, rec.alternate_transcripts = unmatched[0], unmatched[1:]
        rec.notes.append(f"Paired {rec.transcript.name} with {rec.video.name} (only video in the folder).")
        unmatched = []

    # 3) audio: same stem, or the only audio next to the only video (Zoom local)
    for a in audios:
        match = next((r for r in recordings if r.video and r.video.stem.lower() == a.stem.lower()), None)
        if match is None and len(recordings) == 1 and len(audios) == 1:
            match = recordings[0]
        if match is None:
            recordings.append(Recording(stem=a.stem, audio=a))  # audio-only recording
        elif match.audio is None:
            match.audio = a

    # 4) transcripts nobody claimed become transcript-only recordings
    for t in unmatched:
        audio_match = next(
            (r for r in recordings if r.video is None and r.audio and r.audio.stem.lower() == _transcript_base(t).lower()),
            None,
        )
        if audio_match and audio_match.transcript is None:
            audio_match.transcript = t
            continue
        rec = Recording(stem=_transcript_base(t), transcript=t)
        rec.notes.append("No matching video found: labels and summaries only, no reels.")
        recordings.append(rec)

    for rec in recordings:
        _attach_extras(rec, files)
    if len(recordings) > 1:
        # A shared chat.txt can't be attributed to one recording
        for rec in recordings:
            if rec.chat and rec.chat.stem.lower() == "chat":
                rec.chat = None
    return recordings


def _transcript_base(p: Path) -> str:
    return _TRANSCRIPT_SUFFIX.sub("", p.stem) or p.stem


def _attach_extras(rec: Recording, files: list[Path]) -> None:
    if rec.audio is None and rec.source == "zoom-cloud":
        rec.audio = next((f for f in files if _kind(f) == "audio"), None)
    if rec.chat is None:
        rec.chat = next((f for f in files if _kind(f) == "chat"), None)
    for f in files:
        if _kind(f) == "unsupported_transcript" and rec.transcript is None:
            rec.notes.append(
                f"{f.name} looks like a transcript but {f.suffix} is not supported — "
                f"download the .vtt version instead (Teams/Zoom offer one)."
            )
    if rec.transcript is None and rec.media is not None:
        rec.notes.append("No transcript found: it will be transcribed with Whisper (slow, needs faster-whisper).")
    if rec.audio and rec.video is None and rec.transcript is not None:
        rec.notes.append("Audio only: labels and summaries, no video reels.")


def _dedupe_stems(recordings: list[Recording]) -> None:
    """Output folders are keyed by stem — make them unique (video1.mp4 in two folders)."""
    counts: dict[str, int] = {}
    for rec in recordings:
        key = rec.stem.lower()
        if key in counts:
            counts[key] += 1
            anchor = rec.video or rec.transcript or rec.audio
            parent = anchor.parent.name if anchor else ""
            rec.stem = f"{parent}_{rec.stem}" if parent else f"{rec.stem}_{counts[key]}"
        else:
            counts[key] = 1
