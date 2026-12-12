# -*- coding: utf-8 -*-
import io

# ---- 体检报告：记录已修 ----
p = 'docs/项目体检报告.md'
t = io.open(p, encoding='utf-8').read()
block = '''
---

## 修复进展（2026-12-12 第一批已修）

| 编号 | 问题 | 状态 | 修法落点 |
|---|---|---|---|
| P0-1 | 忌口过滤失效 | ✅ 已修 | `getAttractions`/`getFoods` 新增 `deriveTaboo()`：客户端没传时服务端自查画像∩标签库；前端改用 `tabooOf()` 统一按编码处理 |
| P1-6 | 收藏/点赞状态不初始化 | ✅ 已修 | `getAttractionDetail` 返回 `isCollected/isLiked`；详情页初始化这两个状态 |
| P1-7 | 分类点击没数据 | ✅ 已修 | `initDatabase` 给 12 景点补 `cat` 并在建库时写入 `categoryId`；首页分类改为就地筛选景点（再点取消） |
| P2-11 | 意图弹层取消事件名不匹配 | ✅ 已修 | 页面 `bind:cancel` → `bind:close`；组件补 `scene` property |

> 待重新部署：`getAttractions`、`getFoods`、`getAttractionDetail`、`initDatabase`，并执行一次 `initDatabase({"action":"sync"})` 回填 categoryId。
'''
if '修复进展（2026-12-12' not in t:
    t = t.replace('---\n\n## 一、完成度总览', block + '\n---\n\n## 一、完成度总览', 1)
    io.open(p, 'w', encoding='utf-8').write(t)
    print('report updated')

# ---- 档案：待办打勾 ----
p = '小程序项目档案.md'
t = io.open(p, encoding='utf-8').read()
reps = [
 ('- [ ] S9 后台管理（aiSpotBrief / adminKbOps，实训可精简）',
  '- [ ] S9 后台管理（aiSpotBrief / adminKbOps，实训可精简）\n'
  '- [x] **2026-12-12 体检第一批修复**：忌口服务端兜底 / 收藏点赞态初始化 / 景点分类回填 + 首页就地筛选 / 意图弹层事件名'),
]
for old, new in reps:
    if old in t:
        t = t.replace(old, new, 1); print('archive ok')
    else:
        print('archive MISS')
io.open(p, 'w', encoding='utf-8').write(t)
