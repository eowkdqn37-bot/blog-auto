/**
 * 블로그 자동 발행 (구글 Apps Script)
 *
 * GitHub 저장소 posts/ready/ 에 새 글 파일이 올라오면, Blogger의 "이메일로 게시" 주소로
 * 보내 블로그에 발행하고, 키워드 시트에 결과를 적습니다. 구글 클라우드 설정이 필요 없습니다.
 * posts/shop/ 의 글(효도템 쇼핑 블로그)은 설정 탭 B3 칸의 주소로 보내고 '쇼핑글목록' 탭에 적습니다.
 *
 * 처음 한 번: 위쪽 함수 목록에서 setup 을 고르고 ▶ 실행 → 권한 허용.
 */
const CONFIG = {
  REPO: 'eowkdqn37-bot/blog-auto',
  BRANCH: 'main',
  SHEET_ID: '1-xIzCW3yp3bhF30rGm5Q00tUfYuh7LQEnWKnYxR3Axc',
  SHEET_TAB: '글목록',
  SETTINGS_TAB: '설정',
  BLOG_FEED: 'https://eowkdqn37.blogspot.com/feeds/posts/default?alt=json&max-results=50',
  // 한 번(1시간)에 1개만 보냄: 같은 순간에 여러 통을 보내면 글이 사라지거나 두 글이 같은 주소를 갖게 됨 (2026-12-12 쇼핑 공지 3개)
  MAX_PER_RUN: 1,
  SHOP_TAB: '쇼핑글목록',     // 쇼핑 블로그 글 기록 탭 (없으면 자동으로 만듦)
  SHOP_ADDRESS_CELL: 'B3',   // 설정 탭: 쇼핑 블로그의 "이메일로 게시" 주소
  SHOP_FEED: 'https://saenghwal-hyodo.blogspot.com/feeds/posts/default?alt=json&max-results=50',
  SHOP_MAX_PER_RUN: 1,
  RESEND: '다시보내기',       // 쇼핑글목록 E칸에 이 말을 적으면 그 글을 한 번 더 보냄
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
  var files = listReadyFiles_('ready_list.txt', 'ready/');
  var shopAddress = String(ss.getSheetByName(CONFIG.SETTINGS_TAB).getRange(CONFIG.SHOP_ADDRESS_CELL).getValue()).trim();
  var count = 0;
  files.forEach(function (f) {
    if (count >= CONFIG.MAX_PER_RUN || sent.indexOf(f.key) >= 0) return;
    var post = fetchPost_(f);
    if (post === false) return;
    if (!post) { sent.push(f.key); return; }
    MailApp.sendEmail({ to: address, subject: post.title, htmlBody: post.html, name: 'blog-auto' });
    // 보낸 직후 바로 기록: 뒤에서 오류가 나도 같은 글을 두 번 보내지 않도록
    sent.push(f.key);
    props.setProperty('sent', JSON.stringify(sent.slice(-300)));
    markRow_(ss, post.keyword, ['완료', post.title, '확인중', now_(), '이메일 발행']);
    count++;
    Logger.log('발행 요청: ' + post.title);
  });
  props.setProperty('sent', JSON.stringify(sent.slice(-300)));
  if (shopAddress.indexOf('@blogger.com') >= 0) count += publishShop_(ss, shopAddress);
  Logger.log('확인 완료: 대기 글 ' + files.length + '개, 이번에 보낸 글 ' + count + '개');
  fillUrls_(ss);
  fillShopUrls_(ss);
  syncShopQueue_(ss);
}

