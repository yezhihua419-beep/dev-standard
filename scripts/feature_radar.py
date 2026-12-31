#!/usr/bin/env python3
"""通用功能雷达：自动采集竞品更新源（GitHub Releases / RSS / Atom），与上次快照 diff，输出新增/变化候选报告。

用法：
    python feature_radar.py --project $HOME\\dev\\my-app
    python feature_radar.py --project $HOME\\dev\\my-app --config feature-watchlist.json
    python feature_radar.py --project $HOME\\dev\\my-app --allow-local  # 仅本地测试 file:// 源

边界：
- 只采集公开配置源，不绕登录/风控，不做未授权爬虫；抖音/小红书/知乎走 video_search 或人工投喂（manual 源）；
- 只输出候选，不自动立项、不改代码、不发版；
- 首次运行只建立基线不报候选；之后只报新增或内容变化条目；来源失败写入报告，不伪造结果。
"""
from __future__ import annotations

from _console import enable_utf8_stdio  # noqa: E402

enable_utf8_stdio()

import argparse
import hashlib
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path

USER_AGENT = "dev-standard-feature-radar/1.0"
ALLOWED_SCHEMES = {"http", "https"}


def clean_text(value: str, limit: int | None = None) -> str:
    text = html.unescape(value or "")
    text = re.sub(r"<script\b[^>]*>.*?</script>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<style\b[^>]*>.*?</style>", " ", text, flags=re.I | re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if limit is not None and len(text) > limit:
        text = text[:limit].rstrip() + "…"
    return text


def fetch_url(url: str, timeout: int = 20, headers: dict | None = None, allow_local: bool = False) -> str:
    scheme = urllib.parse.urlparse(url).scheme.lower()
    if scheme == "file" and allow_local:
        pass
    elif scheme not in ALLOWED_SCHEMES:
        raise ValueError(f"不支持的来源协议：{scheme or '空'}（仅允许 http/https）")
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(5 * 1024 * 1024)
        charset = resp.headers.get_content_charset() or "utf-8"
    try:
        return raw.decode(charset, errors="replace")
    except LookupError:
        return raw.decode("utf-8", errors="replace")


def parse_github_releases(payload, include_prerelease: bool = False, max_items: int = 20) -> list[dict]:
    if not isinstance(payload, list):
        raise ValueError("GitHub releases 返回不是列表")
    items: list[dict] = []
    for rel in payload:
        if not isinstance(rel, dict):
            continue
        if rel.get("draft"):
            continue
        if rel.get("prerelease") and not include_prerelease:
            continue
        tag = str(rel.get("tag_name") or rel.get("name") or rel.get("id") or "").strip()
        if not tag:
            continue
        title = str(rel.get("name") or tag).strip()
        summary = clean_text(str(rel.get("body") or ""), 500)
        items.append(
            {
                "id": tag,
                "title": title,
                "version": tag,
                "link": str(rel.get("html_url") or ""),
                "published": str(rel.get("published_at") or rel.get("created_at") or ""),
                "summary": summary,
            }
        )
        if len(items) >= max_items:
            break
    return items


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _child_text(node: ET.Element, names: tuple[str, ...]) -> str:
    for child in list(node):
        if _local_name(child.tag) in names:
            return clean_text("".join(child.itertext()))
    return ""


def _atom_link(entry: ET.Element) -> str:
    fallback = ""
    for child in list(entry):
        if _local_name(child.tag) != "link":
            continue
        href = child.attrib.get("href", "")
        if not href:
            continue
        if not fallback:
            fallback = href
        if child.attrib.get("rel", "alternate") == "alternate":
            return href
    return fallback


def parse_feed(xml_text: str, max_items: int = 20) -> list[dict]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise ValueError(f"XML 解析失败：{exc}") from exc

    items: list[dict] = []
    root_name = _local_name(root.tag)
    if root_name == "feed":
        entries = [el for el in list(root) if _local_name(el.tag) == "entry"]
        for entry in entries:
            title = _child_text(entry, ("title",))
            link = _atom_link(entry)
            guid = _child_text(entry, ("id",))
            published = _child_text(entry, ("published", "updated"))
            summary = _child_text(entry, ("summary", "content"))
            item_id = guid or link or title
            if not item_id:
                continue
            items.append(
                {
                    "id": item_id,
                    "title": title or item_id,
                    "version": "",
                    "link": link,
                    "published": published,
                    "summary": summary[:500],
                }
            )
            if len(items) >= max_items:
                break
    else:
        # RSS 2.0 / RSS 1.0-ish
        channel = root
        for child in list(root):
            if _local_name(child.tag) == "channel":
                channel = child
                break
        entries = [el for el in list(channel) if _local_name(el.tag) == "item"]
        if not entries:
            entries = [el for el in root.iter() if _local_name(el.tag) == "item"]
        for entry in entries:
            title = _child_text(entry, ("title",))
            link = _child_text(entry, ("link",))
            guid = _child_text(entry, ("guid",))
            published = _child_text(entry, ("pubDate", "published", "updated"))
            summary = _child_text(entry, ("description", "content", "summary", "encoded"))
            item_id = guid or link or title
            if not item_id:
                continue
            items.append(
                {
                    "id": item_id,
                    "title": title or item_id,
                    "version": "",
                    "link": link,
                    "published": published,
                    "summary": summary[:500],
                }
            )
            if len(items) >= max_items:
                break
    return items


def item_hash(item: dict) -> str:
    payload = "\n".join(
        str(item.get(k, "")) for k in ("title", "summary", "link", "published", "version")
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def diff_items(old_seen: dict | None, items: list[dict]) -> tuple[list[dict], dict[str, str], bool]:
    """返回 (candidates, new_seen, baseline)。

    old_seen 为 None 表示首次建立基线：不产出候选，只记录快照。
    """
    baseline = old_seen is None
    old = dict(old_seen or {})
    new_seen = dict(old)
    candidates: list[dict] = []
    for item in items:
        item_id = str(item["id"])
        digest = item_hash(item)
        if baseline:
            new_seen[item_id] = digest
            continue
        if item_id not in old:
            candidates.append({**item, "change_type": "新增"})
            new_seen[item_id] = digest
        elif old[item_id] != digest:
            candidates.append({**item, "change_type": "更新"})
            new_seen[item_id] = digest
    # 避免状态文件无限增长：保留最近 300 条
    if len(new_seen) > 300:
        new_seen = dict(list(new_seen.items())[-300:])
    return candidates, new_seen, baseline


def validate_config(config) -> list[dict]:
    if not isinstance(config, dict):
        raise ValueError("配置必须是 JSON 对象")
    sources = config.get("sources", [])
    if not isinstance(sources, list):
        raise ValueError("sources 必须是列表")
    seen_ids: set[str] = set()
    valid: list[dict] = []
    for idx, src in enumerate(sources):
        if not isinstance(src, dict):
            raise ValueError(f"sources[{idx}] 不是对象")
        sid = str(src.get("id") or "").strip()
        stype = str(src.get("type") or "").strip()
        if not sid:
            raise ValueError(f"sources[{idx}] 缺少 id")
        if sid in seen_ids:
            raise ValueError(f"sources id 重复：{sid}")
        seen_ids.add(sid)
        if stype not in {"github_repo", "rss", "manual"}:
            raise ValueError(f"来源 {sid} 的 type 不支持：{stype}（支持 github_repo / rss / manual）")
        if stype == "github_repo" and not str(src.get("repo") or "").strip():
            raise ValueError(f"github_repo 来源 {sid} 缺少 repo（owner/repo）")
        if stype == "rss" and not str(src.get("url") or "").strip():
            raise ValueError(f"rss 来源 {sid} 缺少 url")
        valid.append(src)
    return valid


def source_target(src: dict) -> str:
    stype = src.get("type")
    if stype == "github_repo":
        return str(src.get("repo") or "")
    if stype == "rss":
        return str(src.get("url") or "")
    return str(src.get("platform") or "人工投喂")


def collect_source(src: dict, args, timeout: int) -> tuple[list[dict], str]:
    stype = src.get("type")
    if stype == "github_repo":
        repo = str(src["repo"]).strip().strip("/")
        url = f"https://api.github.com/repos/{repo}/releases?per_page={args.max_items}"
        headers = {"Accept": "application/vnd.github+json"}
        import os

        token = os.environ.get("GITHUB_TOKEN", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        text = fetch_url(url, timeout=timeout, headers=headers, allow_local=args.allow_local)
        payload = json.loads(text)
        return parse_github_releases(payload, bool(src.get("include_prerelease")), args.max_items), url
    if stype == "rss":
        url = str(src["url"]).strip()
        text = fetch_url(url, timeout=timeout, allow_local=args.allow_local)
        return parse_feed(text, args.max_items), url
    raise ValueError("manual 源不自动采集")


def build_report(project_name: str, config_path: Path, state_path: Path, rows: list[dict],
                 candidates: list[dict], manual_sources: list[dict], disabled: list[dict],
                 generated_at: str) -> str:
    lines: list[str] = []
    lines.append(f"# 功能雷达报告 — {project_name} — {generated_at[:10]}")
    lines.append("")
    lines.append(f"- 生成时间：{generated_at}")
    lines.append(f"- 配置：`{config_path}`")
    lines.append(f"- 快照状态：`{state_path}`")
    lines.append(f"- 本轮候选：{len(candidates)} 条（新增/内容变化）")
    lines.append("- 边界：候选只作为调研输入，不自动立项、不改代码、不发版；人工源不做未授权批量爬取。")
    lines.append("")
    lines.append("## 来源状态")
    lines.append("")
    lines.append("| 来源 | 类型 | 目标 | 状态 | 条目数 | 新增 | 更新 | 说明 |")
    lines.append("|---|---|---|---|---:|---:|---:|---|")
    for row in rows:
        note = str(row.get("note") or row.get("error") or "").replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {row['id']} | {row['type']} | {row.get('target', '')} | {row['status']} | "
            f"{row.get('items_count', 0)} | {row.get('new_count', 0)} | {row.get('updated_count', 0)} | {note} |"
        )
    if not rows:
        lines.append("| （无启用来源） | - | - | - | 0 | 0 | 0 | 请在 feature-watchlist.json 中启用至少一个来源 |")
    lines.append("")
    lines.append("## 候选（新增 / 变化）")
    lines.append("")
    if candidates:
        lines.append("> 每条按 `templates/radar/FEATURE-CANDIDATE.md` 整理候选卡；结合模块、现有功能基线、冻结/非目标去重后再决定是否进入 `spec-change` P 节。")
        lines.append("")
        for idx, cand in enumerate(candidates, 1):
            lines.append(f"### {idx}. [{cand['change_type']}] {cand['source_id']} — {cand['title']}")
            lines.append("")
            lines.append(f"- 来源类型：{cand['source_type']}；目标：{cand.get('source_target', '')}")
            lines.append(f"- 来源链接：{cand.get('link') or '（未提供）'}")
            lines.append(f"- 发布时间 / 版本：{cand.get('published') or '（未提供）'} / {cand.get('version') or '（未标版本）'}")
            lines.append(f"- 原文摘要（自动截断）：{cand.get('summary') or '（无正文摘要，请打开来源核实）'}")
            lines.append("- 待 Agent 分析：功能点 / 操作体验点 / 影响模块 / 对照现有功能基线 / 冻结项或非目标冲突 / 建议优先级")
            lines.append("")
    else:
        lines.append("本轮无新增或内容变化条目。")
        lines.append("")
        lines.append("- 若为首次运行：已建立基线快照，下一轮才开始报新增/变化。")
        lines.append("- 若为再次运行且无新增：不重复报旧条目；可手动检查来源是否长期无更新。")
        lines.append("")
    if manual_sources:
        lines.append("## 人工 / 半自动源（未自动采集）")
        lines.append("")
        for src in manual_sources:
            lines.append(f"- `{src['id']}`（{src.get('platform', '人工')}）：{src.get('notes', '用 video_search 或人工投喂后按候选卡整理')}")
        lines.append("")
    if disabled:
        lines.append("## 未启用来源")
        lines.append("")
        for src in disabled:
            lines.append(f"- `{src['id']}`（{src.get('type')}）：{source_target(src) or '未配置目标'}")
        lines.append("")
    lines.append("## 下一步")
    lines.append("")
    lines.append("1. 对候选补全候选卡（来源、日期、版本、功能点、操作体验点、影响模块、建议）；不编造未核实内容。")
    lines.append("2. 对照项目现有功能清单与冻结/非目标项去重；拿不准的标记“待确认”。")
    lines.append("3. 值得做的进入 `spec-change` P 节：集合讨论 + GitHub 开源/抖音等其他平台同类项目调研 + 功能性与操作体验建议，用户确认后再改代码。")
    lines.append("")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="通用功能雷达：采集公开来源更新并与快照 diff")
    parser.add_argument("--project", required=True, help="项目目录（含 feature-watchlist.json）")
    parser.add_argument("--config", help="观察清单路径；默认 <project>/feature-watchlist.json")
    parser.add_argument("--state", help="快照状态路径；默认 <project>/radar/feature-radar-state.json")
    parser.add_argument("--report", help="报告输出路径；默认 <project>/radar/reports/<YYYY-MM-DD-HHMMSS>-feature-radar.md")
    parser.add_argument("--timeout", type=int, default=20, help="单个来源请求超时秒数，默认 20")
    parser.add_argument("--max-items", type=int, default=20, help="每个来源最多处理条目数，默认 20")
    parser.add_argument("--allow-local", action="store_true", help="测试用：允许 file:// 本地来源")
    args = parser.parse_args(argv)

    project = Path(args.project).expanduser().resolve()
    if not project.is_dir():
        print(f"[FAIL] 项目目录不存在：{project}")
        return 2
    config_path = Path(args.config).expanduser().resolve() if args.config else project / "feature-watchlist.json"
    state_path = Path(args.state).expanduser().resolve() if args.state else project / "radar" / "feature-radar-state.json"
    now = datetime.now().astimezone()
    report_stamp = now.strftime("%Y-%m-%d-%H%M%S")
    report_path = (
        Path(args.report).expanduser().resolve()
        if args.report
        else project / "radar" / "reports" / f"{report_stamp}-feature-radar.md"
    )
    if not config_path.is_file():
        print(f"[FAIL] 找不到功能观察清单：{config_path}")
        print("       可复制模板：templates/radar/FEATURE-WATCHLIST.json，并填写项目自己的竞品与模块")
        return 2
    try:
        config = json.loads(config_path.read_text(encoding="utf-8-sig"))
        sources = validate_config(config)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"[FAIL] 观察清单无效：{exc}")
        return 2

    try:
        if state_path.is_file():
            state = json.loads(state_path.read_text(encoding="utf-8-sig"))
            if not isinstance(state, dict) or not isinstance(state.get("sources", {}), dict):
                raise ValueError("快照状态结构无效（缺少 sources 对象）")
        else:
            state = {"schema_version": 1, "sources": {}}
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"[FAIL] 读取快照状态失败（未覆盖原文件）：{exc}")
        return 2
    state.setdefault("sources", {})

    generated_at = datetime.now().astimezone().isoformat(timespec="seconds")
    project_name = str(config.get("project") or project.name)
    rows: list[dict] = []
    candidates: list[dict] = []
    manual_sources: list[dict] = []
    disabled: list[dict] = []
    state_changed = False

    for src in sources:
        sid = str(src["id"])
        stype = str(src["type"])
        if not src.get("enabled", False):
            disabled.append(src)
            continue
        if stype == "manual":
            manual_sources.append(src)
            rows.append(
                {
                    "id": sid,
                    "type": stype,
                    "target": source_target(src),
                    "status": "人工（未自动采集）",
                    "note": str(src.get("notes") or "用 video_search 或人工投喂后按候选卡整理"),
                }
            )
            continue
        target = source_target(src)
        row = {"id": sid, "type": stype, "target": target, "status": "失败", "items_count": 0, "new_count": 0, "updated_count": 0}
        try:
            items, _ = collect_source(src, args, args.timeout)
            old_seen = state["sources"].get(sid, {}).get("seen")
            old_seen = old_seen if isinstance(old_seen, dict) else None
            new_candidates, new_seen, baseline = diff_items(old_seen, items)
            state["sources"][sid] = {
                "type": stype,
                "target": target,
                "updated_at": generated_at,
                "seen": new_seen,
            }
            state_changed = True
            new_count = sum(1 for c in new_candidates if c["change_type"] == "新增")
            upd_count = sum(1 for c in new_candidates if c["change_type"] == "更新")
            note = ""
            if len(items) == 0:
                note = "未返回可解析条目（仓库可能未发布 Release、全为预发布或 RSS 为空）"
            elif baseline:
                note = "首次运行只记快照，不报候选"
            row.update(
                {
                    "status": "基线建立" if baseline else "成功",
                    "items_count": len(items),
                    "new_count": new_count,
                    "updated_count": upd_count,
                    "note": note,
                }
            )
            for cand in new_candidates:
                candidates.append({**cand, "source_id": sid, "source_type": stype, "source_target": target})
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError, ValueError, json.JSONDecodeError) as exc:
            row.update({"status": "失败", "error": f"未采集：{type(exc).__name__}: {exc}"})
        rows.append(row)

    if state_changed or not state_path.exists():
        state_path.parent.mkdir(parents=True, exist_ok=True)
        state["updated_at"] = generated_at
        state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    report_text = build_report(
        project_name, config_path, state_path, rows, candidates, manual_sources, disabled, generated_at
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_text, encoding="utf-8", newline="\n")

    ok = sum(1 for r in rows if r["status"] in {"成功", "基线建立"})
    failed = sum(1 for r in rows if r["status"] == "失败")
    print(f"[OK] 功能雷达完成：来源成功/基线 {ok}，失败 {failed}，启用的人工源 {len(manual_sources)}，未启用 {len(disabled)}")
    print(f"     本轮候选 {len(candidates)} 条（新增/变化）")
    print(f"     报告：{report_path}")
    if not any(s.get("enabled", False) for s in sources):
        print("     [WARN] 没有启用任何来源；请在 feature-watchlist.json 中配置并设置 enabled: true")
    return 0


if __name__ == "__main__":
    sys.exit(main())