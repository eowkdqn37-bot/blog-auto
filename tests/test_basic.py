import os
import shutil
import tempfile

import pytest

from blog_auto import config, main, queue, writer


def sample(body_len=2000):
    body = "<h2>소제목</h2><p>" + "가" * body_len + "</p><script>x</script>"
    return (f"<title>2027년 기초연금 총정리</title>\n<labels>연금, 정부지원금</labels>\n"
            f"<description>요약</description>\n<body>{body}</body>")


def test_parse_post_ok():
    p = writer.parse_post(sample())
    assert p["title"] == "2027년 기초연금 총정리"
    assert p["labels"] == ["연금", "정부지원금"]
    assert "<script" not in p["html"]


def test_parse_post_too_short():
    with pytest.raises(writer.WriteError):
        writer.parse_post(sample(100))


@pytest.fixture
def csvq(monkeypatch):
    d = tempfile.mkdtemp()
    path = os.path.join(d, "t.csv")
    shutil.copy("topics.csv", path)
    monkeypatch.setattr(config, "TOPICS_CSV", path)
    monkeypatch.setattr(config, "SHEET_ID", "")
    yield path
    shutil.rmtree(d)


def test_run_publishes_and_marks(csvq, monkeypatch):
    published = []
    monkeypatch.setattr(main.google_api, "list_post_titles", lambda *a: ["기존 글"])
    monkeypatch.setattr(main.google_api, "insert_post",
                        lambda t, h, l, d: published.append(t) or {"url": "https://x/1"})
    monkeypatch.setattr(main.writer, "write_post", lambda k, c, ex: writer.parse_post(sample()))
    monkeypatch.setattr(main.writer, "suggest_keywords", lambda ex: [])
    assert main.run(1, dry_run=False) == 0
    assert published == ["2027년 기초연금 총정리"]
    t = queue.CsvQueue(csvq).all()[0]
    assert t.status == queue.DONE and t.extra[4] == "https://x/1"
    # same title again → duplicate guard marks it failed, nothing published
    assert main.run(1, dry_run=False) == 1
    assert len(published) == 1
    assert queue.CsvQueue(csvq).all()[1].status == queue.FAILED


def test_refill_when_queue_low(csvq, monkeypatch):
    q = queue.CsvQueue(csvq)
    rows = q._read()
    for r in rows[1:]:
        r[2] = queue.DONE
    q._write(rows)
    monkeypatch.setattr(main.google_api, "list_post_titles", lambda *a: [])
    monkeypatch.setattr(main.writer, "suggest_keywords", lambda ex: [("새 키워드", "연금"), ("기존 글", "x")])
    main.refill(q, q.all())
    assert [t.keyword for t in q.all() if t.status == queue.WAITING] == ["새 키워드", "기존 글"]
