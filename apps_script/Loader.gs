// 블로그 자동 발행 (짧은 버전) — 최신 발행 코드를 GitHub에서 불러와 실행해요.
// 앞으로 기능이 바뀌어도 이 코드를 다시 붙여넣을 필요가 없어요.
var CODE_URL = 'https://raw.githubusercontent.com/eowkdqn37-bot/blog-auto/main/apps_script/Code.gs';

function real_() {
  var src = UrlFetchApp.fetch(CODE_URL + '?t=' + Date.now()).getContentText();
  return new Function(src + '\nreturn {setup: setup, checkAndPublish: checkAndPublish,' +
    ' updateViews: (typeof updateViews === "function" ? updateViews : function () {})};')();
}
function setup() { real_().setup(); }
function checkAndPublish() { real_().checkAndPublish(); }
function updateViews() { real_().updateViews(); }

// 권한 안내용 (실행되지 않아요): 시트·메일·예약·저장 권한을 처음에 한 번에 받기 위해 있어요.
function permissions_() {
  SpreadsheetApp.openById('x'); MailApp.sendEmail('x', 'x', 'x');
  ScriptApp.getProjectTriggers(); PropertiesService.getScriptProperties(); UrlFetchApp.fetch('x');
}
