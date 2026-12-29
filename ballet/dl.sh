p="$1"; id=$(dirname "$p"); [ -s "pexels/$id.mp4" ] || curl -s -f -A "Mozilla/5.0" -o "pexels/$id.mp4" "https://videos.pexels.com/video-files/$p" || echo "FAIL $p"
