---
name: trial-reel-editor
description: Edit Instagram trial reel variations in Palmier Pro via MCP. Use for four or five filmed hooks on one body, a list with a different item first in each version, or alternate takes. Create editable vertical timelines and review the batch before export.
---

# Trial Reel Editor
Orgrowth • Trial reels edition • Mac and Claude Code

## Start here
Work locally with the creator's own footage. Open Palmier Pro and check the connected tools in /mcp. If missing, give the creator this Terminal command to run in the folder where they start Claude Code, then reconnect.

    claude mcp add --transport http palmier-pro http://127.0.0.1:19789/mcp

Official setup: https://www.palmier.io/docs/agent-and-mcp

Check the live tool schemas. If no connection, prepare an edit list with timecodes and report the blocker. Never claim a timeline or export exists without verifying it. Do not modify originals, overwrite an existing project, post, or schedule anything.

Ask only for missing essentials: source folder, intended takeaway, mode, exact CTA if there is one and any reference. Find the script, alternate takes, clean audio and licensed music if supplied. Keep media in place. Before editing, inspect frame rate, rotation, resolution and sound. Use get_transcript or the supplied transcript and inspect the cut boundaries. Identify false starts, repeats, interviewer prompts, filler, coughs and flubbed endings. Preserve the complete meaning and include the question when the answer needs it.

Make a shot log with label, source path, in and out frames (out exclusive), spoken words and any graphic that belongs to the shot. Keep the CTA separate. Present a compact plan with version, first shot, text hook, body order and missing material. If footage is short, give the creator a pick-up list. Do not invent a take or an endorsement.

## A. Four or five recorded hooks
Pick distinct spoken and visual starts, ideally five to six seconds each. Align a different, accurate text hook with each opening. Use as many clean openings as actually exist. Join each to the first complete sentence of the body. Check for repeated introductions or dangling pronouns.

For a shared edit, build one BODY timeline containing the body footage, sound and graphics. On each fresh version timeline place its hook at frame zero and add the BODY timelineId as mediaRef immediately after it. Keep each version's captions and any unique overlays on that version. If the body gets shorter, update each nested durationFrames. If longer, reinsert the nested clip at the same join and recheck totalFrames.

For alternate cuts, construct independent timelines instead. Swap in other clean takes, useful cutaways or different demonstrations. Keep claims, numbers and meaning intact. Flag heavy reuse when material is limited. A shared body tests openings but shares picture and sound. Never promise reach or a particular platform decision.

## B. One list, many openings
Only reorder genuinely independent items. Keep question, answer, reaction and graphic together. Remove ordinal references that would become wrong. For rankings, tutorials or narrative dependencies, leave the sequence intact and use mode A or ask for permission to rewrite transitions.

Use Python 3 with scripts/list-orders.py in this skill directory. Give each item a unique name in filming order. For example:

    python3 scripts/list-orders.py "Claude Code" Apify yt-dlp Gemini Notion Vercel Beehiiv Trigger.dev

Compare with examples/hype-vs-value.csv. The eight rows reproduce the eight Palmier tabs. V1 starts Claude Code, Apify, Trigger.dev. V2 starts Apify, yt-dlp, Claude Code. Each item leads once. With an even item count, every ordered pair of neighbouring items occurs once across the complete set. With odd counts some joins repeat. Reordering still reuses footage.

Build one timeline per row. Use a new text angle for each, for example “AI tools I’d actually pay for again” versus “Which AI tools are worth the hype?” Keep the CTA last and only once. Use a different take where available. Check every join for abrupt breaths or clipped words. Do not put a common intro ahead of the first item.

## Build in Palmier Pro
1. Create a fresh project with manage_project, aspectRatio 9:16, quality 1080p and the source frame rate where supported. Use the initial timeline and create_timeline for the others. Name each tab V1 plus its opening, V2 plus its opening, and so on. Confirm the active timeline before every write. Import each file once with import_media.
2. Place connected dialogue and picture with add_clips. Use each mediaRef, startFrame and source range in seconds converted from frame boundaries. Accumulate actual placed durations. Read back get_timeline after each batch. Match audio.frames to picture frames, fixing one-frame mismatches on the linked audio id using set_clip_properties. Avoid gaps, overlapping syllables and unintended ripple edits. Set 1080 by 1920 with set_project_settings after adding footage, then verify. Keep separate Hook, CTA, Main, Dialogue, Music and SFX tracks as needed. Re-read track IDs after adding layers.
3. Use add_texts for native editable titles. One centred box per block with balanced line breaks. Start with SF Pro Display Bold if available. Omit sentence-ending full stops on screen. In the example, a hook at y 0.645 with fontSize 26 clears the chin, then fades out over six frames just before the chart rises. Match the CTA to the hook. Adjust for the actual face, interface and graphics. For a letterboxed reference, optionally use scripts/measure-reference.py with Python 3, Pillow and FFmpeg to measure it. Check with capture_frame.
4. Time captions to the final speech for each cut. Check names and product spelling. Write a separate SRT per version, with cues starting on spoken words, short readable phrases, no overlaps and no trailing text past picture. Import the SRT with import_media, call add_captions with subtitleMediaRef alone, then update_text on the returned captionGroupId. Keep the group editable. Do not add a second set over existing subtitles.
5. Use only supplied or cleared music and effects. If unavailable keep clean dialogue. Check the hook, every join and CTA at normal speed. Check actual frames for clipped text, hidden graphics, black frames and faces under interface controls. Confirm totalFrames ends with picture, including nested clips. Save the new project and verify it reopens. Leave existing projects alone.

## Review and handover
Report each tab, duration, hook, source order, changed takes and any repeated sections. Suggest a sequence starting strong, then choosing the most different remaining version. Give each its own post caption. Copy examples/results.csv to the working folder with a new name and fill in planned rows. Keep results blank until measured. Suggest at least three hours between variations. If one stalls at zero, pause for 24 hours and restart with fresh material.

Wait for review unless export is already requested. For export, select each version explicitly, verify its duration, run export_project for one H.264 MP4 per version to a new path, and wait for manage_exports to confirm completion. Inspect files, sound sync, joins, first and last frames. Never concatenate versions. With FFmpeg available, use the optional helper on a new output path and verify its verdict:

    python3 scripts/master-loudness.py raw-v1.mp4 mastered-v1.mp4
    python3 scripts/master-loudness.py mastered-v1.mp4 --measure

The house target is -12 LUFS with a -0.1 dBTP ceiling. Keep originals. Report unverified checks and provide project and export paths.
