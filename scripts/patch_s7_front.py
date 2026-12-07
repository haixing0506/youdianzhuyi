# -*- coding: utf-8 -*-
import io

def patch(path, pairs):
    t = io.open(path, encoding='utf-8').read()
    ok = 0
    for old, new in pairs:
        if old in t:
            t = t.replace(old, new, 1); ok += 1
        else:
            print('  MISS ->', old[:50].replace('\n', ' '))
    io.open(path, 'w', encoding='utf-8').write(t)
    print(path, 'applied', ok, '/', len(pairs))

# 1) tagOptions 增加编码→名称映射
patch('utils/tagOptions.js', [
 ("module.exports = { ACT, THM, MOOD, TASTE, TIME };",
  """const ALL = ACT.concat(THM, MOOD, TASTE, TIME);

const CODE_NAME = {};
ALL.forEach((t) => { CODE_NAME[t.code] = t.name; });

function namesOf(codes) {
  const arr = Array.isArray(codes) ? codes : (codes ? [codes] : []);
  return arr.map((c) => CODE_NAME[c] || c);
}

module.exports = { ACT, THM, MOOD, TASTE, TIME, ALL, CODE_NAME, namesOf };""")
])

# 2) foodList 标签编码→名称
patch('pages/foodList/foodList.js', [
 ("const { ensureLogin } = require('../../utils/auth');",
  "const { ensureLogin } = require('../../utils/auth');\nconst { namesOf } = require('../../utils/tagOptions');"),
 ("""      const d = r.data || { list: [], hasMore: false };
      const list = reset ? d.list : this.data.list.concat(d.list);""",
  """      const d = r.data || { list: [], hasMore: false };
      const raw = reset ? d.list : this.data.list.concat(d.list);
      const list = raw.map((f) => Object.assign({}, f, { tagNames: namesOf(f.tags) }));""")
])

patch('pages/foodList/foodList.wxml', [
 ('<text wx:for="{{item.tags}}" wx:for-item="tg" wx:key="*this" class="ftag">{{tg}}</text>',
  '<text wx:for="{{item.tagNames}}" wx:for-item="tg" wx:key="*this" class="ftag">{{tg}}</text>')
])

# 3) recommend 页：换一批传 excludeIds + 本地兜底轮换
patch('pages/recommend/recommend.js', [
 ("""  async refresh(isFirst) {
    if (this.data.refreshing) return;
    this.setData({ refreshing: true, loading: isFirst });""",
  """  async refresh(isFirst) {
    if (this.data.refreshing) return;
    const prevIds = this.data.items.map((i) => i._id);
    const excludeIds = isFirst ? [] : prevIds;
    this.setData({ refreshing: true, loading: isFirst });"""),
 ("""      const pool = await callFunction('recommendRefresh', { scene: 'recommend' }, { showError: false })""",
  """      const pool = await callFunction('recommendRefresh', { scene: 'recommend', excludeIds }, { showError: false })"""),
 ("""      const live = await callFunction('rerankLive', { scene: 'recommend' }, { showError: false, timeout: 12000 })""",
  """      const live = await callFunction('rerankLive', { scene: 'recommend', excludeIds }, { showError: false, timeout: 12000 })"""),
 ("""      this.loadIntentNames();
    } catch (e) {""",
  """      // 候选过少时服务端排序可能不变，本地轮换保证「换一批」有变化
      const curIds = this.data.items.map((i) => i._id);
      if (!isFirst && curIds.length > 1 && curIds.join(',') === prevIds.join(',')) {
        this.setData({ items: this.data.items.slice(1).concat(this.data.items.slice(0, 1)) });
      }
      this.loadIntentNames();
    } catch (e) {""")
])

patch('pages/recommend/recommend.wxml', [
 ('<text class="tag" wx:for="{{item.tags}}" wx:for-item="tg" wx:key="*this">{{tg}}</text>',
  '<text class="tag" wx:for="{{item.tagNames}}" wx:for-item="tg" wx:key="*this">{{tg}}</text>')
])

print('PATCH2 DONE')
