// utils/tagOptions.js
// 偏好/意图标签选项（前端静态精简集，与 cloudfunctions/adminTagOps/seedData.js 同源）
// 完整 62 个种子见云端 tag_library；此处取常用子集供 UI 多选
// 维度：ACT 活动 / THM 主题 / MOOD 心情 / TASTE 口味忌口 / TIME 时间

const ACT = [
  { code: 'ACT.01', name: '徒步' },
  { code: 'ACT.03', name: '摄影' },
  { code: 'ACT.04', name: '美食探店' },
  { code: 'ACT.05', name: '亲子' },
  { code: 'ACT.06', name: '露营' },
  { code: 'ACT.07', name: '文化古迹' },
  { code: 'ACT.08', name: '夜游' },
  { code: 'ACT.11', name: '观景' }
];

const THM = [
  { code: 'THM.01', name: '自然风光' },
  { code: 'THM.02', name: '城市人文' },
  { code: 'THM.03', name: '历史遗迹' },
  { code: 'THM.04', name: '小众秘境' },
  { code: 'THM.06', name: '海滨' },
  { code: 'THM.07', name: '山野' },
  { code: 'THM.08', name: '古镇' },
  { code: 'THM.11', name: '市井烟火' }
];

const MOOD = [
  { code: 'MOOD.01', name: '放松' },
  { code: 'MOOD.03', name: '治愈' },
  { code: 'MOOD.05', name: '浪漫' },
  { code: 'MOOD.06', name: '安静' },
  { code: 'MOOD.07', name: '热闹' },
  { code: 'MOOD.10', name: '慵懒' }
];

const TASTE = [
  { code: 'TASTE.01', name: '辣' },
  { code: 'TASTE.02', name: '清淡' },
  { code: 'TASTE.03', name: '甜品' },
  { code: 'TASTE.05', name: '小吃' },
  { code: 'TASTE.06', name: '素食' },
  { code: 'TASTE.10', name: '咖啡' },
  { code: 'TASTE.12', name: '忌辛辣', taboo: true },
  { code: 'TASTE.13', name: '忌海鲜', taboo: true },
  { code: 'TASTE.14', name: '忌香菜', taboo: true }
];

const TIME = [
  { code: 'TIME.01', name: '半天' },
  { code: 'TIME.02', name: '一日' },
  { code: 'TIME.03', name: '周末' },
  { code: 'TIME.05', name: '清晨' },
  { code: 'TIME.06', name: '傍晚' },
  { code: 'TIME.07', name: '夜间' }
];

const ALL = ACT.concat(THM, MOOD, TASTE, TIME);

const CODE_NAME = {};
ALL.forEach((t) => { CODE_NAME[t.code] = t.name; });

function namesOf(codes) {
  const arr = Array.isArray(codes) ? codes : (codes ? [codes] : []);
  return arr.map((c) => CODE_NAME[c] || c);
}

const TABOO_CODES = TASTE.filter((t) => t.taboo).map((t) => t.code);

// 从画像标签（可能是编码字符串或对象）里筛出忌口编码
function tabooOf(list) {
  const codes = (list || []).map((t) => ((t && t.code) ? t.code : t));
  return TABOO_CODES.filter((c) => codes.indexOf(c) > -1);
}

module.exports = { ACT, THM, MOOD, TASTE, TIME, ALL, CODE_NAME, namesOf, TABOO_CODES, tabooOf };
