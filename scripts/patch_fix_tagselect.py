# -*- coding: utf-8 -*-
import io

def patch(path, pairs):
    t = io.open(path, encoding='utf-8').read()
    ok = 0
    for old, new in pairs:
        if old in t:
            t = t.replace(old, new, 1); ok += 1
        else:
            print('  MISS', path, '->', old[:50].replace('\n', ' '))
    io.open(path, 'w', encoding='utf-8').write(t)
    print('%-52s %d/%d' % (path, ok, len(pairs)))

MAP_FN = """function toMap(arr) {
  const m = {};
  (arr || []).forEach((c) => { m[c] = true; });
  return m;
}

"""

# ===== intentPicker =====
patch('components/intentPicker/intentPicker.js', [
 ("    scene: { type: String, value: 'home' },\n    scene: { type: String, value: 'home' },",
  "    scene: { type: String, value: 'home' },"),
 ("// 用法：<intent-picker", MAP_FN + "// 用法：<intent-picker"),
 ("    selected: []\n  },",
  "    selected: [],\n    selMap: {}\n  },"),
 ("      this.setData({ selected: sel });",
  "      this.setData({ selected: sel, selMap: toMap(sel) });")
])
patch('components/intentPicker/intentPicker.wxml', [
 ('class="tag {{selected.indexOf(opt.code) >= 0 ? \'on\' : \'\'}}"',
  'class="tag {{selMap[opt.code] ? \'on\' : \'\'}}"')
])

# ===== preferenceGuide =====
patch('subpkgAi/preferenceGuide/preferenceGuide.js', [
 ("Page({", MAP_FN + "Page({"),
 ("    current: [],",
  "    current: [],\n    currentMap: {},"),
 ("    this.setData({ stepIndex: i, current: this.data.selected[key] || [] });",
  "    const cur = this.data.selected[key] || [];\n    this.setData({ stepIndex: i, current: cur, currentMap: toMap(cur) });"),
 ("    this.setData({ current: cur });",
  "    this.setData({ current: cur, currentMap: toMap(cur) });")
])
patch('subpkgAi/preferenceGuide/preferenceGuide.wxml', [
 ('class="tag {{current.indexOf(item.code) >= 0 ? \'on\' : \'\'}} {{item.taboo ? \'taboo\' : \'\'}}"',
  'class="tag {{currentMap[item.code] ? \'on\' : \'\'}} {{item.taboo ? \'taboo\' : \'\'}}"')
])

# ===== preferenceSetting =====
patch('subpkgAi/preferenceSetting/preferenceSetting.js', [
 ("Page({", MAP_FN + "Page({"),
 ("    current: [],",
  "    current: [],\n    currentMap: {},"),
 ("    this.setData({ stepIndex: i, current: this.data.selected[key] || [] });",
  "    const cur = this.data.selected[key] || [];\n    this.setData({ stepIndex: i, current: cur, currentMap: toMap(cur) });"),
 ("    this.setData({ current: cur });",
  "    this.setData({ current: cur, currentMap: toMap(cur) });")
])
patch('subpkgAi/preferenceSetting/preferenceSetting.wxml', [
 ('class="tag {{current.indexOf(item.code) >= 0 ? \'on\' : \'\'}} {{item.taboo ? \'taboo\' : \'\'}}"',
  'class="tag {{currentMap[item.code] ? \'on\' : \'\'}} {{item.taboo ? \'taboo\' : \'\'}}"')
])

print('DONE')
