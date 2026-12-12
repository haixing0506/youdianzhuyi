# -*- coding: utf-8 -*-
# 第二批：我的路线接 saveRoute + 意见反馈页
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def w(rel, content):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        f.write(content)
    print('WROTE', rel)

def patch(path, pairs):
    p = os.path.join(ROOT, path)
    t = open(p, encoding='utf-8').read()
    ok = 0
    for old, new in pairs:
        if old in t:
            t = t.replace(old, new, 1); ok += 1
        else:
            print('  MISS', path, '->', old[:48].replace('\n', ' '))
    open(p, 'w', encoding='utf-8').write(t)
    print('%-40s %d/%d' % (path, ok, len(pairs)))

# ---------------- 反馈页 ----------------
w('pages/feedback/feedback.js', '''const { callFunction } = require('../../utils/request');

Page({
  data: { content: '', contact: '', submitting: false, count: 0 },

  onInput(e) {
    const v = e.detail.value;
    this.setData({ content: v, count: v.length });
  },
  onContactInput(e) { this.setData({ contact: e.detail.value }); },

  async onSubmit() {
    const content = this.data.content.trim();
    if (!content) { wx.showToast({ title: '先写点内容吧', icon: 'none' }); return; }
    if (this.data.submitting) return;
    this.setData({ submitting: true });
    try {
      await callFunction('submitFeedback', { content, contact: this.data.contact.trim() });
      wx.showToast({ title: '已提交，感谢反馈', icon: 'success' });
      setTimeout(() => wx.navigateBack(), 800);
    } catch (e) {
      this.setData({ submitting: false });
    }
  }
});
''')
w('pages/feedback/feedback.json', '{ "enablePullDownRefresh": false }')
w('pages/feedback/feedback.wxml', '''<view class="fb">
  <view class="fb-head">
    <text class="fb-title">意见反馈</text>
    <text class="fb-sub">发现 bug、想要的功能，都可以告诉我们</text>
  </view>

  <view class="fb-card">
    <textarea class="fb-input" value="{{content}}" bindinput="onInput"
      placeholder="说说遇到的问题或建议（最多 300 字）" maxlength="300" />
    <view class="fb-count">{{count}}/300</view>
  </view>

  <view class="fb-card">
    <input class="fb-contact" value="{{contact}}" bindinput="onContactInput"
      placeholder="联系方式（选填，微信/QQ/邮箱）" maxlength="60" />
  </view>

  <view class="fb-btn {{submitting ? 'fb-loading' : ''}}" bindtap="onSubmit">
    {{submitting ? '提交中…' : '提交反馈'}}
  </view>

  <view class="fb-tip">提交内容会经过内容安全检测；我们会尽快处理。</view>
</view>
''')
w('pages/feedback/feedback.wxss', '''.fb { padding: 24rpx; }
.fb-head { margin-bottom: 20rpx; }
.fb-title { font-size: 40rpx; font-weight: 700; color: #1f2733; display: block; }
.fb-sub { font-size: 24rpx; color: #9aa3b2; margin-top: 8rpx; display: block; }
.fb-card { background: #fff; border-radius: 16rpx; padding: 20rpx; margin-bottom: 20rpx; box-shadow: 0 4rpx 14rpx rgba(0,0,0,.05); }
.fb-input { width: 100%; min-height: 220rpx; font-size: 28rpx; color: #1f2733; line-height: 1.7; }
.fb-count { text-align: right; font-size: 22rpx; color: #b3bcc9; margin-top: 8rpx; }
.fb-contact { font-size: 28rpx; color: #1f2733; }
.fb-btn { text-align: center; padding: 22rpx; border-radius: 44rpx; color: #fff; font-size: 30rpx;
  background: linear-gradient(135deg, #7c5cff, #13b5a6); }
.fb-loading { opacity: .7; }
.fb-tip { font-size: 22rpx; color: #b3bcc9; text-align: center; margin-top: 24rpx; }
''')

