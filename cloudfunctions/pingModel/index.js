// cloudfunctions/pingModel/index.js
// S0：云函数出网最小验证（全项目成败开关，最先做）
//
// 安全铁律：API Key 仅存云函数环境变量（微信云开发控制台配置），
//          前端永不接触；模型调用只允许发生在云函数内。
//
// 默认走 DeepSeek（OpenAI 兼容协议）。换模型只改下方环境变量：
//   LLM_BASE_URL  （默认 https://api.deepseek.com）
//   LLM_MODEL     （默认 deepseek-chat）
//   DEEPSEEK_API_KEY（必填，密钥本身）

const cloud = require('wx-server-sdk');
cloud.init({ env: cloud.DYNAMIC_CURRENT_ENV });

const API_KEY = process.env.DEEPSEEK_API_KEY;
const BASE_URL = process.env.LLM_BASE_URL || 'https://api.deepseek.com';
const MODEL = process.env.LLM_MODEL || 'deepseek-chat';

const https = require('https');
const { URL } = require('url');

function chatCompletion(messages, opts = {}) {
  return new Promise((resolve, reject) => {
    const payload = JSON.stringify({
      model: MODEL,
      messages,
      temperature: opts.temperature != null ? opts.temperature : 0.3,
      max_tokens: opts.max_tokens != null ? opts.max_tokens : 32,
      stream: false
    });

    let url;
    try {
      url = new URL(BASE_URL + '/v1/chat/completions');
    } catch (e) {
      reject(new Error('BASE_URL 非法: ' + BASE_URL));
      return;
    }

    const req = https.request(
      {
        hostname: url.hostname,
        path: url.pathname,
        method: 'POST',
        timeout: opts.timeout || 6000,
        headers: {
          'Content-Type': 'application/json',
          Authorization: 'Bearer ' + API_KEY,
          'Content-Length': Buffer.byteLength(payload)
        }
      },
      (res) => {
        let body = '';
        res.on('data', (c) => (body += c));
        res.on('end', () => {
          try {
            resolve(JSON.parse(body));
          } catch (e) {
            reject(new Error('响应解析失败: ' + body.slice(0, 200)));
          }
        });
      }
    );

    req.on('timeout', () => req.destroy(new Error('上游超时')));
    req.on('error', reject);
    req.write(payload);
    req.end();
  });
}

exports.main = async (event, context) => {
  const start = Date.now();
  if (!API_KEY) {
    return {
      code: 1,
      data: null,
      message: '未配置 DEEPSEEK_API_KEY 环境变量（请在云开发控制台配置）',
      meta: { level: 'offline', model: null, promptVer: null, latencyMs: 0, cacheHit: false }
    };
  }
  try {
    const r = await chatCompletion(
      [
        { role: 'system', content: '你是连通性测试助手，只回复一个字：ok' },
        { role: 'user', content: 'ping' }
      ],
      { max_tokens: 8, timeout: 6000 }
    );
    const reply = r.choices && r.choices[0] && r.choices[0].message.content;
    return {
      code: 0,
      data: { reply, model: MODEL },
      message: '模型出网正常',
      meta: {
        level: 'ai',
        model: MODEL,
        promptVer: null,
        latencyMs: Date.now() - start,
        cacheHit: false
      }
    };
  } catch (e) {
    return {
      code: 2,
      data: { error: e.message },
      message: '模型出网失败：' + e.message,
      meta: {
        level: 'offline',
        model: null,
        promptVer: null,
        latencyMs: Date.now() - start,
        cacheHit: false
      }
    };
  }
};
