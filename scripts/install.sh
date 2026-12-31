#!/usr/bin/env bash
# Add (or remove) the `claude usage` command in the user's shell config.
# 在 shell 配置中添加（或移除）`claude usage` 命令。
set -euo pipefail

BEGIN='# >>> claude-usage >>>'
END='# <<< claude-usage <<<'

usage() {
  cat <<'EOF'
Usage: install.sh [--shell zsh|bash|fish] [--lang en|zh] [--rc FILE] [--uninstall]

  --shell      target shell, default: login shell / 目标 shell，默认为登录 shell
  --lang       fix the output language / 固定输出语言
  --rc FILE    shell config to edit / 指定要修改的 shell 配置文件
  --uninstall  remove the command / 移除命令
EOF
}

die() { printf '%s\n' "$@" >&2; exit 1; }

action=install lang='' rc='' shell=''
while [ $# -gt 0 ]; do
  case "$1" in
    --lang)
      lang="${2:-}"
      case "$lang" in en|zh) ;; *) die "--lang: en | zh" ;; esac
      shift 2 ;;
    --shell)
      shell="${2:-}"
      case "$shell" in zsh|bash|fish) ;; *) die "--shell: zsh | bash | fish" ;; esac
      shift 2 ;;
    --rc)
      rc="${2:-}"
      [ -n "$rc" ] || die "--rc: FILE required / 缺少文件路径"
      shift 2 ;;
    --uninstall) action=uninstall; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; exit 1 ;;
  esac
done

# --rc FILE.fish implies fish; otherwise fall back to the login shell.
# --rc 指定 .fish 文件时按 fish 处理，否则使用登录 shell。
if [ -z "$shell" ]; then
  case "$rc" in
    *.fish) shell=fish ;;
    ?*) shell=posix ;;
    *) shell=$(basename "${SHELL:-unknown}") ;;
  esac
fi

fish_dir="${XDG_CONFIG_HOME:-$HOME/.config}/fish"
case "$shell" in
  zsh) default_rc="${ZDOTDIR:-$HOME}/.zshrc" ;;
  bash)
    default_rc="$HOME/.bashrc"
    if [ "$(uname)" = Darwin ]; then
      # macOS terminals start login shells, which read only the first of these.
      # Creating .bash_profile would hide an existing .bash_login or .profile.
      # macOS 终端启动登录 shell，只读取其中第一个存在的文件。
      default_rc="$HOME/.bash_profile"
      for f in "$HOME/.bash_profile" "$HOME/.bash_login" "$HOME/.profile"; do
        if [ -f "$f" ]; then default_rc="$f"; break; fi
      done
    fi ;;
  fish) default_rc="$fish_dir/config.fish" ;;
  posix) default_rc='' ;;
  *) die "Unsupported shell: $shell. Use --shell zsh|bash|fish, or --rc FILE for another POSIX-style shell." \
         "暂不支持 ${shell}。请用 --shell zsh|bash|fish，其他兼容 POSIX 的 shell 可用 --rc FILE。" ;;
esac
rc="${rc:-$default_rc}"

script="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/claude_usage.py"

fish_block() {
  local quoted prefix=''
  # In fish single quotes, only \ and ' need escaping.
  quoted=$(printf '%s' "$script" | sed "s/[\\\\']/\\\\&/g")
  [ -z "$lang" ] || prefix="env CLAUDE_USAGE_LANG=$lang "
  printf '%s\n' "$BEGIN"
  cat <<EOF
function claude
  set -l script '$quoted'
  if test "\$argv[1]" = usage; and test -f "\$script"
    and begin; test (count \$argv) -eq 1; or string match -q -- '-*' "\$argv[2]"; end
    ${prefix}python3 "\$script" \$argv[2..-1]
  else
    command claude \$argv
  end
end
EOF
  printf '%s\n' "$END"
}

block() {
  if [ "$shell" = fish ]; then fish_block; return; fi
  local prefix=''
  [ -z "$lang" ] || prefix="CLAUDE_USAGE_LANG=$lang "
  printf '%s\n' "$BEGIN"
  printf '_claude_usage_script=%q\n' "$script"
  cat <<EOF
claude() {
  if [ "\${1:-}" = usage ] && [ -f "\$_claude_usage_script" ] &&
     { [ \$# -eq 1 ] || [ "\${2#-}" != "\$2" ]; }; then
    shift
    ${prefix}python3 "\$_claude_usage_script" "\$@"
  else
    command claude "\$@"
  fi
}
EOF
  printf '%s\n' "$END"
}

begins=0 ends=0
if [ -f "$rc" ]; then
  begins=$(grep -cFx "$BEGIN" "$rc" || true)
  ends=$(grep -cFx "$END" "$rc" || true)
fi
if [ "$begins" != "$ends" ] || [ "$begins" -gt 1 ]; then
  die "Damaged claude-usage block in $rc; fix it by hand. Nothing was changed." \
      "$rc 中的 claude-usage 标记不完整，请手动修复。未做任何修改。"
fi

# Config without our block / 去掉本工具代码块后的配置
rest=$(mktemp)
trap 'rm -f "$rest"' EXIT
if [ -f "$rc" ]; then
  awk -v b="$BEGIN" -v e="$END" '$0==b{skip=1} !skip{print} $0==e{skip=0}' "$rc" > "$rest"
fi

if [ "$action" = uninstall ]; then
  if [ "$begins" = 0 ]; then
    echo "Nothing to remove in $rc / $rc 中没有可移除的内容"
    exit 0
  fi
  cat "$rest" > "$rc"
  echo "Removed from $rc. Open a new terminal to apply. / 已从 $rc 移除，新开终端后生效。"
  exit 0
fi

command -v python3 >/dev/null || die "python3 is required / 需要 python3"

if grep -qE '^[[:space:]]*(function[[:space:]]+claude([[:space:](]|$)|claude[[:space:]]*\(\)|alias[[:space:]]+(-[^[:space:]]+[[:space:]]+)*claude[=[:space:]])' "$rest"; then
  conflict="$rc"
elif [ "$shell" = fish ] && [ -e "$fish_dir/functions/claude.fish" ]; then
  conflict="$fish_dir/functions/claude.fish"
else
  conflict=''
fi
if [ -n "$conflict" ]; then
  {
    echo "$conflict already defines a claude function or alias. Nothing was changed."
    echo "Remove it and rerun, or merge this in by hand:"
    echo "$conflict 已定义 claude 函数或别名，未做任何修改。请删除后重试，或手动合并以下内容："
    echo
    block
  } >&2
  exit 2
fi

# Write through the existing file so symlinked dotfiles stay symlinks.
# 写入原文件而不是替换它，保留软链接形式的配置。
new=$(cat "$rest"; printf x)
new=${new%x}
[ -z "$new" ] || [ "${new%$'\n'}" != "$new" ] || new="$new"$'\n'
mkdir -p "$(dirname "$rc")"
{ printf '%s' "$new"; block; } > "$rc"

echo "Installed in $rc / 已写入 $rc"
echo "Open a new terminal, then run / 新开终端后运行: claude usage"
