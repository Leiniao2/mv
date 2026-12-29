---
name: lyric-mv
description: 把用户自己有版权的歌曲（wav/mp3）做成带歌词字幕的 1080p MV：whisper 对齐歌词时间轴，从 Pexels 搜集免费实拍视频，按歌词逐句切镜，统一调色，叠加歌词与片头署名，输出 mp4。用户说"做成MV"、"给这首歌配画面"、"歌词视频"时使用。
---

# 歌词 MV 制作流程

参考成片：`/Users/yin/Personal/mv/ballet/`（《独自芭蕾》，用户认可的最终版本）。`scripts/` 里是那次的脚本，直接复制到新工作目录改镜头表和歌词即可。

## 用户偏好（务必遵守）

- **素材只用 Pexels 实拍**（Pexels License：免费商用、无需署名）。以实拍视频为主，**Pexels 实拍照片配缓慢推拉也可以当视频用**（视频库找不到的意象，如汉服背影、木格窗、酒器）。**不要用 AI 生成图或 AI 生成视频**，除非用户明确要求。
- **不加胶片颗粒/噪点**，不要把黑位抬高导致画面发灰；画面要清晰。避免浅景深、虚焦的镜头放在开头。
- 歌词里的具体物件找不到贴切素材时，**不要硬凑**（例如"糖船"找成天空中的金色帆船雕塑被否掉），改为表现这句的情绪（"怠倦" → 慵懒摇扇的古装贵妇）。
- **人物只用不对视镜头的段落**（侧脸、低头、背影、远景、手部、剪影），不要正脸看镜头的片段；**画面里不能有非亚洲人**。**全片只能有一位露脸的主角**，把这个人的几条素材拆成十几段贯穿全片；其他任何人物（别的汉服女子、照片里的背影/侧影、路人）都不能出现，主角之外只允许无人空镜和不露脸的手部镜头，素材里有人入画的几秒要掐掉。
- 古风题材不能出现现代玻璃窗、汽车、游客人群、现代建筑与服饰；也不要用一眼能认出的明清皇家园林/宫殿（颐和园、故宫、天坛），时代与宋词不合，园林空镜用江南粉墙黛瓦、长廊水榭。联系表看不出的穿帮要抽每个镜头的大图复查。
- 说酒不能出现茶壶茶具；说大雁必须是雁阵（V 字雁阵/鹅雁），不能用鹦鹉、椋鸟等杂鸟。画面不必句句对准歌词，情绪连贯和人物一致更重要。
- 不复用其他歌曲项目里用过的素材；素材不必全部下载完再开工。
- 署名格式按用户给的：`作词 X　作曲 X　演唱 X`，片头标题 + 署名，片尾再出一次。

## 步骤

### 1. 准备
- 工作目录建在 `/Users/yin/Personal/mv/<歌名拼音>/`。歌曲通常在 `~/Downloads/`。`ffmpeg -i 原文件 song.wav`。
- Python 环境：`/Users/yin/Personal/mv/.venv/bin/python`（已有 mlx-whisper、librosa、pillow、numpy）。系统 python3 没有 PIL。
- 把用户给的歌词逐行存成 `lyrics.txt`。

### 2. 歌词时间轴
- `python scripts/transcribe.py song.wav`，得到逐字时间戳（whisper.json）。识别文字会有错别字，**只取时间，字幕内容用用户原文**。
- 整首识别常把间奏后的一段整个漏掉或标成 "Zither Harp"：对漏掉区间单独跑 `transcribe.py song.wav <起秒> <时长> "<该段歌词>"`。
- 用 librosa 看 RMS 能量找出前奏、间奏、安静段、尾奏，以及重复的副歌。
- 结果写成 `LYR = [(起, 止, "歌词"), ...]`（放在 compose.py）。每句起点就是切镜点。

### 3. 构思
- 先读懂歌词叙事，把段落分成几条视觉线（例如：现实练功房 ↔ 幻想宫廷 ↔ 夜/告别），每句列出想要的画面，再据此拟英文搜索词。
- 副歌每句一个镜头；间奏约每 4 秒（2 小节）一个镜头；进入幻想段用闪白转场。

### 4. 搜集 Pexels 素材（Claude in Chrome）
- 打开任意 Pexels 视频搜索页，用 `javascript_tool` 执行 `scripts/pexels_harvest.js`（改 `Q` 关键词，一次可几十个），再用 `get_page_text` 读出 `查询词|标题|路径` 列表。
  - javascript_tool 返回值约 1000 字截断、含查询串的 URL 会被拦 → 所以写进页面再读。
  - 页面导航后 `window` 变量会丢失。
  - curl 访问 pexels.com 网页会 403，但 `videos.pexels.com/video-files/<路径>` 可直接下载。
