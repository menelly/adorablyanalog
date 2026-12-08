# 🎞️ each scene = still slide + Selene clip, padded 0.5s each side, soft 0.35s fade from/to the page's off-white. Nothing zooms or moves.
set -e
for a in audio/*.mp3; do
  id=$(basename $a .mp3)
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 $a)
  T=$(python -c "print(round($d+1.0,3))"); FO=$(python -c "print(round($d+1.0-0.35,3))")
  ffmpeg -y -v error -loop 1 -framerate 30 -i slides/$id.png -i $a \
    -filter_complex "[0:v]scale=1920:1080,format=yuv420p,fade=t=in:st=0:d=0.35:color=0xFAFBFC,fade=t=out:st=$FO:d=0.35:color=0xFAFBFC[v];[1:a]adelay=500|500,apad,aresample=48000[a]" \
    -map "[v]" -map "[a]" -t $T -c:v libx264 -preset medium -crf 18 -r 30 -c:a aac -b:a 192k -ac 2 seg/$id.mp4
  echo "file 'seg/$id.mp4'" 
done > concat.txt
ffmpeg -y -v error -f concat -safe 0 -i concat.txt -c copy AMI_intro.mp4
ffprobe -v error -show_entries format=duration -of csv=p=0 AMI_intro.mp4
