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
    print(path, ok, '/', len(pairs))

# ---------- initDatabase：图片改为本地 assets ----------
patch('cloudfunctions/initDatabase/index.js', [
 ("const IMG = 'https://commons.wikimedia.org/wiki/Special:FilePath/';",
  "// 本地图片目录（assets/spots/），文件名见该目录 README；不依赖外网，答辩断网也能显示\nconst IMG = '/assets/spots/';"),
 ("    image: IMG + 'Canton%20Tower%2020241027.jpg?width=640',", "    image: IMG + 'guangzhou-tower.jpg',"),
 ("    image: IMG + 'Shamian%20001.jpg?width=640',", "    image: IMG + 'shamian.jpg',"),
 ("    image: IMG + 'Chen%20Clan%20Ancestral%20Hall%202025.06%2004.jpg?width=640',", "    image: IMG + 'chen-clan.jpg',"),
 ("    image: IMG + '20260120%20Five-ram%20statue.jpg?width=640',", "    image: IMG + 'yuexiu-park.jpg',"),
 ("    image: IMG + 'Guangzhou%20Baiyun%20Mountain%2020230515.150422.jpg?width=640',", "    image: IMG + 'baiyun-mountain.jpg',"),
 ("    image: IMG + '20250222%20Street%20scene%20of%20Beijing%20Road%2003.jpg?width=640',", "    image: IMG + 'beijing-road.jpg',"),
 ("    image: IMG + 'Shangxiajiu%20Pedestrian%20Street%20Guangzhou%202026%20dllu.jpg?width=640',", "    image: IMG + 'shangxiajiu.jpg',"),
 ("    image: IMG + 'The%20beautiful%20night%20scene%20near%20the%20Pearl%20River%20in%20Guangzhou%2C%20China.jpg?width=640',", "    image: IMG + 'pearl-river.jpg',"),
 ("    image: IMG + 'New%20Guangdong%20Provincial%20Museum%20overview.JPG?width=640',", "    image: IMG + 'guangdong-museum.jpg',"),
 ("    image: IMG + 'Sacred%20Heart%20Cathedral%20Guangzhou%20front%20facade%202026%20dllu.jpg?width=640',", "    image: IMG + 'sacred-heart.jpg',"),
 ("    image: IMG + 'Guangzhou%20Yuexiu%20Zhongshan%20Jinian%20Tang%202024-09-19%2014.55.41.jpg?width=640',", "    image: IMG + 'sun-yat-sen-hall.jpg',"),
 ("    image: IMG + 'LingNaamJanZoengJyun.jpg?width=640',", "    image: IMG + 'lingnan-impression.jpg',"),
])

# ---------- 首页：无图字段也走占位 ----------
patch('pages/home/home.wxml', [
 ('<image wx:if="{{!imgErr[item._id]}}" class="spot-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load binderror="onImgErr" data-id="{{item._id}}" />',
  '<image wx:if="{{!imgErr[item._id] && item.images && item.images[0]}}" class="spot-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load binderror="onImgErr" data-id="{{item._id}}" />'),
])

# 首页第二列同一片段（替换后仍存在一份）
patch('pages/home/home.wxml', [
 ('<image wx:if="{{!imgErr[item._id]}}" class="spot-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load binderror="onImgErr" data-id="{{item._id}}" />',
  '<image wx:if="{{!imgErr[item._id] && item.images && item.images[0]}}" class="spot-img" src="{{item.images[0]}}" mode="aspectFill" lazy-load binderror="onImgErr" data-id="{{item._id}}" />'),
])

# ---------- 推荐页：同样加空值保护 ----------
patch('pages/recommend/recommend.wxml', [
 ('<image wx:if="{{!imgErr[item._id]}}" class="cover" src="{{item.images[0]}}" mode="aspectFill" lazy-load binderror="onImgErr" data-id="{{item._id}}" />',
  '<image wx:if="{{!imgErr[item._id] && item.images && item.images[0]}}" class="cover" src="{{item.images[0]}}" mode="aspectFill" lazy-load binderror="onImgErr" data-id="{{item._id}}" />'),
])

# ---------- 详情页：无图/加载失败都显示占位 ----------
patch('pages/spotDetail/spotDetail.wxml', [
 ('<view wx:elif="{{imgErr}}" class="gal gal-ph">{{attraction.name}}</view>',
  '<view wx:elif="{{imgErr || !attraction.images.length}}" class="gal gal-ph">{{attraction.name}}</view>'),
])

# ---------- 首页 banner 也加兜底（图片缺失时隐藏） ----------
patch('pages/home/home.wxml', [
 ('<swiper class="banner" wx:if="{{banners.length}}" indicator-dots autoplay circular indicator-active-color="#13b5a6">',
  '<swiper class="banner" wx:if="{{banners.length}}" indicator-dots autoplay circular indicator-active-color="#13b5a6">'),
])

print('DONE')
