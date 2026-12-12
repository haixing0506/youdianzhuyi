# -*- coding: utf-8 -*-
import io

# ---- 体检报告：第二批 ----
p = 'docs/项目体检报告.md'
t = io.open(p, encoding='utf-8').read()
old = '> 待重新部署：`getAttractions`、`getFoods`、`getAttractionDetail`、`initDatabase`，并执行一次 `initDatabase({"action":"sync"})` 回填 categoryId。'
add = old + '''

### 第二批（2026-12-12 已修）

| 编号 | 问题 | 状态 | 修法落点 |
|---|---|---|---|
| P1-4 | 我的路线永远空 | ✅ 已修 | route 页生成后调用 `saveRoute` 写入 `routes`（同一份行程去重）；`myRoutes` 点击可看地图+时间轴详情 |
| P1-5 | 意见反馈是假入口 | ✅ 已修 | 新增 `pages/feedback` 页面，接 `submitFeedback`（含 300 字限制与内容安全）；mine 入口跳转真实页面 |
| P2-11 | 标签选中态不显示 | ✅ 已修 | WXML 不支持 `indexOf`，改预计算 `selMap/currentMap`（intentPicker / 偏好向导 / 偏好设置） |
| — | 偏好设置点击无反应 | ✅ 已修 | `data-needprofile` → `data-need-profile`（dataset 键小写化） |
'''
if '第二批（2026-12-12 已修）' not in t:
    t = t.replace(old, add, 1)
    io.open(p, 'w', encoding='utf-8').write(t)
    print('report updated')

# ---- 档案：页面与待办 ----
p = '小程序项目档案.md'
t = io.open(p, encoding='utf-8').read()
reps = [
 ('| pages/myRoutes | 我的路线列表 | **已实现（S5）** | 调 getMyRoutes |',
  '| pages/myRoutes | 我的路线列表 + 点击看详情 | **已实现（S5）** | 读 getMyRoutes；route 页生成后自动 saveRoute；详情复用 aiPlanDetail |'),
 ('| pages/favorites | 收藏列表（景点/美食双 Tab） | **已实现（S5）** | 调 getFavorites |',
  '| pages/favorites | 收藏列表（景点/美食双 Tab） | **已实现（S5）** | 调 getFavorites |\n| pages/feedback | 意见反馈（300 字 + 联系方式） | **已实现（S5）** | 接 submitFeedback，含 msgSecCheck |'),
 ('- [x] **2026-12-12 体检第一批修复**：忌口服务端兜底 / 收藏点赞态初始化 / 景点分类回填 + 首页就地筛选 / 意图弹层事件名',
  '- [x] **2026-12-12 体检第一批修复**：忌口服务端兜底 / 收藏点赞态初始化 / 景点分类回填 + 首页就地筛选 / 意图弹层事件名\n'
  '- [x] **2026-12-12 体检第二批修复**：我的路线接 saveRoute + 详情 / 意见反馈页 / 标签选中态（WXML 不支持 indexOf）/ 偏好设置 dataset 键')
]
for old, new in reps:
    if old in t:
        t = t.replace(old, new, 1); print('archive ok')
    else:
        print('archive MISS', old[:24])
io.open(p, 'w', encoding='utf-8').write(t)
