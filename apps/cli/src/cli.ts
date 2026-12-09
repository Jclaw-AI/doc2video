#!/usr/bin/env node
// doc2video run <material…> [--style warm-story] [--duration 60] [--model apirouter/claude-opus-5-5] [--lang ja|en|zh]
//                     [--voice marin] [--title …] [--out dir]
// Headless end-to-end run: storyboard (auto-approved) → script → narration → pages → review → render.
// Keys come from the environment: APIROUTER_API_KEY (recommended: one key for the models and the narration),
// ANTHROPIC_API_KEY, OPENAI_API_KEY, GEMINI_API_KEY, OPENROUTER_API_KEY, AI_GATEWAY_API_KEY, VOLCENGINE_ARK_API_KEY …;
// narration: APIROUTER_API_KEY (or OPENAI_TTS_API_KEY with OPENAI_TTS_BASE_URL for another OpenAI-compatible endpoint),
// ELEVENLABS_API_KEY or VOLCENGINE_TTS_API_KEY (Chinese). APIROUTER_BASE_URL points the APIRouter provider elsewhere.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createProject } from '@doc2video/engine/tools/project.mjs';
import { createCatalog, type ProviderKey } from '@doc2video/models';
import { elevenLabsTts, openaiTts, volcengineTts } from '@doc2video/voice';
import { Director, piRuntime, type AgentRuntime, type StudioEvent } from '@doc2video/agent';
import { locale, narratorTone, tr } from '@doc2video/core';

const ENV_KEYS: Record<string, string> = {
  apirouter: 'APIROUTER_API_KEY', anthropic: 'ANTHROPIC_API_KEY', openai: 'OPENAI_API_KEY', google: 'GEMINI_API_KEY',
  openrouter: 'OPENROUTER_API_KEY', 'vercel-ai-gateway': 'AI_GATEWAY_API_KEY', deepseek: 'DEEPSEEK_API_KEY', 'volcengine-ark': 'VOLCENGINE_ARK_API_KEY',
};

function args(argv: string[]) {
  const o: Record<string, string> = {}, pos: string[] = [];
  for (let i = 0; i < argv.length; i++) { if (argv[i].startsWith('--')) o[argv[i].slice(2)] = argv[++i]; else pos.push(argv[i]); }
  return { o, pos };
}
const sec = (t0: number) => ((Date.now() - t0) / 1000).toFixed(0).padStart(4) + 's';

