# -*- coding: utf-8 -*-
import os, json

BASE = r'C:\Users\pengd\WorkBuddy\“游点主意”微信小程序项目开发'

app = json.load(open(os.path.join(BASE, 'app.json'), encoding='utf-8'))

problems = []

def check_page(p):
    for ext in ('js', 'json', 'wxml', 'wxss'):
        f = os.path.join(BASE, p + '.' + ext)
        if not os.path.exists(f):
            problems.append('缺失页面文件: ' + p + '.' + ext)

for p in app['pages']:
    check_page(p)

for sp in app['subpackages']:
    root = sp['root']
    for p in sp['pages']:
        check_page(os.path.join(root, p).replace('\\', '/'))

# 云函数齐套
cf_root = os.path.join(BASE, 'cloudfunctions')
expected = ['pingModel','login','savePreferences','createIntent','expireIntent','getBanners','getAttractions','getAttractionDetail','getFoods','searchAttractions','getHotKeywords','recordBrowse','submitComment','deleteComment','toggleCollect','toggleLike','submitFeedback','saveRoute','getMyRoutes','aiGateway','recommendRefresh','rerankLive','recommendFallback','planRouteAI','planRouteFallback','nlSearch','knowledgeBuild','knowledgeSearch','aiSpotBrief','adminTagOps','adminKbOps']
for name in expected:
    d = os.path.join(cf_root, name)
    if not os.path.isdir(d):
        problems.append('缺失云函数目录: ' + name); continue
    if not os.path.exists(os.path.join(d, 'index.js')):
        problems.append('缺失 index.js: ' + name)
    if not os.path.exists(os.path.join(d, 'package.json')):
        problems.append('缺失 package.json: ' + name)

# 统计
n_pages = len(app['pages']) + sum(len(sp['pages']) for sp in app['subpackages'])
n_cf = len([d for d in os.listdir(cf_root) if os.path.isdir(os.path.join(cf_root, d))])

print('主包页:', len(app['pages']))
print('分包页:', sum(len(sp['pages']) for sp in app['subpackages']))
print('页面总数:', n_pages)
print('云函数数:', n_cf, '(期望', len(expected), ')')
print('tabBar 项:', len(app['tabBar']['list']))
print('分包 preloadRule:', list(app['preloadRule'].keys()))
print('---')
if problems:
    print('发现问题:')
    for x in problems:
        print('  ✗', x)
else:
    print('✓ 全部校验通过：页面/分包/云函数齐套')
