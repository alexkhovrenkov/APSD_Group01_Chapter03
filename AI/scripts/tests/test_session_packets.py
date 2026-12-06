"""The copy-paste session packets must equal their sources and stay isolated."""
import filecmp
import json
import os
import re

import pytest

import build_session_packets as bsp
import project as pj
from test_pipeline_outputs import FORBIDDEN


@pytest.fixture(scope="module")
def fresh(tmp_path_factory):
    d = tmp_path_factory.mktemp("packets")
    return d, bsp.build(str(d))


def test_message_is_brief_plus_mode_prompt(fresh):
    d, _ = fresh
    brief = bsp.block(open(os.path.join(pj.PROMPTS_DIR, "common_task_brief.md")).read(), "COMMON TASK BRIEF")
    for mode in ("Mode_I", "Mode_II"):
        msg = open(d / mode / "message.txt").read()
        assert brief.strip() in msg
        assert bsp.BRIEF_PLACEHOLDER_START not in msg
        assert "BEGIN" not in msg and "END COMMON" not in msg and "<!--" not in msg


def test_each_packet_has_exactly_one_attachment(fresh):
    d, m = fresh
    allowed = {bsp.DRAFT_MARKER, bsp.FEEDBACK_MARKER, "message.txt", "feedback_message.txt"}
    for mode, spec in bsp.MODES.items():
        files = set(os.listdir(d / mode)) - allowed
        assert files == {os.path.basename(spec["attachment"])}, files
        assert filecmp.cmp(d / mode / os.path.basename(spec["attachment"]), spec["attachment"], shallow=False)


def test_packets_isolated(fresh):
    d, _ = fresh
    m1 = open(d / "Mode_I" / "message.txt").read()
    m2 = open(d / "Mode_II" / "message.txt").read()
    for pat in FORBIDDEN + [r"\bS\d{3}\b", r"mode_II_input", r"facets\.csv", r"validated\.stl"]:
        assert not re.search(pat, m1), pat
    for pat in FORBIDDEN + [r"STEPPE_isometric"]:
        assert not re.search(pat, m2), pat
    payload = open(d / "Mode_II" / "mode_II_input.json").read()
    for pat in FORBIDDEN:
        assert not re.search(pat, payload), pat


def test_draft_marker_follows_g1_status(fresh):
    d, m = fresh
    verified = bsp.g1_status().startswith("VERIFIED")
    for mode in bsp.MODES:
        assert os.path.exists(d / mode / bsp.DRAFT_MARKER) == (not verified)
    assert (m["packet_status"] == "READY") == verified


def test_committed_packets_match_sources(fresh):
    d, _ = fresh
    for mode, spec in bsp.MODES.items():
        live = os.path.join(bsp.PACKETS_DIR, mode)
        assert os.path.isdir(live), "run build_session_packets.py"
        for f in ["message.txt", "feedback_message.txt", os.path.basename(spec["attachment"])]:
            if not os.path.exists(d / mode / f):
                assert not os.path.exists(os.path.join(live, f)), f
                continue
            assert filecmp.cmp(d / mode / f, os.path.join(live, f), shallow=False), f"{mode}/{f} stale"
        assert os.path.exists(os.path.join(live, bsp.DRAFT_MARKER)) == os.path.exists(d / mode / bsp.DRAFT_MARKER)
    man = json.load(open(os.path.join(bsp.PACKETS_DIR, "manifest.json")))
    assert man["functional_labels_status"] == bsp.g1_status()


def test_feedback_replay_is_faithful_and_isolated(fresh):
    d, m = fresh
    for mode, spec in bsp.MODES.items():
        fp = d / mode / "feedback_message.txt"
        resp = bsp.verbatim_response(spec["response"])
        if resp is None:
            assert not fp.exists()
            continue
        txt = open(fp).read()
        msg = open(d / mode / "message.txt").read()
        assert txt.startswith(msg)                       # original message replayed unchanged
        assert resp in txt                               # archived response replayed verbatim
        assert bsp.feedback_block(spec["feedback"]).strip() in txt
        tail = txt.split(bsp.REPLAY_CLOSE, 1)[1]         # the feedback itself
        for pat in [r"\bH[012]\b", r"orientation_runs", r"predicted_rank", r"\.gcode", r"orientation_metrics",
                    r"\bAI-II?\b", r"Mode II?\b"]:
            assert not re.search(pat, tail), (mode, pat)
        assert os.path.exists(d / mode / bsp.FEEDBACK_MARKER) == ("PENDING" in tail)
