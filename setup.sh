#!/bin/bash
set -x
sw_vers
sudo safaridriver --enable
brew list ffmpeg >/dev/null 2>&1 || HOMEBREW_NO_AUTO_UPDATE=1 brew install ffmpeg
HOMEBREW_NO_AUTO_UPDATE=1 brew install --cask blackhole-2ch || true
sudo killall coreaudiod || true
sleep 3
system_profiler SPAudioDataType
ffmpeg -hide_banner -encoders 2>/dev/null | grep -E 'opus|mp3|aac|vorbis'
