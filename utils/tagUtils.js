// utils/tagUtils.js
// 标签相似度与忌口过滤（前端 L2 降级、画像回写都要用）
// 标签编码规范：维度码.序号，如 ACT.01 / THM.03 / TASTE.13(忌口)

function parseTags(tags) {
  return Array.isArray(tags) ? tags : (tags ? [tags] : []);
}

/** Jaccard 相似度：交集 / 并集，范围 [0,1] */
function jaccard(a, b) {
  const sa = new Set(parseTags(a));
  const sb = new Set(parseTags(b));
  if (sa.size === 0 && sb.size === 0) return 0;
  let inter = 0;
  sa.forEach((x) => { if (sb.has(x)) inter += 1; });
  const union = sa.size + sb.size - inter;
  return union === 0 ? 0 : inter / union;
}

/** 余弦相似度（集合视角，命中数 / 模长乘积） */
function cosine(a, b) {
  const sa = new Set(parseTags(a));
  const sb = new Set(parseTags(b));
  let dot = 0;
  sa.forEach((x) => { if (sb.has(x)) dot += 1; });
  const mag = Math.sqrt(sa.size) * Math.sqrt(sb.size);
  return mag === 0 ? 0 : dot / mag;
}

/** 忌口否决：item 标签命中任一用户忌口标签 → 返回 true（整项剔除） */
function hasTaboo(itemTags, tabooTags) {
  const st = new Set(parseTags(tabooTags));
  return parseTags(itemTags).some((t) => st.has(t));
}

/**
 * L2 打分（纯前端兜底，与云函数 Stage2 同公式）
 * Score = 0.45 短期意图 + 0.30 长期画像 + 0.15 上下文 + 0.10 语义
 *        - 1.0 忌口(一票否决) - 0.3 重复惩罚
 * 注意：短期权重 > 长期，是本产品灵魂，勿写反
 */
function scoreL2(item, ctx) {
  if (hasTaboo(item.tags, ctx.tabooTags)) return -1; // 一票否决
  const sInt = cosine(item.tags, ctx.intentTags || []);
  const sProf = cosine(item.tags, ctx.profileTags || []);
  const sCtx = cosine(item.tags, ctx.contextTags || []);
  const sSem = cosine(item.tags, ctx.semanticTags || []);
  let score = 0.45 * sInt + 0.30 * sProf + 0.15 * sCtx + 0.10 * sSem;
  if (ctx.repeatPenalty) score -= 0.3;
  return score;
}

module.exports = { parseTags, jaccard, cosine, hasTaboo, scoreL2 };
