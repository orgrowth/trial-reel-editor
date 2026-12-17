# Trial Reel Editor

Cut a batch of Instagram trial reels with Claude Code and Palmier Pro on Mac. Each version gets its own editable vertical timeline.

## Install

With Git installed, run this once in Terminal.

```sh
git clone https://github.com/orgrowth/trial-reel-editor.git ~/.claude/skills/trial-reel-editor
```

Open Palmier Pro. In a fresh Claude Code session opened in your footage folder, run either prompt below. If Palmier is missing from /mcp, follow [Palmier’s connection instructions](https://www.palmier.io/docs/agent-and-mcp) in that folder first.

## Test recorded hooks

> /trial-reel-editor Build a timeline for each filmed opening. Use one shared body and editable captions. Show me the joins before export.

## Edit a list

> /trial-reel-editor Keep each question with its answer. Give every item a turn as the opener, change the order of the remaining items and keep my CTA last. Show me the plan, then build the timelines for review.

[Eight real shot orders](examples/hype-vs-value.csv) · [Results tracker](examples/results.csv)

The list planner uses Python 3. The optional loudness and reference scripts use FFmpeg and ffprobe. The reference tool also needs Pillow. Use your own footage and cleared audio. Check each cut before posting. The skill never posts to Instagram.
