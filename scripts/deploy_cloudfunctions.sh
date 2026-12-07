#!/usr/bin/env bash
# 批量部署云函数到微信云开发（可选，需开启开发者工具服务端口）
# 用法：
#   bash scripts/deploy_cloudfunctions.sh              # 部署全部
#   bash scripts/deploy_cloudfunctions.sh login        # 只部署指定函数
#   CLI="/c/Program Files (x86)/Tencent/微信web开发者工具/cli.bat" bash scripts/deploy_cloudfunctions.sh

set -u
ENV_ID="${ENV_ID:-cloud1-d2gd3ru2q8c54ac31}"
PROJ_DIR="$(cd "$(dirname "$0")/.." && pwd)"

# 依次尝试常见安装路径
if [ -z "${CLI:-}" ]; then
  for c in \
    "/c/Program Files (x86)/Tencent/微信web开发者工具/cli.bat" \
    "/c/Program Files/Tencent/微信web开发者工具/cli.bat" \
    "/d/Program Files (x86)/Tencent/微信web开发者工具/cli.bat"; do
    if [ -f "$c" ]; then CLI="$c"; break; fi
  done
fi

if [ -z "${CLI:-}" ] || [ ! -f "$CLI" ]; then
  echo "✗ 未找到 cli.bat。请用右键「上传并部署」逐个上传，或设置 CLI=<路径>。"
  echo "  也请确认开发者工具「设置 → 安全设置」已开启服务端口。"
  exit 1
fi

echo "环境: $ENV_ID"
echo "项目: $PROJ_DIR"

if [ "$#" -gt 0 ]; then
  FUNCS="$*"
else
  FUNCS=""
  for d in "$PROJ_DIR"/cloudfunctions/*/; do
    name="$(basename "$d")"
    [ -f "$d/index.js" ] && FUNCS="$FUNCS $name"
  done
fi

fail=0
for name in $FUNCS; do
  echo "→ 部署 $name"
  if "$CLI" cloud functions deploy --e "$ENV_ID" --n "$name" --r --project "$PROJ_DIR"; then
    echo "  ✓ $name"
  else
    echo "  ✗ $name 失败"
    fail=$((fail+1))
  fi
done

if [ "$fail" -eq 0 ]; then echo "全部完成"; else echo "有 $fail 个失败，请改用右键上传"; fi
exit "$fail"
