// 메인화면 꾸미기 코드를 실제 블로그에 임시로 넣어 보고 스크린샷을 찍습니다 (블로그는 바뀌지 않음).
const { chromium, devices } = require('playwright');
const fs = require('fs');
const blogs = [['5060', 'https://eowkdqn37.blogspot.com/'], ['shop', 'https://saenghwal-hyodo.blogspot.com/']];
(async () => {
  fs.mkdirSync('posts/screens/home', { recursive: true });
  const browser = await chromium.launch();
  for (const [key, url] of blogs) {
    const gadget = fs.readFileSync(`branding/home/home-${key}.html`, 'utf8');
    const css = fs.readFileSync(`branding/${key}/blog.css`, 'utf8');
    for (const [dev, opts] of [['phone', { ...devices['Pixel 7'] }], ['pc', { viewport: { width: 1366, height: 900 } }]]) {
      const ctx = await browser.newContext({ ...opts, locale: 'ko-KR' });
      const page = await ctx.newPage();
      page.on('pageerror', e => console.log('pageerror', key, e.message));
      await page.goto(url, { waitUntil: 'networkidle', timeout: 60000 });
      await page.evaluate(({ gadget, css }) => {
        const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
        const blog = document.querySelector('.Blog');
        const w = document.createElement('div'); w.className = 'widget HTML';
        const box = document.createElement('div'); box.className = 'widget-content'; w.appendChild(box);
        blog.parentNode.insertBefore(w, blog);
        const tmp = document.createElement('div'); tmp.innerHTML = gadget;
        [...tmp.childNodes].forEach(n => {
          if (n.tagName === 'SCRIPT') { const s = document.createElement('script'); s.textContent = n.textContent; box.appendChild(s); }
          else box.appendChild(n);
        });
      }, { gadget, css });
      await page.waitForTimeout(4000);
      await page.screenshot({ path: `posts/screens/home/${key}-${dev}.png`, fullPage: true });
      await page.locator('#mz-home').screenshot({ path: `posts/screens/home/${key}-${dev}-gadget.png` });
      console.log('ok', key, dev);
      await ctx.close();
    }
  }
  await browser.close();
})();
