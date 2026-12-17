# Recording the README demo

The README has a still result (one card from the FOMC run) but no moving demo yet. This folder holds a ready script for one.

## Terminal GIF (pipeline only)

`demo.tape` is a [VHS](https://github.com/charmbracelet/vhs) script. It runs the pipeline on the first 90 seconds of the video used in [the FOMC walkthrough](../walkthrough-fomc.md) and shows the files it writes and the top of `report.md`.

```bash
vhs docs/demo/demo.tape
```

It needs vhs, ffmpeg and yt-dlp on the recording machine. The default `--whisper auto` uses the video's captions when YouTube has them and falls back to local faster-whisper only when it does not. Record a second run so the GIF shows the cached, typical time.

## Screen recording (Claude watching)

The stronger demo is Claude itself answering a question about a video:

1. Open Claude Code with the plugin installed.
2. Ask: *"Watch https://www.youtube.com/watch?v=SVrdJINZGIM and tell me the rate decision, with the timestamp."*
3. Record the screen until the answer with the timestamp and frame appears (about a minute).
4. Cut the waiting in the middle, convert to GIF or MP4 and put it under the badges in `README.md`.
