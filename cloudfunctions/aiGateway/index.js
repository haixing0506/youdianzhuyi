const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });
const db = cloud.database();
const _ = db.command;

const META_OFFLINE = { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false };

// AI 统一出口：密钥/限流/超时/重试/日志
// 入参：{ system, user, temperature?, maxTokens?, expectJson?, scene? }
// 返回：{ code:0, data:{ content, usage }, meta:{ level:'ai', model, latencyMs } }
// 无 Key / 超限 → code:2/3, meta.level='offline'（调用方走 L2）
const https = require('https');
const { URL } = require('url');

const API_KEY = process.env.DEEPSEEK_API_KEY;
const BASE_URL = process.env.LLM_BASE_URL || 'https://api.deepseek.com';
const MODEL = process.env.LLM_MODEL || 'deepseek-chat';
const DAILY_LIMIT = Number(process.env.AI_DAILY_LIMIT || 20);

function chat(payload, timeout) {
  return new Promise((resolve, reject) => {
    let url;
    try { url = new URL(BASE_URL + '/v1/chat/completions'); }
    catch (e) { reject(new Error('BASE_URL 非法')); return; }
    const body = JSON.stringify(payload);
    const req = https.request({
      hostname: url.hostname,
      path: url.pathname,
      method: 'POST',
      timeout,
      headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + API_KEY,
        'Content-Length': Buffer.byteLength(body)
      }
    }, (res) => {
      let buf = '';
      res.on('data', (c) => (buf += c));
      res.on('end', () => {
        try { resolve(JSON.parse(buf)); }
        catch (e) { reject(new Error('响应解析失败: ' + buf.slice(0, 160))); }
      });
    });
    req.on('timeout', () => req.destroy(new Error('上游超时')));
    req.on('error', reject);
    req.write(body);
    req.end();
  });
}

async function logCall(openid, ok, latency, usage) {
  try {
    await db.collection('llm_call_logs').add({
      data: {
        openid, function: 'aiGateway', model: MODEL, level: 'ai',
        promptTokens: (usage && usage.prompt_tokens) || 0,
        completionTokens: (usage && usage.completion_tokens) || 0,
        latencyMs: latency, success: ok, createTime: db.serverDate()
      }
    });
  } catch (e) { /* 日志失败不影响主流程 */ }
}

exports.main = async (event) => {
  const openid = cloud.getWXContext().OPENID;
  const { system = '', user = '', temperature = 0.3, maxTokens = 1200, expectJson = false } = event;
  const started = Date.now();

  if (!API_KEY) {
    return { code: 2, data: null, message: '未配置 DEEPSEEK_API_KEY，走离线降级', meta: META_OFFLINE };
  }
  if (!user) return { code: 1, data: null, message: '缺少输入', meta: META_OFFLINE };

  // 每人每日限额
  try {
    const today = new Date(); today.setHours(0, 0, 0, 0);
    const cnt = await db.collection('llm_call_logs')
      .where({ openid, createTime: _.gte(today) }).count();
    if (cnt.total >= DAILY_LIMIT) {
      return { code: 3, data: null, message: '今日 AI 次数已用完，已切换离线推荐', meta: META_OFFLINE };
    }
  } catch (e) { /* 计数失败放行 */ }

  const payload = {
    model: MODEL,
    messages: [
      { role: 'system', content: system },
      { role: 'user', content: user }
    ],
    temperature,
    max_tokens: maxTokens,
    stream: false
  };
  if (expectJson) payload.response_format = { type: 'json_object' };

  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      const r = await chat(payload, 8000);
      if (r.error) throw new Error(r.error.message || '上游返回错误');
      const content = r.choices && r.choices[0] && r.choices[0].message.content;
      if (!content) throw new Error('空响应');
      await logCall(openid, true, Date.now() - started, r.usage);
      return {
        code: 0,
        data: { content, usage: r.usage || null },
        message: 'ok',
        meta: { level: 'ai', model: MODEL, promptVer: null, latencyMs: Date.now() - started, cacheHit: false }
      };
    } catch (e) {
      if (attempt === 1) {
        await logCall(openid, false, Date.now() - started, null);
        return { code: 2, data: null, message: 'AI 调用失败，走离线降级：' + e.message, meta: META_OFFLINE };
      }
    }
  }
  return { code: 2, data: null, message: 'AI 不可用，走离线降级', meta: META_OFFLINE };
};
