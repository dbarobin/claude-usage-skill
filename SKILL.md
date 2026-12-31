---
name: claude-usage
description: Show Claude subscription usage (5-hour and 7-day windows, reset times) and set up the `claude usage` terminal command, so checking usage needs no interactive session. Use when the user asks about their Claude usage, remaining quota or limit resets, or wants to install or remove the `claude usage` command. 查看 Claude 订阅用量（5 小时与 7 天窗口、重置时间），并配置终端命令 `claude usage`，无需进入会话执行 /usage。当用户询问 Claude 用量、剩余额度、重置时间，或要安装、卸载 `claude usage` 命令时使用。
---

# Claude Usage

Reply in the user's language, and pass the matching `--lang en` or `--lang zh`.

## Show usage

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/claude_usage.py" --lang en
```

Relay the output. On an error, relay the message it prints; it says what to do next. The script reads the Claude Code login itself: never read, print or copy the token.

## Set up the terminal command

Only when the user asks for it, because this edits their shell config (zsh, bash or fish, detected from the login shell):

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/install.sh"
```

- If the user works in a different shell from their login shell, add `--shell zsh|bash|fish`.
- Add `--lang en|zh` only if the user wants a fixed output language.
- Exit code 2 means a `claude` function or alias already exists and nothing was changed. Show the user the conflict and ask before editing their definition.
- Afterwards, tell the user to open a new terminal and run `claude usage`.

To remove it, run the same script with `--uninstall`.

---

# Claude 用量（中文说明）

用用户的语言回复，并传入对应的 `--lang zh` 或 `--lang en`。

## 查看用量

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/claude_usage.py" --lang zh
```

转述输出结果。出错时转述脚本给出的提示，其中已说明下一步操作。脚本会自行读取 Claude Code 登录凭据，不要读取、打印或复制 Token。

## 配置终端命令

该操作会修改用户的 shell 配置（支持 zsh、bash、fish，按登录 shell 自动识别），仅在用户要求时执行：

```bash
bash "${CLAUDE_SKILL_DIR}/scripts/install.sh"
```

- 如果用户实际使用的 shell 与登录 shell 不同，加 `--shell zsh|bash|fish`。
- 仅当用户想固定输出语言时才加 `--lang zh|en`。
- 退出码 2 表示已存在 `claude` 函数或别名，且未做任何修改。向用户说明冲突，征得同意后再改动其原有定义。
- 完成后，提示用户新开终端并运行 `claude usage`。

卸载时，用同一脚本加 `--uninstall`。
