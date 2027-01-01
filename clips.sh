#!/bin/bash
set -ex
I="-f lavfi -i sine=frequency=440:duration=2.5:sample_rate=24000"
V="volume=3"
ffmpeg -v error -y $I -af $V t.wav
ffmpeg -v error -y -i t.wav -acodec libopus -ac 1 -b:a 48k -vbr on -application voip -f ogg t.ogg
ffmpeg -v error -y -i t.wav -c:a libvorbis v.ogg || ffmpeg -v error -y -i t.wav -c:a vorbis -strict -2 -ac 2 v.ogg
ffmpeg -v error -y -i t.wav t.mp3
ffmpeg -v error -y -i t.wav -c:a aac t.m4a
ffmpeg -v error -y -i t.wav t.flac
ffmpeg -v error -y -i t.wav -c:a libopus t.webm
ls -la t.* v.*