async function run(argv: string[]) {
  const { o, pos } = args(argv);
  if (!pos.length) { console.error(tr('用法：doc2video run <资料文件…> [--style warm-story] [--duration 60] [--model apirouter/claude-opus-5-5] [--lang ja|en|zh]', 'Usage: doc2video run <material…> [--style warm-story] [--duration 60] [--model apirouter/claude-opus-5-5] [--lang ja|en|zh]', '使い方：doc2video run <資料ファイル…> [--style warm-story] [--duration 60] [--model apirouter/claude-opus-5-5] [--lang ja|en|zh]')); process.exit(1); }
  const keys: ProviderKey[] = Object.entries(ENV_KEYS).filter(([, env]) => process.env[env]).map(([providerId, env]) => ({ providerId, apiKey: process.env[env]! }));
  const catalog = await createCatalog({ keys, baseUrls: process.env.APIROUTER_BASE_URL ? { apirouter: process.env.APIROUTER_BASE_URL } : undefined });
  const [prov, ...rest] = (o.model || '').split('/');
  const info = o.model ? catalog.info(catalog.get(prov, rest.join('/'))!) : await catalog.defaultModel();
  if (!info) throw new Error(tr('没有可用的模型：请设置 APIROUTER_API_KEY（推荐）或其他 provider 的 key', 'No model available: set APIROUTER_API_KEY (recommended) or another provider\'s key', '使えるモデルがありません：APIROUTER_API_KEY（推奨）またはほかのプロバイダーのキーを設定してください'));
  // Pi only: the Claude Agent SDK and Codex runtimes are parked (code kept in packages/agent; see core/runner.ts)
  const runtime: AgentRuntime = piRuntime(catalog.models, catalog.get(info.provider, info.id)!);

  // the film's language picks the voice service: Volcengine's voices speak only Chinese; the OpenAI-compatible voice
  // (APIRouter) and ElevenLabs speak Japanese, English and the rest
  const lang = o.lang && /^[a-z]{2,3}(-[A-Za-z0-9]{2,8})*$/.test(o.lang) ? o.lang : locale();
  const openaiKey = process.env.OPENAI_TTS_API_KEY || process.env.APIROUTER_API_KEY;
  const oai = openaiKey ? openaiTts(openaiKey, { baseUrl: process.env.OPENAI_TTS_BASE_URL || (process.env.OPENAI_TTS_API_KEY ? undefined : process.env.APIROUTER_BASE_URL), model: process.env.OPENAI_TTS_MODEL }) : undefined;
  const volc = process.env.VOLCENGINE_TTS_API_KEY ? volcengineTts(process.env.VOLCENGINE_TTS_API_KEY) : undefined;
  const eleven = process.env.ELEVENLABS_API_KEY ? elevenLabsTts(process.env.ELEVENLABS_API_KEY) : undefined;
  const tts = /^zh(-|$)/.test(lang) ? volc ?? oai ?? eleven : oai ?? eleven;
  const speaker = { openai: 'marin', volcengine: 'zh_male_yuanboxiaoshu_uranus_bigtts', elevenlabs: '6WwXjDDEMyNmFG95zycZ' };
  const voice = tts ? { speaker: o.voice || speaker[tts.id], rate: 0, instruction: narratorTone(lang) } : undefined;

  const style = o.style || 'warm-story';
  const title = o.title || path.basename(pos[0]).replace(/\.[^.]+$/, '');
  const dir = path.resolve(o.out || path.join(os.homedir(), '.doc2video', 'projects', `${new Date().toISOString().slice(0, 10)}-${title}-${Date.now().toString(36)}`));
  if (!fs.existsSync(path.join(dir, 'script.js'))) {
    createProject(dir, { title, style, lang });
    fs.mkdirSync(path.join(dir, 'materials'), { recursive: true });
    for (const f of pos) fs.copyFileSync(f, path.join(dir, 'materials', path.basename(f)));
  }
  console.log(tr(`项目 ${dir}\n模型 ${info.providerName} / ${info.name}（${runtime.id}）· 风格 ${style} · 配音 ${tts ? tts.id : '无'}`, `Project ${dir}\nModel ${info.providerName} / ${info.name} (${runtime.id}) · style ${style} · voice ${tts ? tts.id : 'none'}`, `プロジェクト ${dir}\nモデル ${info.providerName} / ${info.name}（${runtime.id}）· スタイル ${style} · ナレーション ${tts ? tts.id : 'なし'}`));

  const t0 = Date.now(), stageAt: Record<string, number> = {};
  const emit = (e: StudioEvent) => {
    if (e.type === 'stage') {
      if (e.status === 'start') stageAt[e.stage] = Date.now();
      console.log(`[${sec(t0)}] ${e.status === 'start' ? '▶' : e.status === 'done' ? '✓' : e.status === 'skipped' ? '·' : '✗'} ${e.stage}${e.status !== 'start' && stageAt[e.stage] ? ` ${sec(stageAt[e.stage]).trim()}` : ''}${e.detail ? '  ' + e.detail : ''}`);
    } else if (e.type === 'storyboard_check') { const red = e.issues.filter((i) => i.level === 'red').length, yellow = e.issues.length - red; console.log(`[${sec(t0)}]   ` + tr(`分镜检查第 ${e.round} 轮：${red} 红 ${yellow} 黄`, `Storyboard check, round ${e.round}: ${red} red, ${yellow} yellow`, `絵コンテチェック ${e.round} 回目：赤 ${red} · 黄 ${yellow}`)); }
    else if (e.type === 'page') console.log(`[${sec(t0)}]   ${e.id} ${e.status}${e.round ? tr(` 第${e.round}轮`, ` round ${e.round}`, ` ${e.round} 回目`) : ''}${e.issues?.length ? tr(` · ${e.issues.length} 个问题`, ` · ${e.issues.length} issue${e.issues.length > 1 ? 's' : ''}`, ` · 問題 ${e.issues.length} 件`) : ''}`);
    else if (e.type === 'agent' && e.event.type === 'tool_start') console.log(`[${sec(t0)}]     ${e.session} 🔧 ${e.event.name} ${e.event.summary.slice(0, 90)}`);
    else if (e.type === 'agent' && e.event.type === 'text') console.log(`[${sec(t0)}]     ${e.session} 💬 ${e.event.text.replace(/\s+/g, ' ').slice(0, 140)}`);
    else if (e.type === 'gate') console.log(`[${sec(t0)}]   ` + tr(`成片门禁：${e.red ? '红灯 ' + JSON.stringify(e.blank) : '通过'}`, `Final check: ${e.red ? 'failed ' + JSON.stringify(e.blank) : 'passed'}`, `最終チェック：${e.red ? '不合格 ' + JSON.stringify(e.blank) : '合格'}`));
    else if (e.type === 'error') console.log(`[${sec(t0)}] ✗ ${e.message}`);
  };
  const director = new Director({ dir, runtime, style, brief: { durationSec: +(o.duration || 60), topic: o.topic, lang, replyLang: locale() }, tts, voice, prices: { ...info.cost, currency: info.currency }, concurrency: +(o.concurrency || 10), emit });
  await director.run();
  const out = await director.render();   // the CLI's run ends with the mp4
  const u = director.usage, c = director.cost();
  console.log(tr(`\n完成 ${sec(t0).trim()} · 成片 ${out.withSubs}`, `\nDone in ${sec(t0).trim()} · ${out.withSubs}`, `\n完了 ${sec(t0).trim()} · 完成動画 ${out.withSubs}`));
  { const cost = `${c.currency === 'CNY' ? '¥' : '$'}${c.amount.toFixed(2)}`; console.log(tr(`token：输入 ${u.input} · 缓存读 ${u.cacheRead} · 缓存写 ${u.cacheWrite} · 输出 ${u.output} · 约 ${cost}`, `tokens: input ${u.input} · cache read ${u.cacheRead} · cache write ${u.cacheWrite} · output ${u.output} · about ${cost}`, `トークン：入力 ${u.input} · キャッシュ読み込み ${u.cacheRead} · キャッシュ書き込み ${u.cacheWrite} · 出力 ${u.output} · 約 ${cost}`)); }
}

