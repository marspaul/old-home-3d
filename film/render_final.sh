#!/bin/zsh
# 算 1080p 正式版；已算好的格會跳過，中斷後重跑這支就會接著算
cd "${0:A:h}"
out=frames_1080 total=984
for try in 1 2 3 4 5 6; do
  caffeinate -i /Applications/Blender.app/Contents/MacOS/Blender -b film.blend --python-exit-code 1 --python flight.py -- render $out 1920 48 24 </dev/null >> $out/render.log 2>&1
  code=$?
  have=$(ls $out | grep -cE '^[0-9]{5}\.png$')
  echo "$(date '+%m-%d %H:%M') 第 ${try} 次結束，代碼 ${code}，完成 ${have}/${total}"
  [[ $have -ge $total ]] && break
  sleep 10
done
[[ $have -ge $total ]] || { grep -E 'Error|error' $out/render.log | tail -5; exit 1 }
ffmpeg -y -loglevel error -framerate 24 -i $out/%05d.png -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -movflags +faststart renders/step4_final.mp4 || exit 1
ffprobe -v error -show_entries stream=width,height,nb_frames,duration -of csv=p=0 renders/step4_final.mp4
ls -la renders/step4_final.mp4
