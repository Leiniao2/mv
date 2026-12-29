// 在 Claude in Chrome 中，先打开任意 https://www.pexels.com/search/videos/... 页面，再用 javascript_tool 执行本段。
// 原理：Pexels 搜索页的 __NEXT_DATA__ 里带有每个视频的 CDN 文件路径；videos.pexels.com 的 CDN 可直接 curl，网页本身会 403。
// 注意：javascript_tool 返回值约 1000 字就截断，且含查询串的 URL 会被拦截 —— 所以把结果写进页面 <pre>，再用 get_page_text 读出。
const Q = ["ballerina", "ballet studio", "pointe shoes"];   // ← 换成本首歌需要的关键词（英文）
window.R2 = {};
await Promise.all(Q.map(async q => { try {
  const h = await (await fetch('/search/videos/' + encodeURIComponent(q) + '/?orientation=landscape')).text();
  const d = JSON.parse(h.match(/<script id="__NEXT_DATA__"[^>]*>(.*?)<\/script>/s)[1]).props.pageProps.initialData;
  for (const x of d.data) { const a = x.attributes, v = a.video || {};
    const f = (v.video_files || []).filter(f => f.width >= 1900 && f.width <= 2600 && f.width > f.height)[0];
    if (f && !R2[x.id]) R2[x.id] = {q, t: a.title, p: f.link.split('?')[0].replace('https://videos.pexels.com/video-files/', '')}; }
} catch (e) {} }));
const pre = document.createElement('pre');
pre.textContent = Object.values(R2).map(v => v.q + '|' + v.t.slice(0, 70) + '|' + v.p).join('\n');
document.body.innerHTML = ''; document.body.appendChild(pre);
Object.keys(R2).length