- 挑候选写入列表文件，每行 `<id>/<文件名>.mp4`，然后 `xargs -P 3 -n 1 sh scripts/dl.sh < list.txt`（**并发别超 4**，Pexels 单连接约 1.5 MB/s，几十路并发反而全部掉到 10 KB/s）。
  - 下载要用 Bash 的 `run_in_background: true`，`nohup … &` 会在工具调用结束时被杀，留下残缺文件；dl.sh 已改为先下 `.part` 再改名，`verify.sh` 可按 Content-Length 校验。
  - 候选多（>100 条）时先下 SD 预览审片：harvest 时同时取 `video_files` 里最小的 640 宽文件路径，下到 `pexels_sd/`，`SRC=pexels_sd python scripts/thumbs.py …` 出联系表，只对选中的镜头下 1080p（新式 id 的 SD/HD 文件 id 不同，不能从 HD 路径推算）。
  - `python scripts/sources.py` 按 edit.py 镜头表生成 `素材来源.txt`。
- `python scripts/thumbs.py list.txt sheet` 生成联系表（每段 4 帧 + 时长），**逐张用 Read 看完再定镜头和入点**；入点按 4 帧所在的 12.5/37.5/62.5/87.5% 位置推算。
- 有用的搜索词经验：`ballerina / ballet studio / pointe shoes / ballerina stage spotlight / rococo / aristocrat / period costume dance / masquerade ball / red velvet curtain / opera house / candle flame dark / chandelier crystal / window curtain wind / building demolition / abandoned building / old wall clock / tape recorder / sunset window`。同一拍摄者的系列素材（相邻 id，如 6718794–6719122 的时代服装宴会）风格统一，很好用。

### 非 Pexels 素材（用户自带 / 指定来源的视频）
- 用户明确要求用某位艺人的画面时，Pexels 没有；可用 `yt-dlp -f "bv*[height<=1080][ext=mp4]/bv*[height<=1080]/bv*" -o taylor/<name>.mp4` 下官方 MV（先 `--flat-playlist --print` 查 id、`-F` 看最高分辨率，2010 年前的老 MV 常只有 480p 不能用）。要向用户说明版权风险（仅供个人欣赏、上传会被认领）。
- `scripts/edit.py` 支持 `ts_<name>` 素材 id（文件 `taylor/<name>.mp4`）和按 id 的 `PRE` 前置滤镜；2.35:1 的 MV 用 `ffmpeg -vf cropdetect` 查黑边后写 `PRE["ts_x"] = "crop=1920:816:0:132"`。durations.json 里要补 `ts_` 条目。
- 审片：`scripts/ts_sheets.py <name> <步长秒>` 出整支抽帧表；选定区间后 `scripts/ts_strip.py <name> [pre=crop=…] 60-69 80-89` 出 1 秒步长条，**官方 MV 平均 2–3 秒一剪**，入点必须按 1 秒条确认，否则会切进别的场景（Mine 60 秒那次就落到海滩）。
- `scripts/review_sheets.py` 出全片每镜中间帧表，`--final` 从成片抽每句歌词起点后 0.6 秒。

### 5. 剪辑（scripts/edit.py）
- 镜头表 `S = [(起始秒, Pexels id, 入点秒, 调色), ...]`，最后一项可用 `"BLACK"`。每个镜头持续到下一项起点。切点 ≈ 该句人声起点前 0.1–0.15 秒。
- 每段单独渲染成 1920x1080/30fps：`setpts`（素材不够长就自动放慢）→ `scale` 铺满并居中裁切 → 调色 → `tpad` 防短。帧数按 `round(t*30)` 差值计算，保证总帧数 = 歌曲时长×30（脚本最后会打印核对）。
- 调色预设：`warm`（现实午后）、`gold`（宫廷烛光）、`night`（夜）、`stage`（舞台暗场）。curves 只轻微压缩，不要大幅抬黑位。
- 分段并行渲染后用 concat 无损拼成 `video_raw.mp4`。改一个镜头只需删掉 `seg/<序号>.mp4` 重跑。

### 6. 合成（scripts/compose.py）
- 本机 ffmpeg **没有 libass**（无 subtitles/ass 滤镜），所以字幕用 PIL 画成 RGBA 图层，numpy 逐帧叠加：歌词（宋体 Songti.ttc，56px，底部，柔和阴影，0.25s 淡入淡出）、片头标题 + 署名、片尾标题 + 署名、闪白转场、轻微暗角、首尾淡入淡出。
- 12 路并行分块处理，x264 `-crf 18 -preset slow`，最后混入 `song.wav`（AAC 320k）。成片约 150MB / 4 分钟。
- 先跑 `python compose.py --still 7 36 106` 出几张静帧检查标题和字幕排版，再完整渲染。

### 7. 检查与交付
- 全片每个镜头抽中间帧拼成联系表（参考成片做法），检查构图、调色、有无不合适的画面（裸露、现代穿帮、错误文字等）。
- 再把 `video_raw.mp4` 按 0.5 秒抽帧（192x108，10 列）扫一遍全片：Pexels 素材常是多段拼接或有路人入画，中间帧看不出（《声声慢》里写字素材 4.35s 后切到老人脸，只闪 0.2 秒就被用户抓到）。
- 成片抽 8–10 帧核对歌词与画面同步。
- 写 `素材来源.txt` 列出所有 Pexels 链接。
- 回复用户：成片路径、时长、结构概述、哪些歌词换了意象、需要用户知道的取舍。
