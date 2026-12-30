// 두 블로그의 모든 글을 열어 보고 문제를 posts/screens/audit.json 에 적습니다.
// 확인: 글 주소 중복·열림 여부, 깨진 사진, 깨진 링크, 휴대폰 가로 넘침, robots/sitemap, 분류 검색.
const { chromium, devices } = require('playwright');
const fs = require('fs');
const BLOGS = {
  '5060': { url: 'https://eowkdqn37.blogspot.com', tokens: ['연금노후', '지원금복지', '건강의료', '세금절세'] },
  shop: { url: 'https://saenghwal-hyodo.blogspot.com', tokens: ['효도템건강', '생활생필품', '계절템모음'] },
};
const UA = 'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36';
async function get(url) {
  try {
    const r = await fetch(url, { headers: { 'user-agent': UA, 'accept-language': 'ko-KR' }, signal: AbortSignal.timeout(20000) });
    return { status: r.status, final: r.url, text: await r.text() };
  } catch (e) { return { status: 0, error: String(e.cause && e.cause.code || e.message), text: '' }; }
}
(async () => {
  const out = {};
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ ...devices['Pixel 7'], locale: 'ko-KR' });
  for (const [name, b] of Object.entries(BLOGS)) {
    const o = out[name] = { posts: [] };
    const feed = JSON.parse((await get(`${b.url}/feeds/posts/summary?alt=json&max-results=150`)).text).feed;
    const entries = (feed.entry || []).map(e => ({
      title: e.title.$t, id: e.id.$t.split('post-').pop(), published: e.published.$t,
      labels: (e.category || []).map(c => c.term),
      url: (e.link.find(l => l.rel === 'alternate') || {}).href,
    }));
    const seen = {};
    entries.forEach(e => { (seen[e.url] = seen[e.url] || []).push(e.title); });
    o.count = entries.length;
    o.duplicateUrls = Object.entries(seen).filter(([, t]) => t.length > 1);
    const robots = await get(b.url + '/robots.txt'), sm = await get(b.url + '/sitemap.xml'), ads = await get(b.url + '/ads.txt');
    o.robots = robots.text.slice(0, 600); o.adsTxt = [ads.status, ads.text.slice(0, 200)];
    o.sitemap = [sm.status, (sm.text.match(/<loc>/g) || []).length, sm.text.slice(0, 300)];
    o.search = {};
    for (const t of b.tokens) {
      const s = JSON.parse((await get(`${b.url}/feeds/posts/summary?alt=json&max-results=150&q=${encodeURIComponent(t)}`)).text || '{}');
      o.search[t] = s.feed ? (s.feed.entry || []).length : 'error';
    }
    const home = await ctx.newPage();
    await home.goto(b.url + '/', { waitUntil: 'networkidle', timeout: 60000 }).catch(() => {});
    o.home = await home.evaluate(() => ({
      title: document.title, desc: (document.querySelector('meta[name=description]') || {}).content || null,
      verify: (document.querySelector('meta[name=google-site-verification]') || {}).content || null,
      adsense: /adsbygoogle|google-adsense-account/.test(document.documentElement.innerHTML),
      analytics: (document.documentElement.innerHTML.match(/G-[A-Z0-9]{8,}/) || [null])[0],
      widgets: [...document.querySelectorAll('.widget')].map(w => `${w.id}: ${(w.querySelector('h2,h3') || {}).textContent || ''} | ${w.innerText.trim().slice(0, 60)}`),
    }));
    await home.close();
    const links = {};
    for (const e of entries) {
      const p = await ctx.newPage(), r = { ...e };
      try {
        const resp = await p.goto(e.url, { waitUntil: 'networkidle', timeout: 60000 });
        r.status = resp.status();
        Object.assign(r, await p.evaluate(async () => {
          const body = document.querySelector('.post-body, .entry-content') || document.body;
          for (const i of body.querySelectorAll('img')) { i.loading = 'eager'; i.scrollIntoView(); }
          await new Promise(s => setTimeout(s, 1500));
          return {
            shownTitle: ((document.querySelector('.post-title, .entry-title') || {}).innerText || '').trim(),
            robotsMeta: (document.querySelector('meta[name=robots]') || {}).content || null,
            chars: body.innerText.length,
            images: body.querySelectorAll('img').length,
            brokenImages: [...body.querySelectorAll('img')].filter(i => !i.naturalWidth).map(i => i.src),
            credit: [...body.querySelectorAll('p,figcaption,div,small')].filter(x => /^사진:/.test(x.innerText.trim())).map(x => x.innerText.trim().slice(0, 160)),
            overflow: document.documentElement.scrollWidth - window.innerWidth,
            wide: [...body.querySelectorAll('table,pre,img')].filter(x => x.getBoundingClientRect().right > window.innerWidth + 4).length,
            category: /이 글의 분류/.test(body.innerText),
            hrefs: [...body.querySelectorAll('a[href]')].map(a => a.href).filter(h => /^http/.test(h)),
          };
        }));
        r.hrefs.forEach(h => { (links[h] = links[h] || []).push(e.url); });
        delete r.hrefs;
      } catch (err) { r.error = err.message.slice(0, 200); }
      o.posts.push(r);
      await p.close();
    }
    o.linkCount = Object.keys(links).length; o.badLinks = [];
    const queue = Object.keys(links);
    await Promise.all(Array.from({ length: 6 }, async () => {
      while (queue.length) {
        const h = queue.shift(), g = await get(h);
        const internal = h.startsWith(b.url);
        const empty = internal && h.includes('/search') && /검색어와 일치하는 글이 없습니다|일치하는 글이 없|게시물이 없습니다|No posts/.test(g.text);
        if (g.status !== 200 || empty) o.badLinks.push({ href: h, status: g.status, error: g.error, empty, from: [...new Set(links[h])] });
      }
    }));
  }
  await browser.close();
  fs.mkdirSync('posts/screens', { recursive: true });
  fs.writeFileSync('posts/screens/audit.json', JSON.stringify(out, null, 1));
  console.log('audit done');
})();
