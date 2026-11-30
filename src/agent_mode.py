"""Agent-driven mode: the host AI (Claude, ChatGPT, …) does the labeling itself.

When the tool runs as a skill inside an AI assistant, the assistant *is* the
language model, so calling the Anthropic API again would need a second key and
would not work in ChatGPT at all. Instead the pipeline is split:

    clipjuicer ingest            deterministic: find recordings, import transcripts
    clipjuicer prepare-labels    deterministic: write a labeling prompt per recording
    (assistant)           reads the prompt, writes labels_draft.json
    clipjuicer apply-labels      deterministic: validate + repair → labels.json
    clipjuicer prepare-summaries deterministic: write a summary prompt per label
    (assistant)           writes summaries/<label>.md
    clipjuicer render            deterministic: ffmpeg reels and clips

Prompts reuse the same rules as the API pipeline so both modes behave alike.
"""

from __future__ import annotations

import json
from pathlib import Path

from src.config import Settings
from src.context import Context, LabelDefinition
from src.models import LabeledSegment, TranscriptSegment
from src.pipeline.labeling import (
    _attach_transcript_text,
    _build_system_prompt,
    _build_user_prompt,
    _fill_coverage_gaps,
    _parse_response,
    _resolve_overlaps,
    _validate_label_ids,
)
from src.pipeline.summarizer import _build_summary_prompt
from src.utils.timestamps import format_duration, format_timestamp

LABELS_DRAFT = "labels_draft.json"
LABELING_PROMPT = "labeling_prompt.md"

OUTPUT_FORMAT = """\
## Output format

Write a JSON array (and nothing else) to `{draft_path}`. One object per segment,
in chronological order, covering the whole recording from 0 to {duration:.1f} seconds:

```json
[
  {{
    "label": "<one of the label IDs above>",
    "start": 0.0,
    "end": 41.5,
    "title": "Headline, max 6 words",
    "reason": "One sentence explaining the label.",
    "confidence": 0.8,
    "speaker": "Name exactly as in the transcript"
  }}
]
```

- `start` / `end` are **seconds from the start of the recording** (floats). Take
  them from the `[start–end]` ranges in the transcript below.
- Small gaps and overlaps are repaired automatically; unknown label IDs are
  mapped to the closest valid one. Coverage still matters: label filler too.
- Clips for labels that go into the output should be tight (usually 10–30 s).
- When done, run `clipjuicer apply-labels --output <output dir> --context <context>`.
"""


def build_labeling_prompt(
    segments: list[TranscriptSegment],
    video_name: str,
    duration: float,
    context: Context,
    draft_path: Path,
) -> str:
    """Full labeling instructions + transcript for the host assistant."""
    system = _build_system_prompt(context).replace(
        "- Return a JSON array ONLY. No preamble, no markdown fences, no explanation "
        "outside the JSON.\n",
        "",
    )
    user = _build_user_prompt([], video_name, duration, context)
    user = user.split("## Transcript", 1)[0].rstrip()

    lines = [
        f"# Label: {video_name}",
        "",
        "## Role and rules",
        "",
        system,
        "",
        user,
        "",
        OUTPUT_FORMAT.format(draft_path=draft_path, duration=duration),
        "## Transcript",
        "",
        "Each line is `[start–end seconds] (HH:MM:SS) Speaker: text`.",
        "",
    ]
    for seg in segments:
        who = f"{seg.speaker}: " if seg.speaker else ""
        lines.append(f"[{seg.start:.1f}–{seg.end:.1f}] ({format_timestamp(seg.start)}) {who}{seg.text}")
    return "\n".join(lines) + "\n"


def apply_agent_labels(
    raw: str,
    segments: list[TranscriptSegment],
    video_name: str,
    duration: float,
    context: Context,
) -> list[LabeledSegment]:
    """Parse the assistant's JSON and run the same repair steps as the API path."""
    labeled = _parse_response(raw, video_name, Settings())
    if not labeled:
        raise ValueError(
            f"{video_name}: labels draft is not a JSON array of segments "
            '(expected [{"label": ..., "start": ..., "end": ...}, ...])'
        )
    labeled = _validate_label_ids(labeled, context, video_name)
    labeled = _resolve_overlaps(labeled, video_name)
    labeled = _fill_gaps_with_filler(labeled, duration, context)
    labeled = _fill_coverage_gaps(labeled, duration, video_name)
    labeled.sort(key=lambda s: s.start)
    for seg in labeled:
        seg.duration = round(seg.end - seg.start, 3)
        seg.transcript_text = ""  # always rebuilt from the transcript, never trusted
    labeled = _attach_transcript_text(labeled, segments)
    return labeled


GAP_FILL_MIN_S = 1.0


def _fill_gaps_with_filler(
    labeled: list[LabeledSegment],
    duration: float,
    context: Context,
) -> list[LabeledSegment]:
    """Assign uncovered stretches to the catch-all label.

    The API path extends neighbouring segments over gaps, which is fine for
    sub-second slack but would turn a sparse draft (an assistant that only
    listed the highlights) into minute-long clips. Real gaps go to the first
    label that is excluded from output instead.
    """
    filler = next((l.id for l in context.labels if not l.include_in_output), None)
    if filler is None:
        return labeled

    labeled = sorted(labeled, key=lambda s: s.start)
    out: list[LabeledSegment] = []
    cursor = 0.0
    for seg in labeled + [None]:
        gap_end = seg.start if seg else duration
        if gap_end - cursor >= GAP_FILL_MIN_S:
            out.append(LabeledSegment(
                label_id=filler, start=cursor, end=gap_end, duration=gap_end - cursor,
                reason="Not labeled in the draft.", confidence=0.0, transcript_text="",
            ))
        if seg:
            out.append(seg)
            cursor = max(cursor, seg.end)
    return out


def build_summary_prompt(
    label: LabelDefinition,
    segments_by_video: dict[str, list[LabeledSegment]],
    context: Context,
    summary_path: Path,
) -> str:
    total = sum(len(v) for v in segments_by_video.values())
    total_duration = sum(s.duration for v in segments_by_video.values() for s in v)
    header = (
        f"# {label.name} — Summary\n\n"
        f"*Across {len(segments_by_video)} video{'s' if len(segments_by_video) != 1 else ''} · "
        f"{total} segment{'s' if total != 1 else ''} · {format_duration(total_duration)} total*\n"
    )
    body = _build_summary_prompt(label, segments_by_video, context, len(segments_by_video))
    return (
        f"{body}\n\n"
        f"Save the summary as markdown to `{summary_path}`, starting with this header:\n\n"
        f"```markdown\n{header}```\n"
    )


def read_inputs_manifest(out: Path) -> dict[str, dict]:
    """stem → recording entry from `clipjuicer ingest`, if it ran."""
    path = out / "inputs.json"
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    return {r["stem"]: r for r in data.get("recordings", [])}
