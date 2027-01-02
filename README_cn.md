# claude-usage-skill

[安装](#安装) · [赞助](https://github.com/sponsors/dbarobin) · [捐赠](https://ko-fi.com/robinwen) · [English](README.md)

在终端直接运行 `claude usage` 查看 Claude 订阅用量，不用再开启会话执行 `/usage`。

```text
$ claude usage
5 小时窗口        [██░░░░░░░░░░░░░░░░░░] 已用   8.0% | 剩余  92.0%  重置: 12-31 22:00 (3小时 54分钟后)
7 天总窗口        [████████░░░░░░░░░░░░] 已用  40.0% | 剩余  60.0%  重置: 01-03 03:00 (2天 8小时后)
```

## 环境要求

- macOS 或 Linux，使用 zsh、bash 或 fish
- Python 3.7+（无需额外依赖）
- 已用 Claude 订阅账号登录 Claude Code。API Key 计费没有用量窗口。

## 安装

```bash
git clone https://github.com/dbarobin/claude-usage-skill ~/.claude/skills/claude-usage
bash ~/.claude/skills/claude-usage/scripts/install.sh
```

第一行安装 skill，第二行把 `claude usage` 命令写入 shell 配置。新开终端即可使用。

安装脚本会识别你的登录 shell，并修改对应的配置文件：

| Shell | 配置文件 |
| --- | --- |
| zsh | `~/.zshrc` |
| bash（Linux） | `~/.bashrc` |
| bash（macOS） | `~/.bash_profile`、`~/.bash_login`、`~/.profile` 中第一个存在的文件 |
| fish | `~/.config/fish/config.fish` |

如需配置其他 shell，加 `--shell zsh`、`--shell bash` 或 `--shell fish`；如需修改其他文件，用 `--rc FILE`。卸载时传入相同的选项。

也可以跳过第二行，直接对 Claude Code 说：“帮我配置 claude usage 命令”。

如果 shell 配置里已有 `claude` 函数或别名，安装脚本不会做任何修改，只会输出代码供你手动合并。

## 使用

| 命令 | 作用 |
| --- | --- |
| `claude usage` | 查看用量 |
| `claude usage --lang en` | 以英文显示 |
| `claude usage --json` | 输出原始响应 |
| `/claude-usage` | 在 Claude Code 会话中查看用量 |

其他 `claude` 命令不受影响。

输出语言默认跟随系统 locale。如需固定，运行 `install.sh --lang zh` 或 `--lang en`，也可以设置环境变量 `CLAUDE_USAGE_LANG`。

## 更新与卸载

```bash
# 更新
git -C ~/.claude/skills/claude-usage pull

# 卸载
bash ~/.claude/skills/claude-usage/scripts/install.sh --uninstall
rm -rf ~/.claude/skills/claude-usage
```

## 工作原理

脚本读取 Claude Code 已有的登录凭据（macOS 钥匙串，或 `~/.claude/.credentials.json`），向 `api.anthropic.com` 请求用量数据。Token 只发送到该地址，不会打印或另行保存。

- 在 macOS 上首次运行时，可能会提示授权访问钥匙串。
- 如果 Token 已过期，启动一次 `claude` 即可续期。
- 短时间内连续查询可能返回 HTTP 429，稍后重试即可。
- 该用量接口不是公开文档中的 API，可能随时变化。

## 支持

如果它帮你省去了反复开会话查用量的麻烦，欢迎[在 GitHub 上赞助我](https://github.com/sponsors/dbarobin)，或[在 Ko-fi 请我喝杯咖啡](https://ko-fi.com/robinwen)。

## 许可证

[MIT](LICENSE)
