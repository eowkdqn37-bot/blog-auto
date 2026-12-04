"""Keeps a copy of the keyword sheet in the repo so the daily Claude task can read it
without Google access, and adds keywords the task suggested.

  python -m blog_auto.sync import   # posts/new_keywords.txt → sheet (then deletes the file)
  python -m blog_auto.sync export   # sheet → posts/queue.csv
"""
import csv
import os
import sys

from . import queue

NEW_FILE = "posts/new_keywords.txt"
SNAPSHOT = "posts/queue.csv"


def import_new(q):
    if not os.path.exists(NEW_FILE):
        return
    known = {"".join(t.keyword.split()).lower() for t in q.all()}
    items = []
    for line in open(NEW_FILE, encoding="utf-8"):
        line = line.strip(" -•\t\n")
        if not line or line.startswith("#"):
            continue
        k, _, c = [s.strip() for s in line.partition("|")]
        key = "".join(k.split()).lower()
        if k and key not in known:
            items.append((k, c))
            known.add(key)
    q.add(items)
    os.remove(NEW_FILE)
    print(f"새 키워드 {len(items)}개를 시트에 추가했습니다.")


def export(q):
    os.makedirs(os.path.dirname(SNAPSHOT), exist_ok=True)
    with open(SNAPSHOT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(queue.HEADER)
        for t in q.all():
            w.writerow(t.extra[:7])
    print(f"{SNAPSHOT} 저장 완료")


def main():
    q = queue.get_queue()
    q.ensure_header()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "export"
    if cmd == "import":
        import_new(q)
    else:
        export(q)


if __name__ == "__main__":
    main()
