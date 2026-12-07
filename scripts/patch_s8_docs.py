# -*- coding: utf-8 -*-
import io

p = '小程序项目档案.md'
lines = io.open(p, encoding='utf-8').read().split('\n')

# 头部说明
lines[3] = ('> 最后更新：2026-12-05（**S8 行程规划实现完成**：planRouteFallback（几何最近邻+午餐/站数硬约束）/ '
            'planRouteAI（AI 选点 + 服务端排程 + 白名单 + 失败回落）/ nlSearch（规则版）/ timeline 组件 / '
            'route 页（想去清单+双视图）/ aiPlanDetail 页；详情页新增「加入路线」。无 Key 全程 L2，符合零成本约束）')

t = '\n'.join(lines)

reps = [
 ('| pages/route | 路线规划：想去清单+意图采集+双视图 | 已建骨架 | TabBar，核心演示项；S8 |',
  '| pages/route | 路线规划：想去清单+出发时间+列表/地图双视图 | **已实现（S8）** | 先 planRouteFallback 秒出，再 planRouteAI 精排；无 Key 自动离线 |'),
 ('| 分包 subpkgAi/aiPlanDetail | AI 行程详情 | 已建骨架 | 核心演示项；S8 |',
  '| 分包 subpkgAi/aiPlanDetail | 行程详情：地图途径点+时间轴 | **已实现（S8）** | 读 last_plan 缓存渲染，支持分享 |'),
 ('| components/tag-wall / poi-card / timeline | 标签墙/推荐卡片/时间轴 | 已建骨架 | S7/S8 抽组件复用 |',
  '| components/timeline | 时间轴（时间/停留/理由/距离） | **已实现（S8）** | route 与 aiPlanDetail 复用 |\n| components/tag-wall / poi-card | 标签墙/推荐卡片 | 已建骨架 | 当前页面用内联样式，后续可抽 |'),
 ('  - 骨架桩（S6/S8/S9）：planRouteAI / planRouteFallback / nlSearch / knowledgeBuild / knowledgeSearch / aiSpotBrief / adminKbOps',
  '  - S8✅：planRouteFallback（最近邻排序 + 步行/公交时长 + 午餐窗口 + 单日≤8站）/ planRouteAI（AI 选点理由 + 服务端排程 + poiId 白名单 + 失败回落 L2）/ nlSearch（12 条规则关键词→标签）\n'
  '  - 骨架桩（S6/S9）：knowledgeBuild / knowledgeSearch / aiSpotBrief / adminKbOps'),
 ('- [ ] **S8 AI 行程规划（计划 11-23 已过期）**：planRouteAI / planRouteFallback / nlSearch + route / aiPlanDetail 页',
  '- [x] **S8 行程规划代码完成**：3 云函数 + timeline 组件 + route/aiPlanDetail 页 + 详情页「加入路线」；无 Key 时 L2 几何排程可完整演示'),
 ('- [ ] **S6 aiGateway + 知识库（下一步）**：knowledgeBuild / knowledgeSearch / aiGateway + aiAssistant 页面',
  '- [ ] **S6 知识库（下一步）**：knowledgeBuild / knowledgeSearch + aiAssistant 页面（aiGateway 已随 S7 完成）'),
]
for old, new in reps:
    if old in t:
        t = t.replace(old, new, 1); print('OK', old[:24])
    else:
        print('MISS', old[:24])

if '行程规划模板' not in t:
    t = t.replace('| **推荐链路模板** | 2026-12-03 | +S7 aiGateway/L2/L1 精排 + recommend 页（无 Key 可离线演示） | ✅ 当前最新基线 |',
                  '| 推荐链路模板 | 2026-12-03 | +S7 aiGateway/L2/L1 精排 + recommend 页 | ✅ |\n'
                  '| **行程规划模板** | 2026-12-05 | +S8 几何排程/AI 选点/时间轴/双视图（无 Key 可离线演示） | ✅ 当前最新基线 |')

io.open(p, 'w', encoding='utf-8').write(t)
print('archive written')
