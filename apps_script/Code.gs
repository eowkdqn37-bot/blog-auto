/**
 * 블로그 자동 발행 (구글 Apps Script)
 *
 * GitHub 저장소 posts/ready/ 에 새 글 파일이 올라오면, Blogger의 "이메일로 게시" 주소로
 * 보내 블로그에 발행하고, 키워드 시트에 결과를 적습니다. 구글 클라우드 설정이 필요 없습니다.
 *
 * 처음 한 번: 위쪽 함수 목록에서 setup 을 고르고 ▶ 실행 → 권한 허용.
 */
const CONFIG = {
  REPO: 'eowkdqn37-bot/blog-auto',
  BRANCH: 'main',
  SHEET_ID: '1-xIzCW3yp3bhF30rGm5Q00tUfYuh7LQEnWKnYxR3Axc',
  SHEET_TAB: '글목록',
  SETTINGS_TAB: '설정',
  BLOG_FEED: 'https://eowkdqn37.blogspot.com/feeds/posts/default?alt=json&max-results=150',
  BLOG_HOST: 'eowkdqn37.blogspot.com',
  VIEWS_TAB: '조회수',
  MAX_PER_RUN: 2,
};

function setup() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('checkAndPublish').timeBased().everyHours(1).create();
  checkAndPublish();
  Logger.log('설정 완료: 1시간마다 새 글을 확인합니다.');
}

function checkAndPublish() {
  var ss = SpreadsheetApp.openById(CONFIG.SHEET_ID);
  var address = String(ss.getSheetByName(CONFIG.SETTINGS_TAB).getRange('B1').getValue()).trim();
  if (address.indexOf('@blogger.com') < 0) {
    Logger.log('설정 탭 B1 칸에 Blogger 게시용 이메일 주소(...@blogger.com)를 넣어 주세요.');
    return;
  }
  var props = PropertiesService.getScriptProperties();
  var sent = JSON.parse(props.getProperty('sent') || '[]');
  var files = listReadyFiles_();
  var count = 0;
  files.forEach(function (f) {
    if (count >= CONFIG.MAX_PER_RUN || sent.indexOf(f.name) >= 0) return;
    var r = UrlFetchApp.fetch(f.download_url, { muteHttpExceptions: true });
    if (r.getResponseCode() !== 200) { Logger.log('글 파일 읽기 실패(' + r.getResponseCode() + '): ' + f.name); return; }
    var post = parsePost_(r.getContentText('UTF-8'));
    if (!post) { Logger.log('형식 오류로 건너뜀: ' + f.name); sent.push(f.name); return; }
    MailApp.sendEmail({ to: address, subject: post.title, htmlBody: post.html, name: 'blog-auto' });
    markRow_(ss, post.keyword, ['완료', post.title, '확인중', now_(), '이메일 발행']);
    sent.push(f.name);
    count++;
    Logger.log('발행 요청: ' + post.title);
  });
  props.setProperty('sent', JSON.stringify(sent.slice(-300)));
  Logger.log('확인 완료: 대기 글 ' + files.length + '개, 이번에 보낸 글 ' + count + '개');
  fillUrls_(ss);
  try { updateViews(); } catch (e) { Logger.log('조회수 갱신 실패: ' + e); }
}

