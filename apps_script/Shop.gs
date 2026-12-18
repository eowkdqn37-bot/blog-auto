// 쇼핑 블로그(생필품과 효도템 연구소) 발행 — 기존 코드는 그대로 두고 이 파일만 추가하면 돼요.
// GitHub의 최신 발행 코드를 불러와 posts/shop/ 글만 설정 탭 B3 주소로 보냅니다.
var SHOP_CODE_URL = 'https://raw.githubusercontent.com/eowkdqn37-bot/blog-auto/main/apps_script/Code.gs';

function shopSetup() {
  ScriptApp.getProjectTriggers().forEach(function (t) {
    if (t.getHandlerFunction() === 'shopPublish') ScriptApp.deleteTrigger(t);
  });
  ScriptApp.newTrigger('shopPublish').timeBased().everyHours(1).create();
  shopPublish();
  Logger.log('쇼핑 블로그 설정 완료: 1시간마다 새 쇼핑 글을 확인합니다.');
}

function shopPublish() {
  var src = UrlFetchApp.fetch(SHOP_CODE_URL + '?t=' + Date.now()).getContentText();
  var prefix = 'var PropertiesService = { getScriptProperties: function () { var p = RealProps.getScriptProperties();' +
    ' return { getProperty: function (k) { return p.getProperty("shop_" + k); },' +
    ' setProperty: function (k, v) { return p.setProperty("shop_" + k, v); } }; } };\n';
  var suffix = '\nvar onlyShop_ = listReadyFiles_;' +
    ' listReadyFiles_ = function (l, f) { return f === "shop/" ? onlyShop_(l, f) : []; };' +
    ' fillUrls_ = function () {}; checkAndPublish();';
  new Function('RealProps', prefix + src + suffix)(PropertiesService);
}

// 권한 안내용 (실행되지 않아요)
function shopPermissions_() {
  SpreadsheetApp.openById('x'); MailApp.sendEmail('x', 'x', 'x');
  ScriptApp.getProjectTriggers(); PropertiesService.getScriptProperties(); UrlFetchApp.fetch('x');
}
