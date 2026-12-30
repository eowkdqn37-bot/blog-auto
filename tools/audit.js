// 두 블로그의 모든 글을 피드(공개 글 목록)로 읽어 문제를 posts/screens/audit.json 에 적습니다. (1분 안쪽)
// 글 화면을 하나씩 열면 구글이 자동 접속으로 보고 막으므로(429) 피드와 바깥 링크·사진 주소만 확인합니다.
// 확인: 같은 주소를 쓰는 글, 깨진 사진, 깨진 바깥 링크, 임시저장된 글로 가는 링크, 분류 상자, 분류 검색 결과 수.
const fs = require('fs');
const BLOGS = {
  '5060': { url: 'https://eowkdqn37.blogspot.com', tokens: ['연금노후', '지원금복지', '건강의료', '세금절세'] },
  shop: { url: 'https://saenghwal-hyodo.blogspot.com', tokens: ['효도템건강', '생활생필품', '계절템모음'] },
};
async function get(url, text) {
  try {
    const r = await fetch(url, { headers: { 'accept-language': 'ko-KR' }, signal: AbortSignal.timeout(15000) });
    const body = text ? await r.text() : (r.body && await r.body.cancel(), '');
    return { status: r.status, type: r.headers.get('content-type'), text: body };
  } catch (e) { return { status: 0, error: String((e.cause && e.cause.code) || e.message), text: '' }; }
}
const attrs = (html, tag, name) => [...html.matchAll(new RegExp(`<${tag}\\b[^>]*?\\b${name}=["']([^"']+)["']`, 'gi'))]
  .map(m => m[1].replace(/&amp;/g, '&'));
async function audit(b) {
  const res = await get(`${b.url}/feeds/posts/default?alt=json&max-results=150`, true);
  if (res.status !== 200) return { error: `피드 읽기 실패 ${res.status}` };
  const posts = (JSON.parse(res.text).feed.entry || []).map(e => {
    const html = (e.content || {}).$t || '', text = html.replace(/<[^>]+>/g, ' ');
    return {
      title: e.title.$t, published: e.published.$t, updated: e.updated.$t, labels: (e.category || []).map(c => c.term),
      url: (e.link.find(l => l.rel === 'alternate') || {}).href, chars: text.replace(/\s+/g, ' ').length,
      category: text.includes('이 글의 분류'), images: attrs(html, 'img', 'src'), links: attrs(html, 'a', 'href'),
      noAlt: (html.match(/<img\b(?![^>]*\balt=["'][^"']+)[^>]*>/gi) || []).length,
      credit: text.match(/사진:[^\n]{0,100}/g) || [],
    };
  });
  const byUrl = {}, uses = {};
  posts.forEach(p => {
    (byUrl[p.url] = byUrl[p.url] || []).push(p.title);
    [...p.images, ...p.links].filter(h => /^https?:/.test(h)).forEach(h => { (uses[h] = uses[h] || new Set()).add(p.url); });
  });
  const o = { count: posts.length, duplicateUrls: Object.entries(byUrl).filter(([, t]) => t.length > 1), missingInternal: [], broken: [], unverified: [], search: {} };
  const internal = h => h.startsWith(b.url);
  Object.keys(uses).filter(h => internal(h) && /\/\d{4}\/\d\d\//.test(h) && !byUrl[h.split(/[?#]/)[0]])
    .forEach(h => o.missingInternal.push({ href: h, from: [...uses[h]] }));
  // 글 속 "함께 보면 좋은 글" 검색 링크가 빈 결과로 가는지는 피드 검색으로 확인
  const words = new Set([...b.tokens, ...Object.keys(uses).filter(h => internal(h) && h.includes('/search?')).map(h => new URL(h).searchParams.get('q')).filter(Boolean)]);
  for (const w of words) {
    const s = await get(`${b.url}/feeds/posts/summary?alt=json&max-results=150&q=${encodeURIComponent(w)}`, true);
    o.search[w] = s.status === 200 ? (JSON.parse(s.text).feed.entry || []).length : `오류 ${s.status}`;
  }
  const queue = Object.keys(uses).filter(h => !internal(h));
  o.checked = queue.length;
  await Promise.all(Array.from({ length: 10 }, async () => {
    while (queue.length) {
      const h = queue.shift(), g = await get(h);
      // 404·410만 진짜 깨진 링크. 403이나 연결 끊김은 사이트가 자동 접속을 막은 것일 수 있어 따로 적음
      const row = { href: h, status: g.status, error: g.error, from: [...uses[h]] };
      if (g.status === 404 || g.status === 410) o.broken.push(row);
      else if (g.status !== 200) o.unverified.push(row);
    }
  }));
  o.posts = posts;
  return o;
}
(async () => {
  const names = Object.keys(BLOGS), done = await Promise.all(names.map(n => audit(BLOGS[n])));
  fs.mkdirSync('posts/screens', { recursive: true });
  fs.writeFileSync('posts/screens/audit.json', JSON.stringify(Object.fromEntries(names.map((n, i) => [n, done[i]])), null, 1));
  process.exit(done.some(d => d.error) ? 1 : 0);
})();
// 결과는 실행한 브랜치에 저장됩니다.
