"""Keyword queue stored in a Google Sheet (preferred) or topics.csv.

Columns: 키워드 | 카테고리 | 상태 | 제목 | 글주소 | 발행일 | 메모
상태: 대기(waiting) → 완료(done) / 실패(failed). Anything else (e.g. 보류) is skipped.
"""
import csv
import os
from dataclasses import dataclass, field

from . import config, google_api

HEADER = ["키워드", "카테고리", "상태", "제목", "글주소", "발행일", "메모"]
WAITING, DONE, FAILED = "대기", "완료", "실패"


@dataclass
class Topic:
    row: int  # 1-based sheet row (header is row 1)
    keyword: str
    category: str = ""
    status: str = WAITING
    extra: list = field(default_factory=list)


def _pad(r, n=len(HEADER)):
    return (list(r) + [""] * n)[:n]


class SheetQueue:
    def _rows(self):
        return [_pad(r) for r in google_api.sheet_get(f"{config.SHEET_TAB}!A1:G2000")]

    def ensure_header(self):
        rows = google_api.sheet_get(f"{config.SHEET_TAB}!A1:G1")
        if not rows or not rows[0] or rows[0][0] != HEADER[0]:
            google_api.sheet_update(f"{config.SHEET_TAB}!A1:G1", [HEADER])

    def all(self) -> list[Topic]:
        out = []
        for i, r in enumerate(self._rows()[1:], start=2):
            if r[0].strip():
                out.append(Topic(i, r[0].strip(), r[1].strip(), r[2].strip() or WAITING, r))
        return out

    def mark(self, t: Topic, status: str, title="", url="", date="", memo=""):
        google_api.sheet_update(f"{config.SHEET_TAB}!C{t.row}:G{t.row}",
                                [[status, title, url, date, memo[:300]]])

    def add(self, items: list[tuple[str, str]]):
        if items:
            google_api.sheet_append(f"{config.SHEET_TAB}!A:G",
                                    [[k, c, WAITING, "", "", "", "자동 추가"] for k, c in items])


class CsvQueue:
    def __init__(self, path=None):
        self.path = path or config.TOPICS_CSV

    def _read(self):
        if not os.path.exists(self.path):
            return [HEADER]
        with open(self.path, encoding="utf-8-sig", newline="") as f:
            rows = [_pad(r) for r in csv.reader(f)]
        return rows or [HEADER]

    def _write(self, rows):
        with open(self.path, "w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows)

    def ensure_header(self):
        rows = self._read()
        if rows[0][0] != HEADER[0]:
            self._write([HEADER] + rows)

    def all(self) -> list[Topic]:
        rows = self._read()
        return [Topic(i, r[0].strip(), r[1].strip(), r[2].strip() or WAITING, r)
                for i, r in enumerate(rows[1:], start=2) if r[0].strip()]

    def mark(self, t: Topic, status: str, title="", url="", date="", memo=""):
        rows = self._read()
        r = rows[t.row - 1]
        r[2:7] = [status, title, url, date, memo[:300]]
        self._write(rows)

    def add(self, items):
        rows = self._read()
        rows += [[k, c, WAITING, "", "", "", "자동 추가"] for k, c in items]
        self._write(rows)


def get_queue():
    return SheetQueue() if config.SHEET_ID else CsvQueue()
