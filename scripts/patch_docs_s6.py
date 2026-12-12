# -*- coding: utf-8 -*-
import io

# ---- 档案 ----
p = '小程序项目档案.md'
t = io.open(p, encoding='utf-8').read()
t = t.split('\n')
t[3] = ('> 最后更新：2026-12-12（**S6 AI 助手 + 知识库实现完成**：knowledgeBuild 切片构建（中文二元组分词）/ '
        'knowledgeSearch 关键词打分召回 / aiAssistant 对话页（有 Key 走 aiGateway 润色，无 Key 用站内资料直答并给景点跳转））')
t = '\n'.join(t)

reps = [
 ('| pages/aiAssistant | AI 助手对话 | 已建骨架 | TabBar；S6 |',
  '| pages/aiAssistant | AI 助手对话（站内知识问答） | **已实现（S6）** | 先 knowledgeSearch 召回，再 aiGateway 润色；无 Key 用资料直答，可跳景点详情 |'),
 ('  - S8✅：planRouteFallback',
  '  - S6✅：knowledgeBuild（图谱切片：名称/城市/地址/描述/标签 → tokens）/ knowledgeSearch（中文二元组 + 标题加权打分，无需向量服务）\n  - S8✅：planRouteFallback'),
 ('  - 骨架桩（S6/S9）：knowledgeBuild / knowledgeSearch / aiSpotBrief / adminKbOps',
  '  - 骨架桩（S9）：aiSpotBrief / adminKbOps'),
 ('- [ ] **S6 知识库（下一步）**：knowledgeBuild / knowledgeSearch + aiAssistant 页面（aiGateway 已随 S7 完成）',
  '- [x] **S6 知识库 + AI 助手完成**：knowledgeBuild / knowledgeSearch / aiAssistant 页（零成本可用，无需向量服务）'),
]
for old, new in reps:
    if old in t:
        t = t.replace(old, new, 1); print('archive ok')
    else:
        print('archive MISS', old[:26])

if '知识库模板' not in t:
    t = t.replace('| **行程规划模板** | 2026-12-05 | +S8 几何排程/AI 选点/时间轴/双视图（无 Key 可离线演示） | ✅ 当前最新基线 |',
                  '| 行程规划模板 | 2026-12-05 | +S8 几何排程/AI 选点/时间轴/双视图 | ✅ |\n'
                  '| **知识库模板** | 2026-12-12 | +S6 知识切片/召回 + AI 助手对话页（无 Key 直答） | ✅ 当前最新基线 |')
io.open(p, 'w', encoding='utf-8').write(t)

# ---- 体检报告 ----
p = 'docs/项目体检报告.md'
t = io.open(p, encoding='utf-8').read()
old = '| — | 偏好设置点击无反应 | ✅ 已修 | `data-needprofile` → `data-need-profile`（dataset 键小写化） |'
new = old + '''
| P1-8 | AI 助手整页骨架 | ✅ 已修 | 新增 `knowledgeBuild`（切片+分词）、`knowledgeSearch`（打分召回）、`aiAssistant` 对话页（AI 润色 / 资料直答双模式） |
'''
if 'P1-8 整页骨架' not in t and 'P1-8 | AI 助手整页骨架' not in t:
    t = t.replace(old, new, 1)
    io.open(p, 'w', encoding='utf-8').write(t)
    print('report ok')
else:
    print('report already')
