import os
import shutil
import tempfile

import pytest

from blog_auto import config, post_file, publish_ready, queue


def make(title="2027년 기초연금 수급자격과 신청방법", keyword="2027년 기초연금 선정기준액과 수급자격", n=2600):
    body = "".join(f"<h2>소제목{i}</h2><p>내용</p>" for i in range(5))
    body += "<table><tr><td>a</td></tr></table><p>" + "가" * n + "</p>"
    body += '<h2>자주 묻는 질문</h2>' + '<h3>Q</h3><p>A</p>' * 4 + '<h2>참고한 공식 자료</h2><ul><li><a href="https://www.bokjiro.go.kr">복지로</a></li></ul>'
    body += "<p><em>이 글은 2026년 12월 08일 기준 공개 자료를 바탕으로 작성했습니다.</em></p>"
    return f"---\nkeyword: {keyword}\ntitle: {title}\nlabels: 연금, 정부지원금\n---\n{body}"


def test_parse_and_check_ok():
    p = post_file.parse(make())
    assert p.labels == ["연금", "정부지원금"]
    assert post_file.problems(p) == []


def test_check_catches_short_and_script():
    p = post_file.parse(make(n=10).replace("<p>A</p>", "<script>x</script>"))
    errs = " ".join(post_file.problems(p))
    assert "짧습니다" in errs and "태그" in errs


def test_check_catches_boilerplate():
    p = post_file.parse(make(title="2027년 기초연금 총정리").replace("<p>A</p>", "<p>안녕하세요, 이웃 여러분</p>"))
    errs = " ".join(post_file.problems(p))
    assert "총정리" in errs and "이웃 여러분" in errs


def test_check_catches_fake_review():
    p = post_file.parse(make().replace("<p>A</p>", "<p>제가 써보니 좋았어요. 내돈내산입니다.</p>", 1))
    errs = " ".join(post_file.problems(p, shop=True))
    assert "거짓 후기" in errs


@pytest.fixture
def work(monkeypatch):
    d = tempfile.mkdtemp()
    shutil.copy("topics.csv", os.path.join(d, "topics.csv"))
    os.makedirs(os.path.join(d, "posts/ready"))
    cwd = os.getcwd()
    os.chdir(d)
    monkeypatch.setattr(config, "TOPICS_CSV", "topics.csv")
    monkeypatch.setattr(config, "SHEET_ID", "")
    yield d
    os.chdir(cwd)
    shutil.rmtree(d)


def test_publish_ready(work, monkeypatch):
    published = []
    monkeypatch.setattr(publish_ready.google_api, "list_post_titles", lambda *a: ["기존 글"])
    monkeypatch.setattr(publish_ready.google_api, "insert_post",
                        lambda t, h, l, d: published.append(t) or {"url": "https://x/1"})
    open("posts/ready/a.html", "w").write(make())
    open("posts/ready/b.html", "w").write(make(keyword="새 키워드"))  # same title → rejected
    assert publish_ready.run() == 1
    assert published == ["2027년 기초연금 수급자격과 신청방법"]
    assert os.path.exists("posts/published/a.html") and os.path.exists("posts/failed/b.html")
    topics = {t.keyword: t for t in queue.CsvQueue().all()}
    assert topics["2027년 기초연금 선정기준액과 수급자격"].status == queue.DONE
    assert topics["2027년 기초연금 선정기준액과 수급자격"].extra[4] == "https://x/1"
    assert topics["새 키워드"].status == queue.FAILED


def test_sync_import_export(work):
    from blog_auto import sync
    q = queue.CsvQueue()
    open("posts/new_keywords.txt", "w").write("# 메모\n새 지원금 | 정부지원금\n에너지바우처 신청 자격과 금액 | 정부지원금\n")
    sync.import_new(q)
    names = [t.keyword for t in q.all()]
    assert names.count("새 지원금") == 1 and names.count("에너지바우처 신청 자격과 금액") == 1
    assert not os.path.exists("posts/new_keywords.txt")
    sync.export(q)
    assert "새 지원금" in open("posts/queue.csv", encoding="utf-8").read()


def test_shop_rules():
    base = make(title="부모님 안마의자 추천, 가격대별 3종 비교").replace("<p>내용</p>", "<p>비교</p>", 1)
    assert post_file.problems(post_file.parse(base), shop=True) == []
    linked = base.replace("<p>A</p>", '<p><a href="https://link.coupang.com/a/abc">보기</a></p>', 1)
    errs = " ".join(post_file.problems(post_file.parse(linked), shop=True))
    assert "수수료 안내" in errs
    ok = linked.replace("---\n<h2>", "---\n<p>이 포스팅은 " + post_file.DISCLOSURE + ".</p><h2>", 1)
    assert post_file.problems(post_file.parse(ok), shop=True) == []
    hype = base.replace("<p>A</p>", "<p>무릎 통증 완치</p>", 1)
    assert "완치" in " ".join(post_file.problems(post_file.parse(hype), shop=True))


def test_table_head_with_thead():
    from blog_auto import style
    rows = "<tr><td>1</td><td>2</td></tr>"
    plain = style.table_to_html(f"<table><tr><th>가</th><th>나</th></tr>{rows}</table>")
    wrapped = style.table_to_html(f"<table><thead><tr><th>가</th><th>나</th></tr></thead><tbody>{rows}</tbody></table>")
    assert wrapped == plain
    assert wrapped.count("<tr") == 2 and wrapped.count("<th ") == 2
