# 下载一段 Pexels 视频：参数为 "<id>/<文件名>.mp4"（即 videos.pexels.com/video-files/ 之后的路径）
# 批量：xargs -P 12 -n 1 sh dl.sh < list.txt
p="$1"; id=$(dirname "$p"); mkdir -p pexels
[ -s "pexels/$id.mp4" ] || curl -s -f -A "Mozilla/5.0" -o "pexels/$id.mp4" "https://videos.pexels.com/video-files/$p" || echo "FAIL $p"
