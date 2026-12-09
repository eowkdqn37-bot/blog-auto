import os
import shutil
import tempfile

import pytest

from blog_auto import config, post_file, publish_ready, queue


def make(title="2027년 기초연금 수급자격과 신청방법", keyword="2027년 기초연금 선정기준액과 수급자격", n=2600):
    body = "".join(f"<h2>소제목{i}</h2><p>내용</p>" for i in range(5))
    body += "<table><tr><td>a</td></tr></table><p>" + "가" * n + "</p>"
    body += '<h2>자주 묻는 질문</h2><p>Q</p><h2>참고한 공식 자료</h2><ul><li><a href="https://www.bokjiro.go.kr">복지로</a></li></ul>'
    body += "<p><em>이 글은 2026년 12월 08일 기준 공개 자료를 바탕으로 작성했습니다.</em></p>"
    return f"---\nkeyword: {keyword}\ntitle: {title}\nlabels: 연금, 정부지원금\n---\n{body}"


def test_parse_and_check_ok():
    p = post_file.parse(make())
    assert p.labels == ["연금", "정부지원금"]
    assert post_file.problems(p) == []


def test_check_catches_short_and_script():
    p = post_file.parse(make(n=10).replace("<p>Q</p>", "<script>x</script>"))
    errs = " ".join(post_file.problems(p))
    assert "짧습니다" in errs and "태그" in errs


def test_check_catches_boilerplate():
    p = post_file.parse(make(title="2027년 기초연금 총정리").replace("<p>Q</p>", "<p>안녕하세요, 이웃 여러분</p>"))
    errs = " ".join(post_file.problems(p))
    assert "총정리" in errs and "이웃 여러분" in errs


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


def test_images_card_and_insert(tmp_path, monkeypatch):
    from blog_auto import images
    monkeypatch.chdir(tmp_path)
    os.makedirs("posts/ready")
    text = make().replace("labels: 연금, 정부지원금", "labels: 연금\nimage_query: elderly couple")
    text = text.replace("<table><tr><td>a</td></tr></table>",
                        "<table><thead><tr><th>구분</th><th>금액</th></tr></thead><tbody>"
                        "<tr><td>단독가구</td><td>349,700원</td></tr><tr><td>부부가구</td><td>559,520원</td></tr></tbody></table>")
    open("posts/ready/a.html", "w", encoding="utf-8").write(text)
    monkeypatch.setattr(images, "find_photo", lambda q: None)
    assert images.process("posts/ready/a.html")
    out = open("posts/ready/a.html", encoding="utf-8").read()
    assert "images: card" in out and os.path.exists("posts/images/a/summary.png")
    assert out.count("<img") == 1 and "단독가구 349,700원" in out
    assert post_file.problems(post_file.parse(out)) == []
    assert not images.process("posts/ready/a.html")  # 두 번 넣지 않음
