# -*- coding: utf-8 -*-
"""
「游点主意」小程序工程骨架生成器（S0/S1 脚手架）
生成：11 主包页 + 3 分包页 + 4 组件 + 31 云函数的四件套/双件套骨架。
核心配置与关键文件由后续手工覆盖（app.json/app.js/app.wxss/utils/pingModel）。
"""
import os

BASE = r'C:\Users\pengd\WorkBuddy\“游点主意”微信小程序项目开发'

TAB_PAGES = ['home', 'recommend', 'aiAssistant', 'route', 'mine']
MAIN_PAGES = TAB_PAGES + ['spotDetail', 'foodList', 'foodDetail', 'search', 'myRoutes', 'favorites']
SUB_PAGES = ['aiPlanDetail', 'preferenceGuide', 'preferenceSetting']  # 根目录 subpkgAi
COMPONENTS = ['intentPicker', 'poi-card', 'tag-wall', 'timeline']

CLOUD_FUNCS = [
    ('pingModel', 'S0 出网验证（成败开关）'),
    ('login', '用户登录/获取 openid'),
    ('savePreferences', '保存长期画像偏好'),
    ('createIntent', '创建短期意图会话'),
    ('expireIntent', '使短期意图过期'),
    ('getBanners', '首页轮播'),
    ('getAttractions', '景点列表/筛选'),
    ('getAttractionDetail', '景点详情+标签墙'),
    ('getFoods', '附近美食列表（忌口过滤）'),
    ('searchAttractions', '模糊/语义搜索'),
    ('getHotKeywords', '热门搜索词'),
    ('recordBrowse', '记录浏览行为（回写画像）'),
    ('submitComment', '发表评论（msgSecCheck）'),
    ('deleteComment', '删除评论'),
    ('toggleCollect', '收藏/取消'),
    ('toggleLike', '点赞/取消（回写画像）'),
    ('submitFeedback', '提交反馈'),
    ('saveRoute', '保存路线'),
    ('getMyRoutes', '我的路线列表'),
    ('aiGateway', 'AI 统一出口（密钥/限流/降级/日志）'),
    ('recommendRefresh', '离线推荐池刷新'),
    ('rerankLive', '实时两段精排'),
    ('recommendFallback', 'L2 标签加权降级'),
    ('planRouteAI', 'AI 行程规划（骨架+全量两段）'),
    ('planRouteFallback', 'L2 几何路线兜底'),
    ('nlSearch', '自然语言搜索'),
    ('knowledgeBuild', '知识库切片构建'),
    ('knowledgeSearch', '知识库混合召回 RAG'),
    ('aiSpotBrief', '景点 AI 一句话简介'),
    ('adminTagOps', '后台标签库运维（含 seed）'),
    ('adminKbOps', '后台知识库运维'),
]

PAGE_TODO = {
    'home': 'S4 首页：轮播/分类/瀑布流/AI入口/今天想去',
    'recommend': 'S7 推荐页：意图标签条 + 结果流（核心）',
    'aiAssistant': 'S6 AI 助手：本站知识 RAG 对话',
    'route': 'S8 路线规划：想去清单+意图采集+双视图（核心演示）',
    'mine': 'S3 个人中心九宫格',
    'spotDetail': 'S4 景点详情：标签墙+评论+map',
    'foodList': 'S4 附近美食汇总（忌口过滤 P0）',
    'foodDetail': 'S4 美食详情',
    'search': 'S4 模糊搜索+语义搜索(P1)',
    'myRoutes': 'S5 我的路线',
    'favorites': 'S5 收藏列表',
    'aiPlanDetail': 'S8 AI 行程详情：地图途径点+时间轴（核心演示）',
    'preferenceGuide': 'S3 偏好向导 4 步（≤40s，可"以后再说"）',
    'preferenceSetting': 'S3 偏好设置',
}

COMP_TODO = {
    'intentPicker': '短期意图弹层（推荐页/路线页复用，3 秒可选完）',
    'poi-card': '推荐/列表通用卡片（图+标签胶囊+命中说明+AI推荐语）',
    'tag-wall': '标签墙（彩色胶囊，点击筛选同类）',
    'timeline': '行程时间轴（每站：名称/到达/停留/理由）',
}


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)
    print('  +', path)


def gen_page(name, sub=False):
    d = 'subpkgAi' if sub else 'pages'
    p = os.path.join(BASE, d, name)
    todo = PAGE_TODO.get(name, '')
    write(os.path.join(p, name + '.js'),
          "// %s/%s/%s.js\n// 阶段：%s\nPage({\n  data: {},\n  onLoad() {},\n  onShow() {}\n});\n" % (d, name, name, todo))
    write(os.path.join(p, name + '.json'), '{\n  "usingComponents": {}\n}\n')
    write(os.path.join(p, name + '.wxml'),
          "<!-- %s/%s/%s.wxml -->\n<view class=\"page %s\">\n  <view class=\"ph\">%s（骨架 · 待实现）</view>\n</view>\n" % (d, name, name, name, todo))
    write(os.path.join(p, name + '.wxss'),
          "/* %s/%s/%s.wxss */\n.ph{ padding: 48rpx; color:#8a94a6; text-align:center; font-size:28rpx; }\n" % (d, name, name))


def gen_component(name):
    p = os.path.join(BASE, 'components', name)
    todo = COMP_TODO.get(name, '')
    write(os.path.join(p, name + '.js'),
          "// components/%s/%s.js\n// 组件：%s\nComponent({\n  options: { multipleSlots: true },\n  properties: {},\n  data: {},\n  methods: {}\n});\n" % (name, name, todo))
    write(os.path.join(p, name + '.json'), '{\n  "component": true,\n  "usingComponents": {}\n}\n')
    write(os.path.join(p, name + '.wxml'),
          "<!-- components/%s/%s.wxml -->\n<view class=\"%s\">%s（骨架）</view>\n" % (name, name, name, todo))
    write(os.path.join(p, name + '.wxss'), "/* components/%s/%s.wxss */\n.%s{}\n" % (name, name, name))


def gen_cloud(name, desc):
    p = os.path.join(BASE, 'cloudfunctions', name)
    write(os.path.join(p, 'package.json'),
          "{\n  \"name\": \"%s\",\n  \"version\": \"1.0.0\",\n  \"description\": \"%s\",\n  \"main\": \"index.js\",\n  \"dependencies\": {\n    \"wx-server-sdk\": \"latest\"\n  }\n}\n" % (name, desc))
    write(os.path.join(p, 'index.js'),
          "// cloudfunctions/%s/index.js\n// %s\nconst cloud = require('wx-server-sdk');\n"
          "cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });\nconst db = cloud.database();\n\n"
          "// TODO：实现 %s\nexports.main = async (event, context) => {\n"
          "  const { OPENID } = cloud.getWXContext();\n"
          "  return { code: 0, data: null, message: 'ok',\n"
          "    meta: { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false } };\n};\n" % (name, desc, desc))


if __name__ == '__main__':
    print('== generating pages ==')
    for n in MAIN_PAGES:
        gen_page(n, sub=False)
    for n in SUB_PAGES:
        gen_page(n, sub=True)
    print('== generating components ==')
    for n in COMPONENTS:
        gen_component(n)
    print('== generating cloud functions ==')
    for n, d in CLOUD_FUNCS:
        gen_cloud(n, d)
    print('DONE')
