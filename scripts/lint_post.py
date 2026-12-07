"""포스팅 내용 점검 (경고형, 머지를 막지 않음). 표준 라이브러리만 쓴다.

점검 내용 (스터디원에게 보이는 PR 코멘트 1개로 남긴다)
  - 챕터 목차(scripts/toc/chNN.json) 대비 빠진 항목
  - 제목만 있고 본문이 없는 절, TODO 같은 작성 중 표시
  - 본인이 남긴 '잘 모름' 표시 (멘토가 답해 줄 곳)
  - 실행계획 유무
오타는 점검하지 않는다 (운영 결정).

사용법
  python lint_post.py <포스팅.md>          점검 결과를 출력 (로컬 확인용)
  python lint_post.py --pr                 워크플로용: PR 파일을 API로 읽어 코멘트를 남기거나 고친다
    env: GITHUB_TOKEN, GITHUB_REPOSITORY, PR_NUMBER, HEAD_SHA
PR 쪽 파일은 텍스트로 읽기만 하고 실행하지 않는다.
"""
from __future__ import annotations

import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check_post import POST_PATH, front_matter  # noqa: E402

TOC_DIR = Path(__file__).parent / "toc"
MARKER = "<!-- lint-post -->"
HEADING = re.compile(r"^(#{1,6})\s+\S")
BROKEN_HEADING = re.compile(r"^#{1,6}[^#\s]")
WIP = re.compile(r"\b(TODO|TBD|FIXME)\b|작성\s*중|추후\s*정리|나중에\s*정리", re.IGNORECASE)
UNSURE = re.compile(r"잘\s*모름|잘\s*모르겠|모르겠|이해\s*(가\s*)?안|\(\s*\?+\s*\)|\?\?")
PLAN = re.compile(r"\|\s*Id\s*\|\s*Operation|dbms_xplan|plan_table_output|execution plan|autotrace",
                  re.IGNORECASE)


def body_lines(text: str) -> list[tuple[int, str, bool]]:
    """(줄 번호, 내용, 코드블록 안인지). front matter 줄도 번호는 유지하되 코드 밖으로 본다."""
    out, in_code = [], False
    for no, line in enumerate(text.lstrip("﻿").splitlines(), 1):
        fence = line.lstrip().startswith(("```", "~~~"))
        out.append((no, line, in_code or fence))
        if fence:
            in_code = not in_code
    return out


def front_matter_end(lines: list[tuple[int, str, bool]]) -> int:
    """front matter 마지막 줄 번호 (없으면 0)."""
    if not lines or lines[0][1].strip() != "---":
        return 0
    for no, line, _ in lines[1:]:
        if line.strip() == "---":
            return no
    return 0


def strip_comments(line: str) -> str:
    return re.sub(r"<!--.*?-->", "", line)


def empty_headings(lines) -> list[tuple[int, str]]:
    """본문 없이 같은 수준 이상의 다음 제목(또는 파일 끝)이 오는 제목."""
    out = []
    for i, (no, line, code) in enumerate(lines):
        m = HEADING.match(line)
        if code or not m:
            continue
        level, has_body = len(m.group(1)), False
        for _, nxt, ncode in lines[i + 1:]:
            nm = HEADING.match(nxt)
            if not ncode and nm:
                if len(nm.group(1)) > level:
                    has_body = True  # 하위 제목이 있으면 그쪽에서 판단
                break
            if strip_comments(nxt).strip():
                has_body = True
                break
        if not has_body:
            out.append((no, line.strip()))
    return out


def load_toc(chapter: int) -> dict | None:
    path = TOC_DIR / f"ch{chapter:02d}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def missing_items(text: str, toc: dict) -> list[str]:
    low = text.lower()
    return [f"{it['id']} {it['title']}" for it in toc["items"]
            if not any(k.lower() in low for k in it["keywords"])]


def chapters_of(fm: dict[str, str]) -> list[int]:
    return [int(n) for n in re.findall(r"\d+", fm.get("chapters", ""))]


def lint(text: str) -> dict:
    lines = body_lines(text)
    start = front_matter_end(lines)
    body = [l for l in lines if l[0] > start]
    prose = [(no, strip_comments(line)) for no, line, code in body if not code]
    fm = front_matter(text) or {}
    missing, no_toc = {}, []
    for ch in chapters_of(fm):
        toc = load_toc(ch)
        if toc is None:
            no_toc.append(ch)
        elif miss := missing_items(text, toc):
            missing[ch] = miss
    return {
        "missing": missing,
        "no_toc": no_toc,
        "empty": empty_headings(body),
        "broken": [(no, line.strip()) for no, line in prose if BROKEN_HEADING.match(line)],
        "wip": [(no, line.strip()) for no, line in prose if WIP.search(line)],
        "unsure": [(no, line.strip()) for no, line in prose if UNSURE.search(line)],
        "has_plan": bool(PLAN.search(text)),
    }


