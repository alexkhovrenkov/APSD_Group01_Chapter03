# How to run the two AI sessions (other chatbot)

**Run nothing until gate G1 is passed.** While `00_DO_NOT_USE_YET.txt` is in a mode folder, the packet is a draft. See `AI/validation/G1_checklist.md`.

Each folder holds everything one session receives, and nothing else:

| Folder | Paste | Attach |
|---|---|---|
| `Mode_I/` | the whole of `message.txt` | `STEPPE_isometric_labelled.png` |
| `Mode_II/` | the whole of `message.txt` | `mode_II_input.json` |

`manifest.json` gives the SHA-256 of each message and attachment. Copy those into `../session_log.md`.

## Before you start (once)

1. **Pick one chatbot that accepts image and file uploads** (for example ChatGPT, Gemini or Claude.ai), and use the **same model for both modes**. Write down the exact model name as the app shows it, such as "GPT-x.x" or "Gemini x.x Pro".
2. **Turn memory off**, or use a temporary/incognito chat. Don't use a project or workspace with files or custom instructions.
3. If you can, turn off web search for both sessions. Code execution must be either on or off in **both**. Record which.
4. Make sure nobody has discussed STEPPE with this chatbot account in a chat that memory could pick up.

## Session steps (do Mode I and Mode II in two separate new chats)

| Step | Action |
|---|---|
| 1 | Note the start time in `../../validation/effort_log.csv` |
| 2 | Open a **new** chat |
| 3 | Open `message.txt` in a text editor, select all, copy, and paste it into the chat box. Don't add or remove anything |
| 4 | Attach the one file from the same folder, and send |
| 5 | When the answer is complete, use the chatbot's **copy** button and paste the whole response into the `Verbatim response` block of `../Mode_X/initial_response.md`. Fill in the header table (provider, model, time, operator, settings, attachment SHA-256) |
| 6 | Save the session as evidence: a share link, an export, or full-page screenshots in `../Mode_X/raw/` |
| 7 | Note the end time. **Commit now, before you send anything else to the chat** |
| 8 | Leave the chat open. The feedback iteration (G3) goes into the same chat later |

**Do not** correct the AI, ask follow-up questions or regenerate the answer before step 7. If you regenerate by accident, archive both answers and say which one is used.

## After both sessions

Send both `initial_response.md` files to Claude Code, or tell it they are committed. It then:

- checks the responses against the geometry (G1/G2);
- adds the candidates to `AI/scripts/config/orientations.json` and runs `analyze_orientations.py`;
- gives you the exact Slicer Lab click sequence for each candidate.

You then slice each one by following `AI/slicer_lab_procedure.md`. Claude Code drafts the feedback prompts from your slicer results.

## Feedback iteration (G3), in a new chat

The original incognito chats were closed, so the feedback replays the conversation in one message:

1. Once the confirmation slice for a mode is exported, Claude Code fills in the slicer results in `../Mode_X/feedback_prompt.md` and rebuilds the packets. `00_FEEDBACK_NOT_READY.txt` then disappears.
2. Open a **new incognito chat** with the same model and effort setting.
3. Paste the whole of `feedback_message.txt` and attach the same file as before (and the support-preview screenshot, if the prompt asks for it).
4. **Before closing the chat:** copy the full answer into `../Mode_X/revised_response.md`, take screenshots of the whole chat into `../Mode_X/raw/`, and note the duration.