# ---------------- app.json 注册页面 ----------------
patch('app.json', [
 ('    "pages/favorites/favorites"',
  '    "pages/favorites/favorites",\n    "pages/feedback/feedback"')
])

# ---------------- mine 反馈入口 ----------------
patch('pages/mine/mine.js', [
 ("      wx.showModal({ title: '意见反馈', content: '反馈能力在后台管理阶段接入，敬请期待～', showCancel: false });",
  "      wx.navigateTo({ url: '/pages/feedback/feedback' });")
])

# ---------------- route 页：生成后保存到 routes ----------------
patch('pages/route/route.js', [
 ("    try {\n      // 第一段：几何排程（快，1s 内）",
  "    let finalData = null;\n    try {\n      // 第一段：几何排程（快，1s 内）"),
 ("        this.renderPlan(fast.data, 'offline', '离线行程');",
  "        this.renderPlan(fast.data, 'offline', '离线行程');\n        finalData = fast.data;"),
 ("        this.renderPlan(ai.data, lv, lv === 'ai' ? 'AI 行程' : '离线行程');",
  "        this.renderPlan(ai.data, lv, lv === 'ai' ? 'AI 行程' : '离线行程');\n        finalData = ai.data;"),
 ("    } catch (e) {\n      wx.showToast({ title: '生成失败，请重试', icon: 'none' });",
  "      if (finalData) await this.savePlan(finalData);\n    } catch (e) {\n      wx.showToast({ title: '生成失败，请重试', icon: 'none' });"),
 ("  onOpenDetail() {",
  """  // 写入 routes 集合（「我的路线」可见）；同一份行程不重复写
  async savePlan(data) {
    try {
      const spots = (data.items || []).filter((i) => i.type === 'spot');
      if (!spots.length) return;
      const sig = spots.map((s) => s._id).join(',') + '@' + this.data.startTime;
      if (this._savedSig === sig) return;
      const items = spots.map((i) => ({
        type: 'spot', name: i.name, location: i.location,
        arriveAt: i.arriveAt, stayMinutes: i.stayMinutes,
        order: i.order, reason: i.reason, refId: i._id
      }));
      const title = '广州一日游 ' + (this.data.startTime || '09:00') + ' 起';
      await callFunction('saveRoute', { title, date: '', items }, { showError: false });
      this._savedSig = sig;
    } catch (e) { /* 保存失败不影响展示 */ }
  },

  onOpenDetail() {""")
])

# ---------------- myRoutes：点击查看详情 ----------------
patch('pages/myRoutes/myRoutes.js', [
 ("  async load() {",
  """  onRouteTap(e) {
    const idx = Number(e.currentTarget.dataset.idx);
    const route = this.data.list[idx];
    if (!route) return;
    const items = (route.items || []).map((it, i) => ({
      type: 'spot',
      _id: it.refId || ('r' + i),
      name: it.name,
      location: it.location,
      arriveAt: it.arriveAt || '',
      stayMinutes: it.stayMinutes || 60,
      reason: it.reason || '',
      order: it.order || (i + 1),
      travelKm: 0
    }));
    const plan = {
      items,
      level: 'offline',
      levelText: '已保存路线',
      startTime: items.length ? items[0].arriveAt : '',
      totalKm: '—',
      endAt: items.length ? items[items.length - 1].arriveAt : ''
    };
    wx.setStorageSync('last_plan', plan);
    wx.navigateTo({ url: '/subpkgAi/aiPlanDetail/aiPlanDetail' });
  },

  async load() {""")
])
patch('pages/myRoutes/myRoutes.wxml', [
 ('<view class="route-card" wx:for="{{list}}" wx:key="_id">',
  '<view class="route-card" wx:for="{{list}}" wx:key="_id" bindtap="onRouteTap" data-idx="{{index}}">')
])

print('DONE')
