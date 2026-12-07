const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

const OFF = { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false };


// 规则版自然语言解析（不调 AI，零成本）：关键词 → 标签
const RULES = [
  { re: /夜|晚上|夜景/, tags: ['ACT.08', 'TIME.07'] },
  { re: /吃|美食|小吃|探店/, tags: ['ACT.04', 'THM.11'] },
  { re: /亲子|孩子|带娃/, tags: ['ACT.05'] },
  { re: /爬山|徒步|登山/, tags: ['ACT.01', 'THM.07'] },
  { re: /古镇|老街|骑楼/, tags: ['THM.08'] },
  { re: /免费|省钱|不花钱/, tags: ['CONS.01'] },
  { re: /拍照|摄影|出片/, tags: ['ACT.03'] },
  { re: /博物馆|展览/, tags: ['THM.02'] },
  { re: /浪漫|约会/, tags: ['MOOD.05'] },
  { re: /安静|清净|人少/, tags: ['MOOD.06'] },
  { re: /观景|俯瞰|高处/, tags: ['ACT.11'] },
  { re: /文化|历史|古迹/, tags: ['ACT.07', 'THM.03'] }
];

exports.main = async (event) => {
  const text = String((event && event.text) || '').trim();
  if (!text) return { code: 1, data: null, message: '请输入需求', meta: OFF };
  const tags = [];
  RULES.forEach((r) => { if (r.re.test(text)) r.tags.forEach((t) => { if (tags.indexOf(t) === -1) tags.push(t); }); });
  let city = '';
  if (/广州|羊城/.test(text)) city = '广州';
  return {
    code: 0,
    data: { text, tags, city, matched: tags.length },
    message: tags.length ? '已解析为 ' + tags.length + ' 个偏好标签' : '没识别出偏好，可手动选心情',
    meta: OFF
  };
};
