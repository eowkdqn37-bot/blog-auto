// tools/check_urls.txt 의 주소마다 휴대폰 화면 전체 스크린샷과 HTML을 저장합니다.
const { chromium, devices } = require('playwright');
const fs = require('fs');
(async () => {
  const urls = fs.readFileSync('tools/check_urls.txt', 'utf8').split('\n').map(s => s.trim()).filter(s => /^https?:/.test(s));
  fs.mkdirSync('posts/screens', { recursive: true });
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ ...devices['Pixel 7'], locale: 'ko-KR' });
  for (const [i, url] of urls.entries()) {
    const page = await ctx.newPage();
    try {
      await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
      const name = String(i + 1).padStart(2, '0');
      await page.screenshot({ path: `posts/screens/${name}.png`, fullPage: true });
      const body = await page.evaluate(() => { const e = document.querySelector('.post-body, .entry-content, article'); return e ? e.innerHTML : document.body.innerHTML; });
      fs.writeFileSync(`posts/screens/${name}.html`, `<!-- ${url} -->\n` + body);
      fs.writeFileSync(`posts/screens/${name}-full.html`, `<!-- ${url} -->\n` + await page.content());
      console.log('ok', url);
    } catch (e) { console.log('fail', url, e.message); }
    await page.close();
  }
  const desk = await browser.newContext({ viewport: { width: 1366, height: 900 }, locale: 'ko-KR' });
  for (const [i, url] of urls.entries()) {
    if (!/\.blogspot\.com\/?$/.test(url)) continue;
    const page = await desk.newPage();
    try {
      await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
      await page.screenshot({ path: `posts/screens/${String(i + 1).padStart(2, '0')}-pc.png`, fullPage: false });
    } catch (e) { console.log('fail pc', url, e.message); }
    await page.close();
  }
  await browser.close();
})();
