#!/usr/bin/env python3
"""Show Claude subscription usage in the terminal. Standard library only."""
import argparse
import json
import os
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
from datetime import datetime, timezone

KEYCHAIN_SERVICE = "Claude Code-credentials"
USAGE_URL = "https://api.anthropic.com/api/oauth/usage"
BETA_HEADER = "oauth-2025-04-20"
BAR_WIDTH = 20
LABEL_WIDTH = 18

TEXT = {
    "en": {
        "five_hour": "5-hour window",
        "seven_day": "7-day total",
        "seven_day_sonnet": "7-day Sonnet",
        "seven_day_opus": "7-day Opus",
        "seven_day_oauth_apps": "7-day OAuth apps",
        "extra_usage": "Extra usage",
        "scoped": "7-day {name}",
        "row": "used {used:5.1f}% | left {left:5.1f}%",
        "resets": "resets {when}",
        "in": "in {span}",
        "soon": "any moment",
        "day": "{}d", "hour": "{}h", "minute": "{}m", "under_minute": "<1m",
        "no_credentials": "No Claude Code login found. Run `claude` and sign in with your subscription account.",
        "bad_credentials": "Could not parse the Claude Code credentials; the storage format may have changed.",
        "no_token": "No subscription token found. API key billing has no subscription usage windows.",
        "expired": "The login token has expired. Start `claude` once to refresh it, then retry.",
        "rate_limited": "Too many requests (HTTP 429). Wait a while, then retry.",
        "http": "Request failed: HTTP {code}. The usage endpoint may have changed.",
        "network": "Request failed: {error}",
        "empty": "No usage windows in the response. Keys received: {keys}",
    },
    "zh": {
        "five_hour": "5 小时窗口",
        "seven_day": "7 天总窗口",
        "seven_day_sonnet": "7 天 Sonnet",
        "seven_day_opus": "7 天 Opus",
        "seven_day_oauth_apps": "7 天 OAuth Apps",
        "extra_usage": "额外用量",
        "scoped": "7 天 {name}",
        "row": "已用 {used:5.1f}% | 剩余 {left:5.1f}%",
        "resets": "重置: {when}",
        "in": "{span}后",
        "soon": "即将重置",
        "day": "{}天", "hour": "{}小时", "minute": "{}分钟", "under_minute": "不足1分钟",
        "no_credentials": "未找到 Claude Code 登录凭据。请先运行 `claude`，用订阅账号登录。",
        "bad_credentials": "无法解析 Claude Code 凭据，本地存储格式可能已变化。",
        "no_token": "未找到订阅 Token。使用 API Key 计费时没有订阅用量窗口。",
        "expired": "登录 Token 已过期。请启动一次 `claude` 触发续期，然后重试。",
        "rate_limited": "请求过于频繁（HTTP 429），请稍后重试。",
        "http": "请求失败: HTTP {code}，用量接口可能已变化。",
        "network": "请求失败: {error}",
        "empty": "响应中没有用量窗口，收到的字段: {keys}",
    },
}


class UsageError(Exception):
    def __init__(self, key, **values):
        super().__init__(key)
        self.key = key
        self.values = values


