# 数据库 Schema（S2 基线 · 23 集合）

> 权限总原则：**前端不拥有任何集合写权限**，全部写操作走云函数；openid 由 `cloud.getWXContext()` 服务端获取。
> 索引在「云开发控制台 → 数据库 → 集合 → 索引管理」创建（云函数 SDK 无法直接建索引）。
> 集合在首次写入或控制台手动创建。本文件为落地基线，与《构建方案》第三节一致。

## 集合分组

| 组 | 集合 |
|---|---|
| 继承（8） | users、categories、attractions、foods、comments、collections、likes、routes |
| 浏览反馈（4） | browseHistory、searchHistory、feedbacks、banners |
| 标签体系（2） | tag_library、poi_tags |
| 双画像（2） | user_profiles、intent_sessions |
| AI 资产（7） | ai_recommend_pool、ai_plans、knowledge_chunks、llm_call_logs、prompt_templates、waypoints、waypoint_packs |

## 字段设计（关键字段）

### users
`_id`(自动) `openid` `unionid?` `nickname` `avatarUrl` `role`(user|admin) `status`(active|banned) `createdAt` `lastLoginAt`

### categories
`_id` `name` `icon` `sort` `status`(online|offline)

### attractions（景点，核心）
`_id` `name` `categoryId` `city` `address` `location`{latitude,longitude} `images[]` `ticketPrice` `openHours` `rating` `status`(online|offline) `tags[]`(已确认) `desc` `createdAt`

### foods（美食）
`_id` `name` `shopName` `categoryId` `location` `images[]` `priceLevel` `rating` `status` `tags[]` `desc`

### comments
`_id` `attractionId` `userId` `openid` `content` `rating` `status`(normal|deleted|blocked) `createTime`
> 类图曾误写主键 `commentid`，正确为 `commentId` 业务字段；集合主键统一 `_id`。

### collections / likes
`_id` `userId` `targetType`(attraction|food|route) `targetId` `createTime`

### routes（用户路线）
`_id` `userId` `title` `date` `items[]`(waypoint 引用) `status` `createdAt`

### browseHistory / searchHistory
`_id` `userId` `targetType` `targetId` `createTime` / `_id` `userId` `keyword` `createTime`

### feedbacks
`_id` `userId` `content` `contact?` `status` `createTime`

### banners
`_id` `image` `link` `sort` `status`

### tag_library（6 维度种子 ≥60）
`_id` `code`(ACT.01) `name` `dimension`(ACT|THM|MOOD|TASTE|CONS|TIME) `taboo`(bool) `createdAt`
> 种子数据见 `cloudfunctions/adminTagOps/seedData.js`，由 adminTagOps(action=seed) 导入。

### poi_tags（POI 打标，AI 建议需确认）
`_id` `poiType`(attraction|food) `poiId` `tagCode` `confirmed`(bool) `source`(human|ai) `weight`

### user_profiles（长期画像）
`_id` `openid` `tags{}`(维度→权重) `weights{}` `updatedAt`
> 行为回写：收藏 +0.6、点赞 +0.3、浏览 +0.1，30 天半衰，上限 1.5。

### intent_sessions（短期意图，TTL 24h）
`_id` `openid` `tags[]` `city?` `expireAt` `createdAt`

### ai_recommend_pool（离线池，TTL 12h）
`_id` `openid` `scene`(home|recommend|route) `items[]` `expireAt` `createdAt`

### ai_plans（AI 行程方案）
`_id` `openid` `title` `date` `waypointPackId` `skeleton` `full` `level` `createTime`

### knowledge_chunks（RAG 知识库）
`_id` `poiType` `poiId` `content` `embedding[]`(向量) `bm25?` `createdAt`
> 混合召回：向量 0.6 + BM25 0.4。

### llm_call_logs（成本/监控）
`_id` `openid` `function` `model` `promptTokens` `completionTokens` `latencyMs` `level` `success` `createTime`

### prompt_templates（带版本）
`_id` `key`(rerank|planRoute) `version` `content` `createdAt`

### waypoints / waypoint_packs
`waypoints`: `_id` `name` `location` `stayMinutes` `arriveAt` `reason` `order`
`waypoint_packs`: `_id` `waypoints[]`(引用) `city` `date` `createdAt`

## 必建索引（查询热点）

| 集合 | 索引 | 场景 |
|---|---|---|
| attractions | categoryId+status | 分类筛选 |
| attractions | status | 上架过滤 |
| poi_tags | poiType+poiId | 取某 POI 标签墙 |
| poi_tags | tagCode | 倒排召回 |
| intent_sessions | openid+expireAt | 取当前有效意图 |
| ai_recommend_pool | openid+scene+expireAt | 取离线池 |
| comments | attractionId+createTime | 景点评论流 |
| knowledge_chunks | poiType+poiId | 知识召回 |
| knowledge_chunks | embedding(向量索引) | 语义检索 |
| users | openid(唯一) | 登录查找 |

## 安全规则（参考，控制台配置）

- 读：除 banners/categories/attractions/foods/tag_library/knowledge_chunks 等公开只读集合可设「所有用户可读」外，含用户隐私的集合（users/user_profiles/intent_sessions/routes/collections/likes/browseHistory/searchHistory/feedbacks/ai_*）一律**仅创建者可读写**。
- 写：全部集合前端写权限关闭（设为 false），只走云函数。
- 切勿将任何集合设为完全开放 `true`。

## 落地步骤（S2）

1. 控制台创建上述 23 个集合（首次写入也可自动建，但索引需手动）。
2. 为每个集合配置权限与索引（见上）。
3. 调用 `adminTagOps(action=seed)` 导入标签种子（管理员 openid 需配 `ADMIN_OPENIDS`）。
4. 导入 categories / banners 基础数据（运营后台或一次性脚本）。
