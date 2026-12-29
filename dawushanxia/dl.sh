# 下载一段 Pexels 视频：参数为 "<id>/<文件名>.mp4"（即 videos.pexels.com/video-files/ 之后的路径）
# 批量：xargs -P 4 -n 1 sh dl.sh < list.txt ；环境变量 OUT 指定目录（默认 pexels）。先下到 .part 再改名，避免残缺文件被当成完成
p="$1"; id=$(dirname "$p"); out="${OUT:-pexels}"; mkdir -p "$out"
[ -s "$out/$id.mp4" ] && exit 0
if curl -s -f --retry 3 -A "Mozilla/5.0" -o "$out/$id.mp4.part" "https://videos.pexels.com/video-files/$p"; then mv -f "$out/$id.mp4.part" "$out/$id.mp4"; else echo "FAIL $p"; fi