async function serveCmd(argv: string[]) {
  const { o } = args(argv);
  const { startServer } = await import('./server.js');
  const { url } = startServer(+(o.port || process.env.PORT || 5317));
  console.log(tr(`\n  doc2video已启动\n  ${url}\n`, `\n  doc2video is running\n  ${url}\n`, `\n  doc2video を起動しました\n  ${url}\n`));
  if (!('no-open' in o) && !process.env.NO_OPEN) {
    const { spawn } = await import('node:child_process');
    const cmd = process.platform === 'darwin' ? 'open' : process.platform === 'win32' ? 'cmd' : 'xdg-open';
    const a = process.platform === 'win32' ? ['/c', 'start', '', url] : [url];
    spawn(cmd, a, { stdio: 'ignore', detached: true }).unref();
  }
}

const [cmd, ...rest] = process.argv.slice(2);
if (cmd === 'run') run(rest).catch((e) => { console.error(e instanceof Error ? e.message : e); process.exit(1); });
else if (!cmd || cmd === 'serve' || cmd.startsWith('--')) serveCmd(cmd?.startsWith('--') ? [cmd, ...rest] : rest);
else console.log(tr('用法：doc2video            启动面板\n      doc2video run <资料…>  无界面跑完整条流程', 'Usage: doc2video              open the studio\n       doc2video run <material…>  make a whole video without the panel', '使い方：doc2video              スタジオを開く\n        doc2video run <資料…>  画面なしで動画を最後まで作る'));
