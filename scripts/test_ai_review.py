import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ai_review  # noqa: E402

POST = "---\nweek: 6\nchapters: [5]\nnickname: 하늘\n---\n\n# 5장\nHASH GROUP BY(잘 모름)\n\nUNION ALL 사용\n"


def test_prompt_has_numbered_post_toc_and_examples():
    p = ai_review.build_prompt("posts/week06/a.md", POST, ["왜 그럴까요?"], ["5.4도 정리해 주세요"])
    assert "   8| HASH GROUP BY(잘 모름)" in p
    assert "5.4.4 분석함수에서의 Top N 소트" in p
    assert "- 왜 그럴까요?" in p and "- 5.4도 정리해 주세요" in p
    assert "<post>" in p and "</post>" in p


def test_prompt_tells_model_not_to_repeat_lint_results():
    p = ai_review.build_prompt("posts/week06/a.md", POST, [], [])
    assert "실행계획 없음" in p and "빠진 항목" in p


def test_valid_comments_filters_bad_lines_and_dupes():
    comments = [
        {"line": 3, "kind": "why", "body": "front matter"},      # front matter
        {"line": 9, "kind": "why", "body": "빈 줄"},              # 빈 줄
        {"line": 99, "kind": "why", "body": "범위 밖"},
        {"line": 8, "kind": "unsure", "body": "힌트"},
        {"line": 8, "kind": "why", "body": "같은 줄"},
        {"line": 10, "kind": "connect", "body": "  "},           # 빈 본문
        {"line": "10", "kind": "why", "body": "문자열 줄"},
    ]
    assert [c["body"] for c in ai_review.valid_comments(comments, POST)] == ["힌트"]


def test_valid_comments_caps_count():
    text = "---\nweek: 6\n---\n" + "\n".join(f"줄{i}" for i in range(20))
    comments = [{"line": n, "kind": "why", "body": "q"} for n in range(4, 20)]
    assert len(ai_review.valid_comments(comments, text)) == ai_review.MAX_COMMENTS


def test_payload_is_pending_review():
    p = ai_review.review_payload("abc", "posts/week06/a.md", "좋아요", [{"line": 8, "body": "힌트"}])
    assert "event" not in p  # event가 없어야 PENDING으로 남는다
    assert p["commit_id"] == "abc"
    assert p["comments"] == [{"path": "posts/week06/a.md", "line": 8, "side": "RIGHT",
                              "body": "힌트\n" + ai_review.MARKER}]


def test_schema_kinds_match():
    kinds = ai_review.SCHEMA["properties"]["comments"]["items"]["properties"]["kind"]["enum"]
    assert tuple(kinds) == ai_review.KINDS


def test_cli_runs_without_tools_or_settings():
    cmd = ai_review.claude_command()
    assert cmd[:2] == ["claude", "-p"]
    assert cmd[cmd.index("--tools") + 1] == ""
    assert cmd[cmd.index("--setting-sources") + 1] == ""
    assert "--strict-mcp-config" in cmd and "--json-schema" in cmd


def test_parse_cli_result_success_and_failure():
    import json
    import pytest
    ok = {"type": "result", "subtype": "success", "is_error": False,
          "structured_output": {"summary": "s", "comments": []}}
    assert ai_review.parse_cli_result(json.dumps(ok)) == {"summary": "s", "comments": []}
    for bad in ({**ok, "is_error": True}, {**ok, "subtype": "error_max_turns"}, {**ok, "structured_output": None}):
        with pytest.raises(RuntimeError):
            ai_review.parse_cli_result(json.dumps(bad))


def test_reason_goes_into_folded_mentor_block():
    c = {"line": 8, "kind": "why", "body": "왜일까요?", "reason": "L8 '잘 모름' 때문. 정답은 해시 테이블.",
         "confidence": "high"}
    body = ai_review.comment_body(c)
    assert body.startswith("왜일까요?")
    assert "<details><summary>🔒 멘토용 근거" in body and "Submit 전에" in body
    assert "정답은 해시 테이블." in body and "확신도: 높음" in body
    assert body.endswith(ai_review.MARKER)


def test_schema_requires_reason_and_confidence():
    item = ai_review.SCHEMA["properties"]["comments"]["items"]
    assert {"reason", "confidence"} <= set(item["required"])


def test_log_summary_has_no_draft_text():
    c = {"line": 8, "kind": "why", "body": "비밀 초안", "reason": "비밀 근거", "confidence": "low"}
    s = ai_review.log_summary([c])
    assert s == "L8:why:low" and "비밀" not in s
