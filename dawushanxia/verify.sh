# 校验已下载文件大小是否等于服务器 Content-Length，不等则删除（残缺文件）
p="$1"; id=$(dirname "$p"); f="pexels/$id.mp4"
[ -f "$f" ] || exit 0
cl=$(curl -sI -A "Mozilla/5.0" "https://videos.pexels.com/video-files/$p" | tr -d '\r' | awk 'tolower($1)=="content-length:"{print $2}')
sz=$(stat -f%z "$f")
if [ -n "$cl" ] && [ "$cl" != "$sz" ]; then echo "PARTIAL $id $sz/$cl"; rm -f "$f"; fi
