# claude-usage-skill

[Install](#install) · [Sponsor](https://github.com/sponsors/dbarobin) · [Donate](https://ko-fi.com/robinwen) · [简体中文](README_cn.md)

Check your Claude subscription usage straight from the terminal with `claude usage`. No need to start a session and type `/usage`.

```text
$ claude usage
5-hour window     [██░░░░░░░░░░░░░░░░░░] used   8.0% | left  92.0%  resets 12-31 22:00 (in 3h 54m)
7-day total       [████████░░░░░░░░░░░░] used  40.0% | left  60.0%  resets 01-03 03:00 (in 2d 8h)
```

## Requirements

- macOS or Linux, with zsh, bash or fish
- Python 3.7+ (no extra packages)
- Claude Code, signed in with a Claude subscription. API key billing has no usage windows.

## Install

```bash
git clone https://github.com/dbarobin/claude-usage-skill ~/.claude/skills/claude-usage
bash ~/.claude/skills/claude-usage/scripts/install.sh
```

The first line installs the skill. The second adds the `claude usage` command to your shell config. Open a new terminal to use it.

The installer detects your login shell and edits its config:

| Shell | File |
| --- | --- |
| zsh | `~/.zshrc` |
| bash on Linux | `~/.bashrc` |
| bash on macOS | the first that exists of `~/.bash_profile`, `~/.bash_login`, `~/.profile` |
| fish | `~/.config/fish/config.fish` |

To set up a different shell, add `--shell zsh`, `--shell bash` or `--shell fish`. To edit another file, use `--rc FILE`. When uninstalling, pass the same option.

You can also skip the second line and ask Claude Code: "set up the claude usage command".

If your shell config already defines a `claude` function or alias, the installer changes nothing and prints the code for you to merge.

## Use

| Command | Result |
| --- | --- |
| `claude usage` | Show usage |
| `claude usage --lang zh` | Show usage in Chinese |
| `claude usage --json` | Print the raw response |
| `/claude-usage` | Show usage inside a Claude Code session |

All other `claude` commands work as before.

The output language follows your system locale. To fix it, run `install.sh --lang en` or `--lang zh`, or set `CLAUDE_USAGE_LANG`.

## Update and uninstall

```bash
# Update
git -C ~/.claude/skills/claude-usage pull

# Uninstall
bash ~/.claude/skills/claude-usage/scripts/install.sh --uninstall
rm -rf ~/.claude/skills/claude-usage
```

## How it works

The script reads your existing Claude Code login (macOS Keychain, or `~/.claude/.credentials.json`) and requests your usage from `api.anthropic.com`. The token is sent only there, and is never printed or stored.

- On macOS, you may be asked to allow Keychain access the first time.
- If the token has expired, start `claude` once to refresh it.
- Several requests in quick succession can return HTTP 429. Wait a while, then retry.
- The usage endpoint is not a documented public API, so it may change without notice.

## Support

If this saves you a few `/usage` sessions, you can [sponsor me on GitHub](https://github.com/sponsors/dbarobin) or [buy me a coffee on Ko-fi](https://ko-fi.com/robinwen).

## License

[MIT](LICENSE)
