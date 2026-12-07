// utils/format.js
// 展示格式化：距离 / 时间

/** 距离格式化：<1km 显示 m，否则显示 km */
function formatDistance(km) {
  if (km === null || km === undefined || isNaN(km) || km === Infinity) return '';
  return km < 1 ? `${Math.round(km * 1000)}m` : `${km.toFixed(1)}km`;
}

/** 时间戳 → 'YYYY-MM-DD HH:mm'（兼容 Date / 毫秒数 / 服务端日期对象） */
function formatTime(ts) {
  if (!ts) return '';
  let d;
  if (ts instanceof Date) d = ts;
  else if (typeof ts === 'object' && ts.$date) d = new Date(ts.$date);
  else d = new Date(ts);
  if (isNaN(d.getTime())) return '';
  const p = (n) => (n < 10 ? '0' + n : '' + n);
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

module.exports = { formatDistance, formatTime };
