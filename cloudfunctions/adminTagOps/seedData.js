// cloudfunctions/adminTagOps/seedData.js
// 标签字典种子：6 维度，共 62 个（≥60）。编码规范：维度码.序号
// TASTE.1x 中以「忌」开头的为忌口标签（一票否决用）
// 文档约定：AI 建议但未经确认的标签不参与计算（poi_tags.confirmed 标记在入库时控制）

const SEED_TAGS = [
  // ACT 活动类型
  { code: 'ACT.01', name: '徒步', dimension: 'ACT' },
  { code: 'ACT.02', name: '骑行', dimension: 'ACT' },
  { code: 'ACT.03', name: '摄影', dimension: 'ACT' },
  { code: 'ACT.04', name: '美食探店', dimension: 'ACT' },
  { code: 'ACT.05', name: '亲子', dimension: 'ACT' },
  { code: 'ACT.06', name: '露营', dimension: 'ACT' },
  { code: 'ACT.07', name: '文化古迹', dimension: 'ACT' },
  { code: 'ACT.08', name: '夜游', dimension: 'ACT' },
  { code: 'ACT.09', name: '购物', dimension: 'ACT' },
  { code: 'ACT.10', name: '温泉', dimension: 'ACT' },
  { code: 'ACT.11', name: '观景', dimension: 'ACT' },
  { code: 'ACT.12', name: '滑雪', dimension: 'ACT' },

  // THM 主题
  { code: 'THM.01', name: '自然风光', dimension: 'THM' },
  { code: 'THM.02', name: '城市人文', dimension: 'THM' },
  { code: 'THM.03', name: '历史遗迹', dimension: 'THM' },
  { code: 'THM.04', name: '小众秘境', dimension: 'THM' },
  { code: 'THM.05', name: '网红打卡', dimension: 'THM' },
  { code: 'THM.06', name: '海滨', dimension: 'THM' },
  { code: 'THM.07', name: '山野', dimension: 'THM' },
  { code: 'THM.08', name: '古镇', dimension: 'THM' },
  { code: 'THM.09', name: '主题乐园', dimension: 'THM' },
  { code: 'THM.10', name: '艺术展览', dimension: 'THM' },
  { code: 'THM.11', name: '市井烟火', dimension: 'THM' },
  { code: 'THM.12', name: '乡村田园', dimension: 'THM' },

  // MOOD 心情
  { code: 'MOOD.01', name: '放松', dimension: 'MOOD' },
  { code: 'MOOD.02', name: '兴奋', dimension: 'MOOD' },
  { code: 'MOOD.03', name: '治愈', dimension: 'MOOD' },
  { code: 'MOOD.04', name: '孤独', dimension: 'MOOD' },
  { code: 'MOOD.05', name: '浪漫', dimension: 'MOOD' },
  { code: 'MOOD.06', name: '安静', dimension: 'MOOD' },
  { code: 'MOOD.07', name: '热闹', dimension: 'MOOD' },
  { code: 'MOOD.08', name: '冒险', dimension: 'MOOD' },
  { code: 'MOOD.09', name: '怀旧', dimension: 'MOOD' },
  { code: 'MOOD.10', name: '慵懒', dimension: 'MOOD' },

  // TASTE 口味 / 忌口（忌口：以「忌」开头）
  { code: 'TASTE.01', name: '辣', dimension: 'TASTE' },
  { code: 'TASTE.02', name: '清淡', dimension: 'TASTE' },
  { code: 'TASTE.03', name: '甜品', dimension: 'TASTE' },
  { code: 'TASTE.04', name: '海鲜', dimension: 'TASTE' },
  { code: 'TASTE.05', name: '小吃', dimension: 'TASTE' },
  { code: 'TASTE.06', name: '素食', dimension: 'TASTE' },
  { code: 'TASTE.07', name: '牛肉', dimension: 'TASTE' },
  { code: 'TASTE.08', name: '羊肉', dimension: 'TASTE' },
  { code: 'TASTE.09', name: '面食', dimension: 'TASTE' },
  { code: 'TASTE.10', name: '咖啡', dimension: 'TASTE' },
  { code: 'TASTE.11', name: '烧烤', dimension: 'TASTE' },
  { code: 'TASTE.12', name: '忌辛辣', dimension: 'TASTE', taboo: true },
  { code: 'TASTE.13', name: '忌海鲜', dimension: 'TASTE', taboo: true },
  { code: 'TASTE.14', name: '忌香菜', dimension: 'TASTE', taboo: true },

  // CONS 消费
  { code: 'CONS.01', name: '免费', dimension: 'CONS' },
  { code: 'CONS.02', name: '平价', dimension: 'CONS' },
  { code: 'CONS.03', name: '轻奢', dimension: 'CONS' },
  { code: 'CONS.04', name: '学生党', dimension: 'CONS' },
  { code: 'CONS.05', name: '高端', dimension: 'CONS' },
  { code: 'CONS.06', name: '团购优惠', dimension: 'CONS' },

  // TIME 时间
  { code: 'TIME.01', name: '半天', dimension: 'TIME' },
  { code: 'TIME.02', name: '一日', dimension: 'TIME' },
  { code: 'TIME.03', name: '周末', dimension: 'TIME' },
  { code: 'TIME.04', name: '节假日', dimension: 'TIME' },
  { code: 'TIME.05', name: '清晨', dimension: 'TIME' },
  { code: 'TIME.06', name: '傍晚', dimension: 'TIME' },
  { code: 'TIME.07', name: '夜间', dimension: 'TIME' },
  { code: 'TIME.08', name: '工作日', dimension: 'TIME' }
];

module.exports = { SEED_TAGS };
