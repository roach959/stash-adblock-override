#!/usr/bin/env python3
"""Merge fmz200/wool_scripts Stash overrides into one strict-YAML .stoverride.

Fixes upstream duplicate top-level YAML keys (e.g. duplicate `category:`),
merges blockAds (which now includes weibo upstream) + blockHTTPDNS, and
validates the output with a duplicate-key-rejecting YAML loader so Stash
never fails to parse it.
"""

from datetime import datetime, timezone
import sys
import urllib.request
import yaml

SOURCES = [
    (
        "blockAds",
        "https://raw.githubusercontent.com/fmz200/wool_scripts/main/Stash/override/blockAds.stoverride",
    ),
    # Note: upstream removed standalone Stash/override/weibo.stoverride (commit ba0c19e)
    # and merged all Weibo rules into blockAds.stoverride.
    (
        "blockHTTPDNS",
        "https://raw.githubusercontent.com/fmz200/wool_scripts/main/Stash/override/blockHTTPDNS.stoverride",
    ),
]


class StrictUniqueKeyLoader(yaml.SafeLoader):
    """YAML loader that raises ValueError on duplicate mapping keys (like Stash)."""


def _construct_mapping(loader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in mapping:
            raise ValueError(f"Duplicate YAML key detected: {key!r}")
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


StrictUniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_mapping
)


def strip_duplicate_top_keys(text: str) -> str:
    """Remove duplicate top-level scalar/block keys from upstream auto-generated YAML."""
    lines = text.splitlines()
    out = []
    seen_top_keys = set()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line and not line.startswith((" ", "\t", "#", "-")) and ":" in line:
            key = line.split(":", 1)[0].strip()
            if key in seen_top_keys:
                i += 1
                while i < len(lines) and (lines[i].startswith((" ", "\t")) or lines[i] == ""):
                    if lines[i] == "":
                        break
                    i += 1
                continue
            seen_top_keys.add(key)
        out.append(line)
        i += 1
    return "\n".join(out) + "\n"


def fetch_yaml(name: str, url: str) -> dict:
    print(f"Fetching {name}: {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "stash-adblock-sync/1.0"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8")
    cleaned = strip_duplicate_top_keys(raw)
    data = yaml.load(cleaned, Loader=StrictUniqueKeyLoader)
    if not isinstance(data, dict):
        raise ValueError(f"{name}: expected YAML mapping at top level")
    return data


def dedup_list(items):
    seen = set()
    result = []
    for item in items:
        key = repr(item) if isinstance(item, (dict, list)) else item
        if key not in seen:
            seen.add(key)
            result.append(item)
    return result


def build() -> str:
    docs = [(name, fetch_yaml(name, url)) for name, url in SOURCES]

    rules = []
    http_sections = {
        "force-http-engine": [],
        "mitm": [],
        "header-rewrite": [],
        "url-rewrite": [],
        "body-rewrite": [],
        "script": [],
    }
    script_providers = {}

    for name, doc in docs:
        rules.extend(doc.get("rules") or [])
        http = doc.get("http") or {}
        for section in http_sections:
            http_sections[section].extend(http.get(section) or [])
        for sp_name, sp_cfg in (doc.get("script-providers") or {}).items():
            if sp_name not in script_providers:
                script_providers[sp_name] = sp_cfg

    merged = {
        "name": "CN App 去广告全家桶 (blockAds + 微博 + HTTPDNS)",
        "desc": "自动合并 fmz200/wool_scripts 的 blockAds（含微博）与 blockHTTPDNS 覆写并修复重复 YAML 键。",
        "category": "去广告",
        "icon": "https://raw.githubusercontent.com/fmz200/wool_scripts/main/icons/apps/Weibo-00.png",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "rules": dedup_list(rules),
        "http": {k: dedup_list(v) for k, v in http_sections.items() if v},
        "script-providers": script_providers,
    }

    output = yaml.safe_dump(
        merged,
        allow_unicode=True,
        sort_keys=False,
        width=10000,
    )

    # Strict validation: must parse with zero duplicate keys
    parsed = yaml.load(output, Loader=StrictUniqueKeyLoader)
    assert len(parsed["rules"]) > 2000, "Unexpectedly few rules"
    assert len(parsed["http"]["mitm"]) > 500, "Unexpectedly few mitm hosts"
    assert len(parsed["script-providers"]) > 50, "Unexpectedly few script-providers"
    return output


if __name__ == "__main__":
    out_path = sys.argv[1] if len(sys.argv) > 1 else "cn_adblock.stoverride"
    content = build()
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Generated {out_path} ({len(content.splitlines())} lines)")
