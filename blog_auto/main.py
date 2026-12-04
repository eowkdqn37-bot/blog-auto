"""Entry point: pick waiting keywords, write posts, publish them to Blogger."""
import argparse
import datetime as dt
import sys
import traceback

from . import config, google_api, queue, writer

KST = dt.timezone(dt.timedelta(hours=9))


def _norm(s: str) -> str:
    return "".join(s.split()).lower()


def refill(q, topics):
    waiting = [t for t in topics if t.status == queue.WAITING]
    if len(waiting) >= config.MIN_QUEUE:
        return
    print(f"대기 키워드가 {len(waiting)}개뿐이라 새 키워드를 추가합니다.")
    existing = [t.keyword for t in topics]
    try:
        existing += google_api.list_post_titles(200)
    except Exception as e:  # titles only help avoid overlap
        print("기존 글 목록을 못 불러왔습니다:", e)
    known = {_norm(e) for e in existing}
    new = [(k, c) for k, c in writer.suggest_keywords(existing) if _norm(k) not in known]
    q.add(new)
    print(f"새 키워드 {len(new)}개 추가:", ", ".join(k for k, _ in new))


def run(count: int, dry_run: bool) -> int:
    q = queue.get_queue()
    q.ensure_header()
    topics = q.all()
    if not dry_run:
        refill(q, topics)
        topics = q.all()
    waiting = [t for t in topics if t.status == queue.WAITING][:count]
    if not waiting:
        print("발행할 '대기' 키워드가 없습니다.")
        return 0

    titles = [] if dry_run else google_api.list_post_titles()
    titles += [t.extra[3] for t in topics if t.extra[3]]  # titles already recorded in the queue
    failures = 0
    for t in waiting:
        print(f"▶ 작성 중: {t.keyword}")
        try:
            post = writer.write_post(t.keyword, t.category, titles)
            if _norm(post["title"]) in {_norm(x) for x in titles}:
                raise writer.WriteError(f"같은 제목의 글이 이미 있습니다: {post['title']}")
            if dry_run:
                path = f"out/{t.row}.html"
                import os
                os.makedirs("out", exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(f"<h1>{post['title']}</h1>\n{post['html']}")
                print(f"  (연습 모드) 저장만 했습니다: {path}")
                continue
            draft = config.PUBLISH_MODE == "draft"
            res = google_api.insert_post(post["title"], post["html"], post["labels"], draft)
            url = res.get("url", "") or "(임시저장)"
            q.mark(t, queue.DONE, post["title"], url, dt.datetime.now(KST).strftime("%Y-%m-%d %H:%M"),
                   "임시저장" if draft else "")
            titles.insert(0, post["title"])
            print(f"  ✓ {'임시저장' if draft else '발행'} 완료: {post['title']} {url}")
        except Exception as e:
            failures += 1
            traceback.print_exc()
            if not dry_run:
                q.mark(t, queue.FAILED, memo=str(e))
    return 1 if failures and failures == len(waiting) else 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--count", type=int, default=config.POSTS_PER_RUN)
    p.add_argument("--dry-run", action="store_true", help="글만 만들고 블로그에는 올리지 않음")
    a = p.parse_args()
    sys.exit(run(a.count, a.dry_run))


if __name__ == "__main__":
    main()
