import os

import pytest
from PIL import Image

from blog_auto import images, style


def table(head, rows):
    tr = lambda tag, cells: "<tr>" + "".join(f"<{tag}>{c}</{tag}>" for c in cells) + "</tr>"
    return "<table>" + tr("th", head) + "".join(tr("td", r) for r in rows) + "</table>"


LONG = "허가 정보는 상세 그림에서 따로 봐야 하고 섬 지역은 배송이 안 된다는 안내가 있어서 아주 긴 칸"
FIRST = table(["제품", "낼 돈", "장점"],
              [["가나 100매", "14,900원, 무료배송", LONG], ["다라 50매", "15,000원", "중형"],
               ["마바 40매", "3만 3천 원대", "낱개"], ["사아 8매", "33,000원", "국산"],
               ["자차 5매", "34,000원", "국산"], ["카타 1매", "35,000원", "국산"]])
UNIT = table(["제품", "계산", "1장당"],
             [["다라 50매", "15,000원 ÷ 50", "300원"], ["가나 100매", "14,900원 ÷ 100", "약 149원"],
              ["사아 8매", "3,000원 ÷ 8", "375원"]])


@pytest.mark.parametrize("text,value", [
    ("14,900원, 무료배송", 14900), ("약 1만 3천 원대", 13000), ("약 3만 원대", 30000),
    ("약 8.3원", 8.3), ("약 21만~25만 원대", 250000), ("표시 없음", None)])
def test_won(text, value):
    assert images.won(text) == value


def test_unit_table_is_used_cheapest_first():
    head, rows, must = images.shop_table(FIRST + UNIT)
    assert head[-1] == "1장당" and must == 0
    assert [r[0] for r in rows] == ["가나 100매", "다라 50매", "사아 8매"]


def test_cheapest_row_is_kept_even_when_long():
    head, rows, must = images.shop_table(FIRST)
    assert must == 0
    _, kept = images.summary_card("제목", head, rows, "", "2026.12.30", must=must)
    assert len(kept) == 4 and kept[0][0] == "가나 100매"


@pytest.fixture
def shop(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    os.makedirs("posts/shop")
    os.makedirs("posts/images")
    path = "posts/shop/2099-01-01-mask.html"
    body = FIRST + "".join(f"<h2>소제목{i}</h2><p>내용</p>" for i in range(5))
    open(path, "w", encoding="utf-8").write(
        f"---\nkeyword: 마스크\ntitle: 마스크 비교\nlabels: 생활 생필품\nimage_query: face mask\nimage_alt: 마스크\n---\n{body}")
    photos = [{"id": f"t:{i}", "alt": "", "credit": f"사진: 작가{i}", "image": Image.new("RGB", (900, 600))}
              for i in (1, 2)]
    monkeypatch.setattr(images, "find_photos", lambda q, limit=3: photos)
    return path


def test_photo_only_after_choice(shop):
    images.main(["--shop"])
    style.main(["--shop"])
    text = open(shop, encoding="utf-8").read()
    assert "images: card\n" in text and "summary.png" in text and "photo.jpg" not in text
    cand = "posts/images/2099-01-01-mask/candidates"
    assert os.path.exists(f"{cand}/2.jpg")
    images.main(["--shop"])  # 고르기 전에는 다시 실행해도 그대로
    assert open(shop, encoding="utf-8").read() == text

    open(shop, "w", encoding="utf-8").write(text.replace("---\n", "---\nphoto: 2\n", 1))
    images.main(["--shop"])
    text = open(shop, encoding="utf-8").read()
    assert text.count("photo.jpg") == 1 and "사진: 작가2" in text and "images: card+photo" in text
    assert not os.path.exists(cand)
    assert open(images.USED_FILE).read() == "t:2\n"


def test_old_candidates_are_removed(shop):
    os.makedirs("posts/images/2020-01-01-old/candidates")
    images.main(["--shop"])
    assert not os.path.exists("posts/images/2020-01-01-old/candidates")
    assert os.path.exists("posts/images/2099-01-01-mask/candidates")
