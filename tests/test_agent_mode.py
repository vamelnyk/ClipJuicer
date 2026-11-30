import json

import pytest

from src.agent_mode import apply_agent_labels, build_labeling_prompt
from src.context import resolve_context
from src.models import TranscriptSegment

CTX = resolve_context("Customer interviews about onboarding", preset="interview")
SEGS = [
    TranscriptSegment(index=0, start=0.5, end=6.0, text="How was week one?", speaker="Jane Doe"),
    TranscriptSegment(index=1, start=6.5, end=16.0, text="Permissions were confusing.", speaker="Sam Lee"),
    TranscriptSegment(index=2, start=16.5, end=26.0, text="I used a spreadsheet.", speaker="Sam Lee"),
]


def test_prompt_has_schema_seconds_and_no_json_only_rule(tmp_path):
    prompt = build_labeling_prompt(SEGS, "call.mp4", 30.0, CTX, tmp_path / "labels_draft.json")
    assert "[6.5–16.0] (00:00:06) Sam Lee: Permissions were confusing." in prompt
    assert str(tmp_path / "labels_draft.json") in prompt
    assert "**insight**" in prompt
    assert "Return a JSON array ONLY" not in prompt


def test_sparse_draft_fills_gaps_with_catch_all_not_longer_clips():
    draft = json.dumps([{"label": "insight", "start": 6.5, "end": 16.0, "title": "Permissions confusing", "speaker": "Sam Lee"}])
    labeled = apply_agent_labels(draft, SEGS, "call.mp4", 30.0, CTX)
    insight = [s for s in labeled if s.label_id == "insight"]
    assert len(insight) == 1 and insight[0].start == 6.5 and insight[0].end == 16.0
    assert labeled[0].start == 0 and labeled[-1].end == 30.0
    assert {s.label_id for s in labeled} == {"insight", "off_topic"}
    assert insight[0].transcript_text == "Sam Lee: Permissions were confusing."


def test_fenced_json_and_unknown_label_are_repaired():
    draft = '```json\n[{"label": "insights", "start": 0, "end": 30, "title": "t"}]\n```'
    [seg] = apply_agent_labels(draft, SEGS, "call.mp4", 30.0, CTX)
    assert seg.label_id == "insight"


def test_garbage_draft_raises():
    with pytest.raises(ValueError):
        apply_agent_labels("I could not label this.", SEGS, "call.mp4", 30.0, CTX)
