# -*- coding: utf-8 -*-
# 通过 Wikimedia Commons API 为每个景点找一张文件名含关键词的实拍图
import json
import urllib.parse
import urllib.request

SPOTS = [
    ('广州塔', ['Canton Tower'], 'Guangzhou'),
    ('沙面岛', ['Shamian Island', 'Shamian'], 'Guangzhou'),
    ('陈家祠', ['Chen Clan Ancestral Hall', 'Chen Clan Academy'], 'Guangzhou'),
    ('越秀公园（五羊石像）', ['Five Rams Statue', 'Yuexiu Park'], 'Guangzhou'),
    ('白云山', ['Baiyun Mountain'], 'Guangzhou'),
    ('北京路步行街', ['Beijing Road'], 'Guangzhou'),
    ('上下九步行街', ['Shangxiajiu'], 'Guangzhou'),
    ('珠江', ['Pearl River'], 'Guangzhou'),
    ('广东省博物馆', ['Guangdong Museum'], 'Guangzhou'),
    ('石室圣心大教堂', ['Sacred Heart Cathedral'], 'Guangzhou'),
    ('黄埔古港', ['Huangpu Ancient Port', 'Huangpu Port'], 'Guangzhou'),
    ('岭南印象园', ['Lingnan Impression Park', 'Lingnan'], 'Guangzhou'),
]

API = 'https://commons.wikimedia.org/w/api.php'


def search(terms, city):
    for term in terms:
        q = '%s %s filetype:bitmap' % (term, city)
        params = {
            'action': 'query', 'format': 'json', 'generator': 'search',
            'gsrsearch': q, 'gsrnamespace': '6', 'gsrlimit': '6',
            'prop': 'imageinfo', 'iiprop': 'url|mime|size', 'iiurlwidth': '900',
        }
        url = API + '?' + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={'User-Agent': 'YouDianZhuYi-Demo/1.0 (course project)'})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                data = json.loads(r.read().decode('utf-8'))
        except Exception as e:
            print('ERR', term, e)
            continue
        pages = (data.get('query') or {}).get('pages') or {}
        cands = sorted(pages.values(), key=lambda p: p.get('index', 99))
        for p in cands:
            title = p.get('title', '')
            info = (p.get('imageinfo') or [{}])[0]
            thumb = info.get('thumburl') or info.get('url')
            mime = info.get('mime', '')
            if not thumb or 'image' not in mime:
                continue
            # 只接受标题含关键词的（保证画面主体对应）
            low = title.lower()
            if any(t.lower().split()[0] in low for t in [term]):
                return term, title, thumb
    return None, None, None


out = []
for name, terms, city in SPOTS:
    term, title, thumb = search(terms, city)
    print('%-16s | %s | %s' % (name, title, thumb))
    out.append({'name': name, 'term': term, 'title': title, 'image': thumb})

with open('scripts/_commons_images.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
print('saved')
