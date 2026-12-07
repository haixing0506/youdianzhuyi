# -*- coding: utf-8 -*-
import io

# 1) 推荐页样式：空态补充说明
p = 'pages/recommend/recommend.wxss'
t = io.open(p, encoding='utf-8').read()
if '.empty-tip' not in t:
    t += '''
.empty-tip { display:block; font-size:22rpx; color:#b3bcc9; margin-top:12rpx; line-height:1.6; }
'''
io.open(p, 'w', encoding='utf-8').write(t)
print('wxss ok')

# 2) S2 建库清单：补充 sync 与 12 景点说明
p = 'database/S2建库清单.md'
t = io.open(p, encoding='utf-8').read()
old = '> `action` 可选：`init` 只建集合、`seed` 只灌数据、`all` 两者都做。'
new = ('> `action` 可选：`init` 只建集合、`seed` 只灌数据、`all` 两者都做、**`sync` 只同步景点内容**'
       '（按 name 覆盖更新图片/标签/描述，已存在不重复插入）。\n'
       '> 内置 **12 个广州演示景点**（广州塔/沙面岛/陈家祠/越秀公园/白云山/北京路/上下九/珠江夜游/省博/石室/中山纪念堂/岭南印象园），'
       '图片取自 Wikimedia Commons，文件标题含景点名，字段 `imageCredit` 记录来源，答辩前可替换为实拍图。')
if old in t:
    t = t.replace(old, new, 1)
    io.open(p, 'w', encoding='utf-8').write(t)
    print('s2 doc ok')
else:
    print('s2 doc MISS')

# 3) 档案：S7 页说明 + initDatabase 描述
p = '小程序项目档案.md'
t = io.open(p, encoding='utf-8').read()
pairs = [
 ('  - S2✅：initDatabase（一键建 23 集合 + 演示数据，幂等；login 已内置集合自愈）',
  '  - S2✅：initDatabase（一键建 23 集合 + **12 个演示景点** + 演示美食 + 全量 poi_tags；`action=init|seed|all|sync`，按 name 幂等 upsert；图片取自 Wikimedia Commons 并记 imageCredit）'),
 ('| pages/recommend | AI 推荐页：意图条+双段渲染+推荐理由 | **已实现（S7）** | 先拉离线池（L2）再实时精排（有 Key 走 L1，无 Key 回落 L2）；badge 显示 AI生成/离线推荐 |',
  '| pages/recommend | AI 推荐页：意图条+三段兜底+推荐理由 | **已实现（S7）** | 缓存秒开 → 离线池(3s) → 精排(8s) → 本地 L2 兜底(getAttractions)；badge 显示 AI生成/离线推荐/离线推荐（本地）；标签已转中文名 |'),
]
for old, new in pairs:
    if old in t:
        t = t.replace(old, new, 1); print('archive OK', old[:22])
    else:
        print('archive MISS', old[:22])
io.open(p, 'w', encoding='utf-8').write(t)
print('done')
