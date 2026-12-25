#!/bin/zsh
# 用法：add_sound.sh 影片.mp4 輸出.mp4（畫面原封不動，只加聲音）
cd "${0:A:h}"
/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 sound.py renders/sound.wav >/dev/null || exit 1
ffmpeg -y -loglevel error -i $1 -i renders/sound.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 224k -movflags +faststart $2
