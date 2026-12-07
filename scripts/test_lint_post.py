import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import lint_post  # noqa: E402

FM = "---\nweek: 6\nchapters: [5]\nnickname: 하늘\n---\n"


def test_every_toc_file_is_valid():
    files = sorted(lint_post.TOC_DIR.glob("ch*.json"))
    assert files
    for f in files:
        toc = json.loads(f.read_text(encoding="utf-8"))
        assert f.name == f"ch{toc['chapter']:02d}.json"
        for it in toc["items"]:
            assert it["id"] and it["title"] and it["keywords"]


def test_missing_items_by_keyword():
    toc = {"items": [{"id": "1", "title": "A", "keywords": ["union all"]},
                     {"id": "2", "title": "B", "keywords": ["exists", "세미 조인"]}]}
    assert lint_post.missing_items("UNION ALL 사용", toc) == ["2 B"]


def test_chapter_without_toc_is_reported_not_failed():
    r = lint_post.lint("---\nweek: 9\nchapters: [99]\nnickname: x\n---\n본문\n")
    assert r["no_toc"] == [99] and r["missing"] == {}


def test_empty_heading_and_subheading():
    text = FM + "# 5장\n## 5.1\n본문\n### 빈 절\n\n### 다음 절\n내용\n#### 끝\n"
    r = lint_post.lint(text)
    assert [t for _, t in r["empty"]] == ["### 빈 절", "#### 끝"]


def test_comment_only_section_is_empty():
    r = lint_post.lint(FM + "## 페이징\n<!-- 나중에 -->\n## 다음\n내용\n")
    assert [t for _, t in r["empty"]] == ["## 페이징"]


def test_wip_unsure_broken_outside_code_only():
    text = FM + "TODO.\nHASH GROUP BY(잘 모름)\n##3-2. 제목\n```sql\n-- TODO 잘 모름\n#not heading\n```\n"
    r = lint_post.lint(text)
    assert [no for no, _ in r["wip"]] == [6]
    assert [no for no, _ in r["unsure"]] == [7]
    assert [no for no, _ in r["broken"]] == [8]


def test_line_numbers_count_front_matter():
    r = lint_post.lint(FM + "\nTODO\n")
    assert r["wip"][0][0] == 7


@pytest.mark.parametrize("plan, expected", [
    ("| Id  | Operation          | Name |", True),
    ("select * from table(dbms_xplan.display_cursor);", True),
    ("실행계획은 생략", False),
])
def test_plan_detection(plan, expected):
    assert lint_post.lint(FM + plan + "\n")["has_plan"] is expected


def test_render_marks_and_is_friendly():
    body = lint_post.render([("posts/week06/a.md", lint_post.lint(FM + "본문 | Id | Operation\n"))])
    assert body.startswith(lint_post.MARKER)
    assert "머지를 막지 않아요" in body
    assert "TODO" not in body


def test_render_ok_when_nothing_found():
    clean = {"missing": {}, "no_toc": [], "empty": [], "broken": [], "wip": [], "unsure": [], "has_plan": True}
    assert "특이사항이 없어요" in lint_post.render([("p.md", clean)])


def test_quoted_lines_cannot_escape_code_span():
    body = lint_post.render([("p.md", lint_post.lint(FM + "TODO `x` @someone\n"))])
    line = next(l for l in body.splitlines() if "작성 중" in l)
    assert line.count("`") == 2
