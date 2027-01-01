"""Stand-in command TTS: 2.5 s of a 440 Hz tone in the format of argv[1]'s suffix."""
import subprocess, sys
out = sys.argv[1]
enc = {"ogg": ["-c:a", "libopus", "-f", "ogg"], "mp3": ["-f", "mp3"], "wav": ["-f", "wav"]}[out.rsplit(".", 1)[-1]]
FF = sys.argv[2]
subprocess.run([FF, "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2.5:sample_rate=24000", "-af", "volume=3", *enc, out], check=True)
