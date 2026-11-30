import zipfile
from pathlib import Path

from src.pipeline.bundles import discover_recordings


def touch(folder: Path, *names: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for n in names:
        (folder / n).write_bytes(b"")


ZOOM = [
    "GMT20241112-150000_Recording_gallery_1280x720.mp4",
    "GMT20241112-150000_Recording_avo_1280x720.mp4",
    "GMT20241112-150000_Recording_1920x1080.mp4",
    "GMT20241112-150000_Recording.m4a",
    "GMT20241112-150000_Recording.cc.vtt",
    "GMT20241112-150000_Recording.transcript.vtt",
    "GMT20241112-150000_RecordingnewChat.txt",
]


def test_zoom_cloud_folder_picks_best_view_and_transcript(tmp_path):
    touch(tmp_path / "dl", *ZOOM)
    [rec] = discover_recordings([str(tmp_path / "dl")], tmp_path / "x")
    assert rec.source == "zoom-cloud"
    assert rec.video.name == "GMT20241112-150000_Recording_1920x1080.mp4"
    assert rec.transcript.name.endswith(".transcript.vtt")
    assert [p.name for p in rec.alternate_transcripts] == ["GMT20241112-150000_Recording.cc.vtt"]
    assert len(rec.alternate_videos) == 2
    assert rec.audio.suffix == ".m4a"
    assert rec.chat.name.endswith("newChat.txt")
    assert rec.stem == "GMT20241112-150000_Recording_1920x1080"


def test_zoom_zip_and_two_meetings(tmp_path):
    touch(tmp_path / "a", *ZOOM)
    touch(tmp_path / "a", "GMT20241113-090000_Recording_1280x720.mp4", "GMT20241113-090000_Recording.transcript.vtt")
    archive = tmp_path / "zoom.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        for f in (tmp_path / "a").iterdir():
            zf.write(f, f"meetings/{f.name}")
    recs = discover_recordings([str(archive)], tmp_path / "extract")
    assert sorted(r.video.name for r in recs) == [
        "GMT20241112-150000_Recording_1920x1080.mp4",
        "GMT20241113-090000_Recording_1280x720.mp4",
    ]
    assert all(r.transcript is not None for r in recs)


def test_zip_slip_is_ignored(tmp_path):
    archive = tmp_path / "evil.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("../escape.vtt", "WEBVTT")
        zf.writestr("ok/talk.mp4", "")
    discover_recordings([str(archive)], tmp_path / "extract")
    assert not (tmp_path / "escape.vtt").exists()


def test_teams_style_mismatched_names_pair_when_one_video(tmp_path):
    touch(tmp_path, "Onboarding call-20241112.mp4", "Onboarding call transcript.vtt")
    [rec] = discover_recordings([str(tmp_path)], tmp_path / "x")
    assert rec.transcript.name == "Onboarding call transcript.vtt"
    assert rec.notes and "Paired" in rec.notes[0]


def test_plain_pairs_match_by_stem(tmp_path):
    touch(tmp_path, "talk1.mp4", "talk1.srt", "talk2.mp4", "talk2.en.vtt", "talk3.mov")
    recs = {r.stem: r for r in discover_recordings([str(tmp_path)], tmp_path / "x")}
    assert recs["talk1"].transcript.name == "talk1.srt"
    assert recs["talk2"].transcript.name == "talk2.en.vtt"
    assert recs["talk3"].transcript is None
    assert any("Whisper" in n for n in recs["talk3"].notes)


def test_zoom_local_recording_uses_folder_name(tmp_path):
    meeting = tmp_path / "2024-11-12 15.00.00 Weekly sync"
    touch(meeting, "video1234567890.mp4", "audio1234567890.m4a", "chat.txt", "playback.m3u")
    [rec] = discover_recordings([str(tmp_path)], tmp_path / "x")
    assert rec.source == "zoom-local"
    assert rec.stem == "2024-11-12 15.00.00 Weekly sync"
    assert rec.audio.name == "audio1234567890.m4a"
    assert rec.chat.name == "chat.txt"


def test_transcript_only_and_audio_only(tmp_path):
    touch(tmp_path / "t", "interview.vtt")
    touch(tmp_path / "a", "podcast.m4a", "podcast.transcript.vtt")
    recs = {r.stem: r for r in discover_recordings([str(tmp_path)], tmp_path / "x")}
    assert recs["interview"].video is None and recs["interview"].transcript is not None
    assert recs["podcast"].audio.name == "podcast.m4a"
    assert recs["podcast"].transcript.name == "podcast.transcript.vtt"
    assert recs["podcast"].video is None


def test_docx_transcript_gets_a_note(tmp_path):
    touch(tmp_path, "Meeting Recording.mp4", "Meeting transcript.docx")
    [rec] = discover_recordings([str(tmp_path)], tmp_path / "x")
    assert rec.transcript is None
    assert any(".docx" in n for n in rec.notes)


def test_duplicate_stems_in_different_folders_are_made_unique(tmp_path):
    touch(tmp_path / "day1", "talk.mp4")
    touch(tmp_path / "day2", "talk.mp4")
    stems = sorted(r.stem for r in discover_recordings([str(tmp_path)], tmp_path / "x"))
    assert stems == ["day2_talk", "talk"]
