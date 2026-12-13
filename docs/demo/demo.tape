# VHS script for the README demo GIF: https://github.com/charmbracelet/vhs
# Run from the repo root on a machine with vhs, ffmpeg and yt-dlp (faster-whisper only if the video has no captions):
#   vhs docs/demo/demo.tape
# Output: docs/images/demo.gif (add it under the badges in README.md).

Output docs/images/demo.gif
Set Shell "bash"
Set FontSize 15
Set Width 1100
Set Height 640
Set TypingSpeed 35ms
Set Theme "GitHub Dark"

Type "# Same video as docs/walkthrough-fomc.md, first 90 seconds only"
Enter
Type 'python3 scripts/watch_video.py "https://www.youtube.com/watch?v=SVrdJINZGIM" --end 90 --workdir /tmp/fomc-demo --dedup'
Enter
Wait@5m /\$ $/
Sleep 1s
Type "ls /tmp/fomc-demo && head -n 25 /tmp/fomc-demo/report.md"
Enter
Sleep 6s