// 쇼핑 키워드 목록(posts/shop_queue.csv)을 시트 '쇼핑키워드' 탭에 그대로 옮깁니다 (휴대폰에서 보기용, 매시간 갱신)
function syncShopQueue_(ss) {
  var url = 'https://raw.githubusercontent.com/' + CONFIG.REPO + '/' + CONFIG.BRANCH + '/posts/shop_queue.csv?t=' + Date.now();
  var res = UrlFetchApp.fetch(url, { muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) return;
  var rows = Utilities.parseCsv(res.getContentText('UTF-8').replace(/\r/g, ''))
    .filter(function (r) { return r.join('').trim() !== ''; });
  if (rows.length < 2) return;
  var width = rows[0].length;
  rows = rows.map(function (r) { r = r.slice(0, width); while (r.length < width) r.push(''); return r; });
  var sh = ss.getSheetByName('쇼핑키워드') || ss.insertSheet('쇼핑키워드');
  sh.getRange(1, 1, Math.max(sh.getLastRow(), rows.length), width).clearContent();
  sh.getRange(1, 1, rows.length, width).setValues(rows);
}

function fetchPost_(f) {
  var r = UrlFetchApp.fetch(f.download_url, { muteHttpExceptions: true });
  if (r.getResponseCode() !== 200) { Logger.log('글 파일 읽기 실패(' + r.getResponseCode() + '): ' + f.name); return false; }
  var post = parsePost_(r.getContentText('UTF-8'));
  if (!post) Logger.log('형식 오류로 건너뜀: ' + f.name);
  return post;
}

// 쇼핑 블로그: 보낸 기록은 '쇼핑글목록' 탭 하나로만 관리 (두 예약 작업이 같은 글을 두 번 보내지 않도록)
// 탭 칸: 키워드 | 제목 | 보낸 시각 | 파일 | 글주소(확인중 → 블로그 주소, '다시보내기'면 한 번 더 보냄)
function publishShop_(ss, shopAddress) {
  var sh = shopSheet_(ss);
  var rows = sh.getLastRow() > 1 ? sh.getRange(2, 1, sh.getLastRow() - 1, 5).getValues() : [];
  var done = {}, resendRow = {};
  rows.forEach(function (r, i) {
    var name = String(r[3]).trim();
    if (!name) return;
    if (String(r[4]).trim() === CONFIG.RESEND) { if (!done[name]) resendRow[name] = i + 2; }
    else { done[name] = true; delete resendRow[name]; }
  });
  var files = listReadyFiles_('shop_list.txt', 'shop/');
  var count = 0;
  files.forEach(function (f) {
    if (count >= CONFIG.SHOP_MAX_PER_RUN || done[f.name]) return;
    var post = fetchPost_(f);
    if (!post) return;
    MailApp.sendEmail({ to: shopAddress, subject: post.title, htmlBody: post.html, name: 'blog-auto' });
    var row = [post.keyword, post.title, now_(), f.name, '확인중'];
    if (resendRow[f.name]) sh.getRange(resendRow[f.name], 1, 1, 5).setValues([row]);
    else sh.appendRow(row);
    done[f.name] = true;
    count++;
    Logger.log('쇼핑 블로그 발행 요청: ' + post.title);
  });
  Logger.log('쇼핑 글 확인: 목록 ' + files.length + '개, 이번에 보낸 글 ' + count + '개');
  return count;
}

function fillShopUrls_(ss) {
  var sh = ss.getSheetByName(CONFIG.SHOP_TAB);
  if (!sh || sh.getLastRow() < 2) return;
  var rows = sh.getRange(2, 2, sh.getLastRow() - 1, 4).getValues();
  if (!rows.some(function (r) { return r[3] === '확인중'; })) return;
  var res = UrlFetchApp.fetch(CONFIG.SHOP_FEED + '&t=' + Date.now(), { muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) return;
  var links = {};
  (JSON.parse(res.getContentText()).feed.entry || []).forEach(function (e) {
    var alt = (e.link || []).filter(function (l) { return l.rel === 'alternate'; })[0];
    // 피드는 최신순: 제목이 같으면 가장 최근 글의 주소를 씀
    if (alt && !links[e.title.$t.trim()]) links[e.title.$t.trim()] = alt.href;
  });
  rows.forEach(function (r, i) {
    if (r[3] === '확인중' && links[String(r[0]).trim()]) sh.getRange(i + 2, 5).setValue(links[String(r[0]).trim()]);
  });
}

function listReadyFiles_(listFile, folder) {
  // raw.githubusercontent.com (GitHub API는 구글 서버에서 자주 막혀서 사용하지 않음)
  var base = 'https://raw.githubusercontent.com/' + CONFIG.REPO + '/' + CONFIG.BRANCH + '/posts/';
  var res = UrlFetchApp.fetch(base + listFile + '?t=' + Date.now(), { muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) { Logger.log('글 목록 읽기 실패(' + listFile + '): ' + res.getResponseCode()); return []; }
  return res.getContentText().split('\n')
    .map(function (s) { return s.trim(); })
    .filter(function (s) { return /\.html$/.test(s); })
    .sort()
    .map(function (n) {
      // 기존 글은 예전처럼 파일 이름만으로 기록 (이미 보낸 글을 다시 보내지 않도록)
      return { name: n, key: folder === 'ready/' ? n : folder + n, download_url: base + folder + encodeURIComponent(n) };
    });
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
    // 피드는 최신순: 제목이 같으면 가장 최근 글의 주소를 씀
    if (alt && !links[e.title.$t.trim()]) links[e.title.$t.trim()] = alt.href;
  });
  rows.forEach(function (r, i) {
    if (r[1] === '확인중' && links[String(r[0]).trim()]) sh.getRange(i + 2, 5).setValue(links[String(r[0]).trim()]);
  });
}

function shopSheet_(ss) {
  var sh = ss.getSheetByName(CONFIG.SHOP_TAB);
  if (!sh) {
    sh = ss.insertSheet(CONFIG.SHOP_TAB);
    sh.appendRow(['키워드', '제목', '보낸 시각', '파일', '글주소']);
  }
  return sh;
}

function now_() {
  return Utilities.formatDate(new Date(), 'Asia/Seoul', 'yyyy-MM-dd HH:mm');
}
