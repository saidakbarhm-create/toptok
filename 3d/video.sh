#!/bin/bash
# tom_turlari.py --anim kadrlaridan bitta video yig'adi: ./video.sh KADRLAR_PAPKA CHIQISH.mp4
set -e
D=$1; FONT=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf
declare -A NOM=([bir]="Bir nishabli tom" [ikki]="Ikki nishabli tom" [tort]="To‘rt nishabli tom" [mansard]="Mansard tom")
# Bosqich matni va u boshlanadigan kadr (tom_turlari.py dagi START bilan bir xil)
B=("1. Devor:0:5" "2. Mauerlat va balkalar:5:14" "3. Ustun va progonlar:14:24"
   "4. Stropilalar:24:42" "5. Obreshyotka:42:54" "6. Tunuka:54:999")
: > "$D/list.txt"
for t in bir ikki tort mansard; do
  vf="tpad=stop_mode=clone:stop_duration=2,drawtext=fontfile=$FONT:text='${NOM[$t]}':x=24:y=20:fontsize=28:fontcolor=0x1c2430"
  for b in "${B[@]}"; do
    IFS=: read -r matn a z <<< "$b"
    vf+=",drawtext=fontfile=$FONT:text='$matn':x=24:y=h-46:fontsize=22:fontcolor=white:box=1:boxcolor=0x1c2430:boxborderw=9:enable='between(n,$((a > 0 ? a - 1 : 0)),$((z - 2)))'"
  done
  ffmpeg -y -loglevel error -framerate 12 -i "$D/${t}_%04d.png" -vf "$vf" -pix_fmt yuv420p -crf 18 "$D/$t.mp4"
  echo "file '$D/$t.mp4'" >> "$D/list.txt"
done
ffmpeg -y -loglevel error -f concat -safe 0 -i "$D/list.txt" -c copy "$2"