def detect_lang():
    for name in ("CLAUDE_USAGE_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        value = os.environ.get(name)
        if value:
            return "zh" if value.lower().startswith("zh") else "en"
    return "en"


def read_credentials():
    """macOS keeps the login in Keychain; other systems use a JSON file."""
    if sys.platform == "darwin":
        try:
            return subprocess.run(
                ["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"],
                check=True, capture_output=True, text=True,
            ).stdout
        except (OSError, subprocess.CalledProcessError):
            pass
    config_dir = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    try:
        with open(os.path.join(config_dir, ".credentials.json"), encoding="utf-8") as f:
            return f.read()
    except OSError:
        raise UsageError("no_credentials") from None


def read_token():
    try:
        data = json.loads(read_credentials())
    except ValueError:
        raise UsageError("bad_credentials") from None
    oauth = (data.get("claudeAiOauth") if isinstance(data, dict) else None) or {}
    token = oauth.get("accessToken")
    if not token:
        raise UsageError("no_token")
    expires_at = oauth.get("expiresAt")
    if isinstance(expires_at, (int, float)) and expires_at < time.time() * 1000:
        raise UsageError("expired")
    return token


def fetch_usage(token):
    request = urllib.request.Request(USAGE_URL, headers={
        "Authorization": f"Bearer {token}",
        "anthropic-beta": BETA_HEADER,
        "Accept": "application/json",
        "User-Agent": "claude-usage-cli/1.0",
    })
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        if e.code == 401:
            raise UsageError("expired") from None
        if e.code == 429:
            raise UsageError("rate_limited") from None
        raise UsageError("http", code=e.code) from None
    except (OSError, ValueError) as e:
        raise UsageError("network", error=e) from None


def usage_rows(payload, text):
    """Return (label, percent used, reset time) for every active window."""
    rows = []
    for key, value in payload.items():
        if not isinstance(value, dict) or value.get("utilization") is None:
            continue
        if key == "extra_usage" and value.get("is_enabled") is False:
            continue
        rows.append((text.get(key, key), float(value["utilization"]), value.get("resets_at")))

    # Model-specific weekly limits can appear only in the `limits` list.
    labels = {row[0] for row in rows}
    for limit in payload.get("limits") or []:
        scope = limit.get("scope") if isinstance(limit, dict) else None
        model = scope.get("model") if isinstance(scope, dict) else None
        name = model.get("display_name") if isinstance(model, dict) else None
        if not name or limit.get("percent") is None:
            continue
        label = text["scoped"].format(name=name)
        if label not in labels:
            rows.append((label, float(limit["percent"]), limit.get("resets_at")))
    return rows


def format_reset(value, text):
    try:
        when = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone()
    except ValueError:
        return value
    seconds = int((when - datetime.now(timezone.utc)).total_seconds())
    if seconds <= 0:
        relative = text["soon"]
    else:
        days, rest = divmod(seconds, 86400)
        hours, rest = divmod(rest, 3600)
        minutes = rest // 60
        parts = []
        if days:
            parts.append(text["day"].format(days))
        if hours:
            parts.append(text["hour"].format(hours))
        if minutes and not days:
            parts.append(text["minute"].format(minutes))
        relative = text["in"].format(span=" ".join(parts) or text["under_minute"])
    return f"{when:%m-%d %H:%M} ({relative})"


def pad(label):
    """Pad by display width, since CJK characters take two columns."""
    width = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in label)
    return label + " " * max(0, LABEL_WIDTH - width)


def format_row(label, used, resets_at, text):
    filled = round(min(max(used, 0.0), 100.0) / 100 * BAR_WIDTH)
    bar = "█" * filled + "░" * (BAR_WIDTH - filled)
    line = f"{pad(label)}[{bar}] " + text["row"].format(used=used, left=max(0.0, 100 - used))
    if resets_at:
        line += "  " + text["resets"].format(when=format_reset(resets_at, text))
    return line


def main():
    parser = argparse.ArgumentParser(
        prog="claude usage", description="Show Claude subscription usage / 查看 Claude 订阅用量")
    parser.add_argument("--lang", choices=sorted(TEXT), help="output language / 输出语言")
    parser.add_argument("--json", action="store_true", help="print the raw response / 输出原始 JSON")
    args = parser.parse_args()
    text = TEXT[args.lang or detect_lang()]
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")

    try:
        payload = fetch_usage(read_token())
    except UsageError as e:
        print(text[e.key].format(**e.values), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    rows = usage_rows(payload, text)
    if not rows:
        print(text["empty"].format(keys=", ".join(payload)), file=sys.stderr)
        return 1
    for row in rows:
        print(format_row(*row, text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
