# 下载 Pexels 照片：参数 "<id>/<文件名>"，第二参数宽度（缩略图 480 / 正式 3200）
p="$1"; w="${2:-480}"; id=$(dirname "$p"); d=pthumbs; [ "$w" -gt 1000 ] && d=photos
[ -s "$d/$id.jpg" ] || curl -s -f -A "Mozilla/5.0" -o "$d/$id.jpg" "https://images.pexels.com/photos/$p?auto=compress&cs=tinysrgb&w=$w" || echo "FAIL $p"
