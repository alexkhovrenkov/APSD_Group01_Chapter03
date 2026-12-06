#!/usr/bin/env python3
"""Build copy-paste packets for the Mode I and Mode II AI sessions.

For each mode, writes AI/prompts_and_outputs/session_packets/<Mode>/ containing
  message.txt   the exact text to paste: the mode prompt with the common brief inserted
  <attachment>  a byte-identical copy of the only file the session may receive
  (00_DO_NOT_USE_YET.txt while gate G1 is not passed)
  feedback_message.txt   once the initial response is archived: the original message, the
                verbatim initial response and the feedback block, for a NEW chat (the original
                incognito chats were closed, so the same-session iteration is replayed)
  (00_FEEDBACK_NOT_READY.txt while the feedback prompt still contains PENDING)
and session_packets/manifest.json with the SHA-256 of every text and attachment, to be
copied into session_log.md when the sessions are run.

The packets are DRAFT until AI/geometry_payload/functional_surfaces.json has
status VERIFIED (gate G1). Re-run this script after G1 (or via run_pipeline.py).

Usage: python AI/scripts/build_session_packets.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project as pj  # noqa: E402

PACKETS_DIR = os.path.join(pj.PROMPTS_DIR, "session_packets")
BRIEF_PLACEHOLDER_START = "[Paste the complete text between"
DRAFT_MARKER = "00_DO_NOT_USE_YET.txt"
FEEDBACK_MARKER = "00_FEEDBACK_NOT_READY.txt"
REPLAY_OPEN = ("----- This conversation is resumed in a new chat. The message above is the one you received "
               "earlier, with the same attachment. Your earlier answer to it was: -----")
REPLAY_CLOSE = "----- End of your earlier answer. Feedback follows. -----"

MODES = {
    "Mode_I": {
        "prompt": os.path.join(pj.PROMPTS_DIR, "Mode_I", "initial_prompt.md"),
        "block": "MODE I PROMPT",
        "response": os.path.join(pj.PROMPTS_DIR, "Mode_I", "initial_response.md"),
        "feedback": os.path.join(pj.PROMPTS_DIR, "Mode_I", "feedback_prompt.md"),
        "attachment": os.path.join(pj.PROMPTS_DIR, "Mode_I", "drawing_input", "STEPPE_isometric_labelled.png"),
    },
    "Mode_II": {
        "prompt": os.path.join(pj.PROMPTS_DIR, "Mode_II", "initial_prompt.md"),
        "block": "MODE II PROMPT",
        "response": os.path.join(pj.PROMPTS_DIR, "Mode_II", "initial_response.md"),
        "feedback": os.path.join(pj.PROMPTS_DIR, "Mode_II", "feedback_prompt.md"),
        "attachment": os.path.join(pj.PAYLOAD_DIR, "mode_II_input.json"),
    },
}


def block(text: str, name: str) -> str:
    """Text strictly between '===== BEGIN <name> =====' and '===== END <name> ====='."""
    b, e = f"===== BEGIN {name} =====", f"===== END {name} ====="
    if text.count(b) != 1 or text.count(e) != 1:
        raise ValueError(f"markers for {name!r} not found exactly once")
    return text.split(b, 1)[1].split(e, 1)[0].strip("\n")


def compose_message(brief: str, prompt_block: str) -> str:
    lines = prompt_block.splitlines()
    idx = [i for i, ln in enumerate(lines) if ln.startswith(BRIEF_PLACEHOLDER_START)]
    if len(idx) != 1:
        raise ValueError("brief placeholder not found exactly once in the mode prompt")
    i = idx[0]
    out = lines[:i] + brief.strip("\n").splitlines() + lines[i + 1:]
    return "\n".join(out).strip("\n") + "\n"


def verbatim_response(path: str) -> str | None:
    """The archived response text after the '## Verbatim response' heading, or None if not archived."""
    txt = open(path).read()
    if "STATUS: PENDING" in txt or "## Verbatim response" not in txt:
        return None
    body = txt.split("## Verbatim response", 1)[1].strip("\n")
    lines = body.splitlines()
    # drop a trailing unmatched code fence left over from the template
    if sum(1 for ln in lines if ln.strip().startswith("```")) % 2 == 1 and lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip("\n")


def feedback_block(path: str) -> str | None:
    txt = open(path).read()
    try:
        return block(txt, "FEEDBACK")
    except ValueError:
        return None


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def g1_status() -> str:
    labels = json.load(open(os.path.join(pj.PAYLOAD_DIR, "functional_surfaces.json")))
    return labels.get("status", "UNKNOWN")


def build(out_dir: str = PACKETS_DIR) -> dict:
    brief_src = os.path.join(pj.PROMPTS_DIR, "common_task_brief.md")
    brief = block(open(brief_src).read(), "COMMON TASK BRIEF")
    status = g1_status()
    draft = not status.startswith("VERIFIED")
    manifest = {
        "generated_by": "AI/scripts/build_session_packets.py",
        "git_commit_of_sources": pj.git_commit(),
        "sources_dirty": pj.git_dirty(),
        "functional_labels_status": status,
        "packet_status": "DRAFT - DO NOT USE (gate G1 not passed)" if draft else "READY",
        "common_brief_sha256": sha256_bytes(brief.encode()),
        "modes": {},
    }
    for mode, spec in MODES.items():
        d = os.path.join(out_dir, mode)
        if os.path.isdir(d):
            shutil.rmtree(d)
        os.makedirs(d)
        msg = compose_message(brief, block(open(spec["prompt"]).read(), spec["block"]))
        with open(os.path.join(d, "message.txt"), "w") as fh:
            fh.write(msg)
        att_name = os.path.basename(spec["attachment"])
        shutil.copyfile(spec["attachment"], os.path.join(d, att_name))
        if draft:
            with open(os.path.join(d, DRAFT_MARKER), "w") as fh:
                fh.write("Gate G1 has not been passed (AI/geometry_payload/functional_surfaces.json is not "
                         "VERIFIED).\nDo not paste this packet into any AI session yet. After G1, run\n"
                         "  python AI/scripts/build_session_packets.py\nand this file disappears.\n")
        resp, fb = verbatim_response(spec["response"]), feedback_block(spec["feedback"])
        fb_info = None
        if resp and fb:
            fmsg = msg + "\n" + REPLAY_OPEN + "\n\n" + resp + "\n\n" + REPLAY_CLOSE + "\n\n" + fb.strip("\n") + "\n"
            with open(os.path.join(d, "feedback_message.txt"), "w") as fh:
                fh.write(fmsg)
            ready = "PENDING" not in fb
            if not ready:
                with open(os.path.join(d, FEEDBACK_MARKER), "w") as fh:
                    fh.write("The feedback prompt still contains PENDING sections (slicer results of this "
                             "candidate's confirmation run).\nDo not send feedback_message.txt yet.\n")
            fb_info = {"file": pj.rel(os.path.join(d, "feedback_message.txt")),
                       "sha256": sha256_bytes(fmsg.encode()), "ready": ready}
        manifest["modes"][mode] = {
            "message_file": pj.rel(os.path.join(d, "message.txt")),
            "message_sha256": sha256_bytes(msg.encode()),
            "message_chars": len(msg),
            "attachment_file": pj.rel(os.path.join(d, att_name)),
            "attachment_source": pj.rel(spec["attachment"]),
            "attachment_sha256": sha256_bytes(open(spec["attachment"], "rb").read()),
            "feedback_message": fb_info,
        }
    with open(os.path.join(out_dir, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")
    return manifest


def main():
    m = build()
    print(f"packets: {pj.rel(PACKETS_DIR)}  status: {m['packet_status']}")
    for mode, v in m["modes"].items():
        print(f"  {mode}: message {v['message_chars']} chars, attachment {v['attachment_file']} "
              f"sha256 {v['attachment_sha256'][:12]}...")


if __name__ == "__main__":
    main()