function listReadyFiles_() {
  // raw.githubusercontent.com (GitHub API는 구글 서버에서 자주 막혀서 사용하지 않음)
  var base = 'https://raw.githubusercontent.com/' + CONFIG.REPO + '/' + CONFIG.BRANCH + '/posts/';
  var res = UrlFetchApp.fetch(base + 'ready_list.txt?t=' + Date.now(), { muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) { Logger.log('글 목록 읽기 실패: ' + res.getResponseCode()); return []; }
  return res.getContentText().split('\n')
    .map(function (s) { return s.trim(); })
    .filter(function (s) { return /\.html$/.test(s); })
    .sort()
    .map(function (n) { return { name: n, download_url: base + 'ready/' + encodeURIComponent(n) }; });
}

function parsePost_(text) {
  var m = text.match(/^\s*---\s*\n([\s\S]*?)\n---\s*\n([\s\S]*)$/);
  if (!m) return null;
  var meta = {};
  m[1].split('\n').forEach(function (line) {
    var i = line.indexOf(':');
    if (i > 0) meta[line.slice(0, i).trim().toLowerCase()] = line.slice(i + 1).trim();
  });
  if (!meta.title || m[2].length < 1000) return null;
  return { keyword: meta.keyword || '', title: meta.title, html: m[2].trim() };
}

function markRow_(ss, keyword, values) {
  var sh = ss.getSheetByName(CONFIG.SHEET_TAB);
  var data = sh.getRange(1, 1, Math.max(sh.getLastRow(), 1), 1).getValues();
  var norm = function (s) { return String(s).replace(/\s/g, '').toLowerCase(); };
  for (var r = 1; r < data.length; r++) {
    if (norm(data[r][0]) === norm(keyword)) {
      sh.getRange(r + 1, 3, 1, 5).setValues([values]);
      return;
    }
  }
  sh.appendRow([keyword, ''].concat(values));
}

function fillUrls_(ss) {
  var sh = ss.getSheetByName(CONFIG.SHEET_TAB);
  var last = sh.getLastRow();
  if (last < 2) return;
  var rows = sh.getRange(2, 4, last - 1, 2).getValues();
  if (!rows.some(function (r) { return r[1] === '확인중'; })) return;
  var res = UrlFetchApp.fetch(CONFIG.BLOG_FEED, { muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) return;
  var links = {};
  (JSON.parse(res.getContentText()).feed.entry || []).forEach(function (e) {
    var alt = (e.link || []).filter(function (l) { return l.rel === 'alternate'; })[0];
    if (alt) links[e.title.$t.trim()] = alt.href;
  });
  var byNorm = {};
  Object.keys(links).forEach(function (t) { byNorm[normTitle_(t)] = links[t]; });
  rows.forEach(function (r, i) {
    var url = byNorm[normTitle_(r[0])];
    if (r[1] === '확인중' && url) sh.getRange(i + 2, 5).setValue(url);
  });
}

function normTitle_(s) {
  return String(s).replace(/\s/g, '').toLowerCase();
}

/* ───────── 글별 조회수 (구글 애널리틱스) ───────── */

/**
 * 구글 애널리틱스에서 글마다 조회수를 가져와
 *  - '글목록' 탭 H~J칸(누적 조회수 / 최근 7일 / 갱신 시각)에 적고
 *  - '조회수' 탭에 블로그 전체 글을 조회수 순으로 적습니다.
 * checkAndPublish 가 1시간마다 함께 실행합니다. 직접 ▶ 실행해도 됩니다.
 */
function updateViews() {
  if (typeof AnalyticsData === 'undefined') {
    Logger.log('조회수: appsscript.json 에 애널리틱스 서비스가 아직 없습니다. 안내 문서의 3단계를 해 주세요.');
    return;
  }
  var ss = SpreadsheetApp.openById(CONFIG.SHEET_ID);
  var property = findProperty_(ss);
  if (!property) return;

  var total = viewsByPath_(property, '2015-08-14');
  var week = viewsByPath_(property, '7daysAgo');
  var stamp = now_();

  // 1) 글목록 탭: 글주소(E칸)로 찾아서 H~J칸에 적기
  var sh = ss.getSheetByName(CONFIG.SHEET_TAB);
  sh.getRange(1, 8, 1, 3).setValues([['조회수(누적)', '최근 7일', '조회수 갱신']]);
  var last = sh.getLastRow();
  if (last >= 2) {
    var urls = sh.getRange(2, 5, last - 1, 1).getValues();
    var out = urls.map(function (r) {
      var path = pathOf_(r[0]);
      if (!path) return ['', '', ''];
      return [total[path] || 0, week[path] || 0, stamp];
    });
    sh.getRange(2, 8, out.length, 3).setValues(out);
  }

  // 2) 조회수 탭: 블로그의 모든 글 (예전 글 포함)
  var posts = blogPosts_();
  var rows = posts.map(function (p) {
    var path = pathOf_(p.url);
    return [p.title, p.url, p.date, total[path] || 0, week[path] || 0];
  });
  rows.sort(function (a, b) { return b[3] - a[3] || b[4] - a[4]; });
  var vs = ss.getSheetByName(CONFIG.VIEWS_TAB) || ss.insertSheet(CONFIG.VIEWS_TAB);
  vs.clearContents();
  vs.getRange(1, 1, 1, 5).setValues([['제목', '글주소', '발행일', '조회수(누적)', '최근 7일']]);
  if (rows.length) vs.getRange(2, 1, rows.length, 5).setValues(rows);
  vs.getRange(rows.length + 3, 1).setValue('갱신: ' + stamp + ' (애널리틱스는 몇 시간 늦게 반영될 수 있어요)');
  Logger.log('조회수 갱신 완료: 글 ' + rows.length + '개');
}

/** 블로그와 연결된 애널리틱스 속성을 찾습니다. (설정 탭 B2에 숫자 속성 ID를 넣으면 그걸 씁니다) */
function findProperty_(ss) {
  var manual = String(ss.getSheetByName(CONFIG.SETTINGS_TAB).getRange('B2').getValue()).replace(/\D/g, '');
  if (manual) return 'properties/' + manual;
  var props = PropertiesService.getScriptProperties();
  var saved = props.getProperty('gaProperty');
  if (saved) return saved;
  var found = null, first = null;
  var page = null;
  do {
    var res = AnalyticsAdmin.AccountSummaries.list({ pageSize: 200, pageToken: page || undefined });
    (res.accountSummaries || []).forEach(function (a) {
      (a.propertySummaries || []).forEach(function (p) {
        if (found) return;
        if (!first) first = p.property;
        var streams = AnalyticsAdmin.Properties.DataStreams.list(p.property).dataStreams || [];
        streams.forEach(function (s) {
          if (s.webStreamData && String(s.webStreamData.defaultUri).indexOf(CONFIG.BLOG_HOST) >= 0) found = p.property;
        });
      });
    });
    page = res.nextPageToken;
  } while (page && !found);
  found = found || first;
  if (!found) {
    Logger.log('조회수: 이 구글 계정에 애널리틱스 속성이 없습니다. 안내 문서의 1단계를 해 주세요.');
    return null;
  }
  props.setProperty('gaProperty', found);
  Logger.log('애널리틱스 속성 연결: ' + found);
  return found;
}

/** { '/2026/12/2027.html': 123, ... } */
function viewsByPath_(property, startDate) {
  var map = {};
  var offset = 0;
  while (true) {
    var res = AnalyticsData.Properties.runReport({
      dateRanges: [{ startDate: startDate, endDate: 'today' }],
      dimensions: [{ name: 'pagePath' }],
      metrics: [{ name: 'screenPageViews' }],
      limit: 10000,
      offset: offset,
    }, property);
    var rows = res.rows || [];
    rows.forEach(function (r) {
      var path = pathOf_(r.dimensionValues[0].value);
      if (path) map[path] = (map[path] || 0) + Number(r.metricValues[0].value);
    });
    offset += rows.length;
    if (!rows.length || offset >= (res.rowCount || 0)) break;
  }
  return map;
}

/** 주소에서 '/2026/12/글.html' 부분만 (모바일 ?m=1 등은 무시) */
function pathOf_(url) {
  var m = String(url || '').match(/(\/\d{4}\/\d{2}\/[^?#\s]+\.html)/);
  return m ? m[1] : '';
}

function blogPosts_() {
  var res = UrlFetchApp.fetch(CONFIG.BLOG_FEED, { muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) return [];
  return (JSON.parse(res.getContentText()).feed.entry || []).map(function (e) {
    var alt = (e.link || []).filter(function (l) { return l.rel === 'alternate'; })[0];
    return { title: e.title.$t.trim(), url: alt ? alt.href : '', date: String(e.published.$t).slice(0, 10) };
  }).filter(function (p) { return p.url; });
}

function now_() {
  return Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyy-MM-dd HH:mm');
}