def _short(s: str, n: int = 60) -> str:
    """코드 스팬 안에 넣을 인용. 백틱을 바꿔 코드 스팬 밖으로 나가지 못하게(멘션·링크 방지) 한다."""
    s = s.replace("`", "'")
    return s if len(s) <= n else s[: n - 1] + "…"


def render(results: list[tuple[str, dict]]) -> str:
    """스터디원이 읽는 코멘트. 말투는 안내, 머지를 막지 않는다는 점을 먼저 밝힌다."""
    out = [MARKER, "### 📋 포스팅 체크 (참고용, 머지를 막지 않아요)", ""]
    for path, r in results:
        if len(results) > 1:
            out += [f"**`{path}`**", ""]
        items = []
        for ch, miss in r["missing"].items():
            items.append(f"- 📚 {ch}장 목차에서 아직 안 보이는 항목: " + ", ".join(miss))
        if r["empty"]:
            items.append("- ✏️ 제목만 있고 내용이 없는 곳: "
                         + ", ".join(f"L{no} `{_short(t)}`" for no, t in r["empty"]))
        if r["wip"]:
            items.append("- 🚧 작성 중 표시가 남아 있어요: "
                         + ", ".join(f"L{no} `{_short(t)}`" for no, t in r["wip"]))
        if r["broken"]:
            items.append("- 🔤 `#` 뒤에 공백이 없어 사이트에서 제목으로 안 보여요: "
                         + ", ".join(f"L{no} `{_short(t)}`" for no, t in r["broken"]))
        if r["unsure"]:
            items.append("- 🙋 모르는 곳으로 표시한 부분: "
                         + ", ".join(f"L{no} `{_short(t)}`" for no, t in r["unsure"])
                         + " → 멘토 리뷰에서 같이 볼게요")
        if not r["has_plan"]:
            items.append("- 💡 실행계획이 없어요. 실습 문제에서 `DBMS_XPLAN` 결과를 붙이면 이해한 내용을 확인하기 좋아요 (선택)")
        out += items or ["- 👍 특이사항이 없어요"]
        out.append("")
    out.append("<sub>목차 항목은 키워드로만 찾기 때문에 다른 표현으로 썼다면 이미 정리한 것일 수 있어요. "
               "커밋하면 이 코멘트가 다시 갱신돼요.</sub>")
    return "\n".join(out) + "\n"


# --- GitHub API (워크플로 전용) ---

def _api(method: str, url: str, token: str, body: dict | None = None, raw: bool = False):
    req = urllib.request.Request(
        url if url.startswith("https://") else f"https://api.github.com{url}",
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github.raw" if raw else "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        data = res.read()
    return data.decode("utf-8") if raw else (json.loads(data) if data else None)


def run_pr() -> int:
    token, repo = os.environ["GITHUB_TOKEN"], os.environ["GITHUB_REPOSITORY"]
    pr, sha = os.environ["PR_NUMBER"], os.environ["HEAD_SHA"]
    files = _api("GET", f"/repos/{repo}/pulls/{pr}/files?per_page=100", token)
    results = []
    for f in files:
        path = f["filename"]
        if f["status"] == "removed" or not POST_PATH.match(path):
            continue  # 경로 규칙은 post-check가 맡는다
        text = _api("GET", f"/repos/{repo}/contents/{urllib.parse.quote(path)}?ref={sha}", token, raw=True)
        results.append((path, lint(text)))
    if not results:
        print("점검할 포스팅 파일이 없음")
        return 0
    body = render(results)
    comments = _api("GET", f"/repos/{repo}/issues/{pr}/comments?per_page=100", token)
    # 작성자는 보지 않는다: 멘토가 로컬에서 먼저 단 코멘트(같은 마커)도 이어서 갱신한다
    mine = next((c for c in comments if c["body"].startswith(MARKER)), None)
    if mine:
        _api("PATCH", f"/repos/{repo}/issues/comments/{mine['id']}", token, {"body": body})
    else:
        _api("POST", f"/repos/{repo}/issues/{pr}/comments", token, {"body": body})
    print(body)
    return 0


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # 한국어·이모지 출력 (Windows 콘솔, python -I)
    if argv[1:] == ["--pr"]:
        return run_pr()
    if len(argv) != 2:
        print(__doc__)
        return 2
    path = Path(argv[1])
    print(render([(path.as_posix(), lint(path.read_text(encoding="utf-8")))]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
