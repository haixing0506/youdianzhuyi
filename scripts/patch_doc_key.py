# -*- coding: utf-8 -*-
import io

p = 'docs/环境配置与起步.md'
t = io.open(p, encoding='utf-8').read()

add = '''
---

## 9. 怎么填自己的 DeepSeek API Key（2026-12-12 补充）

### 先搞清楚填哪
全项目只有 **2 个云函数**直接读 Key：

| 云函数 | 作用 | 是否必须 |
|---|---|---|
| `aiGateway` | 所有 AI 功能的统一出口（推荐精排、行程选点、AI 助手） | ✅ 必填 |
| `pingModel` | 出网连通性测试（S0 验证用） | 可选，想测就填 |

`rerankLive` / `planRouteAI` 是通过 `cloud.callFunction('aiGateway')` 调模型的，**不需要单独配**。

### 正式步骤（云开发控制台）
1. 微信开发者工具 →「云开发」→ 打开**云开发控制台（网页）**
2. 左侧「云函数」→ 点 `aiGateway`
3. 切到「**配置**」（部分版本叫「版本与配置」）→「**环境变量**」→ 新增：
   - 键：`DEEPSEEK_API_KEY`
   - 值：`sk-你的新key`
4. 同一页把「**超时时间**」改为 **20 秒**（内部调用就要 8s，默认 3s 必超时）
5. 保存（会自动重部署/重启函数）
6. 想验证出网：同样给 `pingModel` 配 `DEEPSEEK_API_KEY`，云端测试 `{}`，返回 `code:0` 即通

### 可选环境变量
| 变量 | 默认 | 说明 |
|---|---|---|
| `LLM_BASE_URL` | `https://api.deepseek.com` | 换 OpenAI 兼容端点 |
| `LLM_MODEL` | `deepseek-chat` | 模型名 |
| `AI_DAILY_LIMIT` | `20` | 每人每日调用上限（防超支，建议保持 20） |

### 三条安全铁律
1. **绝不写进代码/前端/仓库**：只存云函数环境变量（`.gitignore` 已排除本地私有配置）
2. **不要在聊天/文档里贴明文 Key**：贴过就视为泄露，去 DeepSeek 后台删除重建
3. 关闭或更换时，删掉环境变量即可，代码会自动降级到 L2 离线模式

### 填完怎么验证（依次看三处）
| 位置 | 预期 |
|---|---|
| `pingModel` 云端测试 | `code:0, data.reply:'ok'` |
| 推荐页 badge | 从「离线推荐」变成「AI 生成」（有推荐理由更像人话） |
| AI 助手回答 badge | 从「站内资料」变成「AI 生成」 |

### 成本提示（零成本约束下）
- DeepSeek 按量计费很便宜，但**不是免费**；建议只充少量（如 ¥5）够答辩演示
- `AI_DAILY_LIMIT=20` 会在超限时自动转离线，不会无限烧钱
- 答辩演示完可以把 `DEEPSEEK_API_KEY` 删掉，功能仍可用（离线模式）
'''

if '## 9. 怎么填自己的 DeepSeek API Key' not in t:
    t = t + add
    io.open(p, 'w', encoding='utf-8').write(t)
    print('doc added')
else:
    print('already')
