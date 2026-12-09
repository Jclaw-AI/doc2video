// SPDX-License-Identifier: AGPL-3.0-only
// Copyright 2026 JClawAI (https://jclawai.net)
// Japanese films: the film's language picks the Japanese faces and <html lang="ja"> (boot.js, runtime/lang.js, look.js), its
// narration is timed at a Japanese pace (timing.js), its lines break with Japanese kinsoku, and Chinese films stay as they were.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import vm from 'node:vm';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';
import { createProject, openingLang } from '../tools/project.mjs';
import { findChrome } from '../tools/bins.mjs';

const read = (f) => fs.readFileSync(new URL('../' + f, import.meta.url), 'utf8');
const ENGINE_DIR = fileURLToPath(new URL('..', import.meta.url));

/** runtime/lang.js for a film with this META */
function lang(meta) {
  const ctx = { SCRIPT: { META: meta } };
  ctx.window = ctx;
  vm.createContext(ctx);
  vm.runInContext(read('runtime/lang.js'), ctx);
  return ctx.LANG;
}

/** boot.js for a film with this META: what it writes, and the page's lang */
function boot(meta) {
  let html = '';
  const documentElement = { lang: 'zh-CN' };
  const ctx = {
    SCRIPT: { META: meta, PAGES: [{ id: 'p01' }] }, location: { search: '', href: 'file:///film/index.html' },
    document: { documentElement, currentScript: { src: 'file:///film/engine/boot.js' }, querySelector: () => null, write: (s) => { html += s; } },
  };
  ctx.window = ctx;
  vm.createContext(ctx);
  vm.runInContext(read('boot.js'), ctx);
  return { html, lang: documentElement.lang, css: [...html.matchAll(/rel="stylesheet" href="([^"]+)"/g)].map((m) => m[1]), js: [...html.matchAll(/<script src="([^"]+)"/g)].map((m) => m[1]) };
}

test('lang: ja, ja-JP and ja_JP are Japanese; zh, en and none are not; a film with no lang is Japanese by the kana in its title', () => {
  for (const l of ['ja', 'ja-JP', 'JA_jp', 'jpn']) assert.equal(lang({ lang: l }).ja, true, l);
  for (const l of ['zh', 'zh-CN', 'en', 'jav', '']) assert.equal(lang({ lang: l }).ja, false, l);
  assert.equal(lang({ title: 'ことばの話' }).ja, true);
  assert.equal(lang({ title: '语言的故事' }).ja, false);
  assert.equal(lang({ title: '日本語' }).ja, false, 'kanji alone does not make a film Japanese');
});

test('lang: a Japanese film puts the Japanese face in front of each Chinese one, a Chinese film keeps its stack', () => {
  const ja = lang({ lang: 'ja-JP' }), zh = lang({ lang: 'zh' });
  assert.equal(ja.stack("'LXGW WenKai', 'Kaiti SC', serif"), "'Klee One', 'LXGW WenKai', 'Kaiti SC', serif");
  assert.equal(ja.stack("'Noto Sans SC Variable', sans-serif"), "'Noto Sans JP Variable', 'Noto Sans SC Variable', sans-serif");
  assert.equal(ja.stack("'Noto Serif SC Variable', 'Songti SC', serif"), "'Noto Serif JP Variable', 'Noto Serif SC Variable', 'Songti SC', serif");
  assert.equal(ja.stack('Fredoka, LXGW WenKai, sans-serif'), "Fredoka, 'Klee One', LXGW WenKai, sans-serif");
  assert.equal(ja.stack("'Klee One', 'LXGW WenKai'"), "'Klee One', 'LXGW WenKai'", 'never twice');
  assert.equal(zh.stack("'LXGW WenKai', serif"), "'LXGW WenKai', serif");
  // kana and Japanese punctuation are CJK in a Japanese film; a Chinese film keeps Han-only width for its punctuation
  for (const c of ['あ', 'カ', 'ー', 'ｶ', '漢', '、', '」', '（', 'Ａ']) assert.ok(ja.CJK.test(c), c);
  assert.ok(!zh.CJK.test('，') && zh.CJK.test('汉'));
  const close = new RegExp('[' + ja.CLOSE_JA + ']');
  for (const c of ['、', '。', '」', '）', 'ー', 'っ', 'ャ', '々', '・', '】']) assert.ok(close.test(c), c);
});

test('boot: a Japanese film is drawn with <html lang="ja"> and links the Japanese faces; a Chinese one exactly as before', () => {
  const ja = boot({ lang: 'ja-JP', style: 'chalkboard' });
  assert.equal(ja.lang, 'ja');
  for (const f of ['klee-one/400.css', 'klee-one/600.css', 'noto-sans-jp/wght.css', 'noto-serif-jp/wght.css']) assert.ok(ja.css.some((c) => c.endsWith('styles/_fonts/' + f)), f);
  assert.ok(ja.css.indexOf(ja.css.find((c) => c.endsWith('runtime/base.css'))) < ja.css.indexOf(ja.css.find((c) => c.endsWith('chalkboard/style.css'))));
  assert.ok(ja.js.findIndex((s) => s.endsWith('runtime/lang.js')) < ja.js.findIndex((s) => s.endsWith('runtime/look.js')));
  const zh = boot({ lang: 'zh', style: 'chalkboard' });
  assert.equal(zh.lang, 'zh-CN');
  assert.ok(!zh.css.some((c) => /_fonts\//.test(c)));
  assert.deepEqual(zh.css, ja.css.filter((c) => !/_fonts\//.test(c)));
  assert.equal(boot({ title: '无语言的片子' }).lang, 'zh-CN');
  // every face boot.js links exists, and lang.js names the same ones
  for (const c of ja.css.filter((c) => /_fonts\//.test(c))) assert.ok(fs.existsSync(path.join(ENGINE_DIR, 'styles', c.split('/styles/')[1])), c);
  assert.deepEqual([...lang({ lang: 'ja' }).CSS_JA], ja.css.filter((c) => /_fonts\//.test(c)).map((c) => c.split('/styles/')[1]));
});

test('boot: each bundled Japanese face has its licence and every file its stylesheets name', () => {
  for (const d of ['klee-one', 'noto-sans-jp', 'noto-serif-jp']) {
    const dir = path.join(ENGINE_DIR, 'styles/_fonts', d);
    assert.match(fs.readFileSync(path.join(dir, 'LICENSE'), 'utf8'), /SIL Open Font License/);
    for (const f of fs.readdirSync(dir).filter((f) => f.endsWith('.css'))) {
      for (const [, u] of fs.readFileSync(path.join(dir, f), 'utf8').matchAll(/url\(\.\/([^)]+)\)/g)) assert.ok(fs.existsSync(path.join(dir, u)), `${d}/${u}`);
    }
  }
});

test('look: a Japanese film\'s look gets the Japanese faces in front of its Chinese ones, and loads them first', () => {
  const run = (meta) => {
    const props = {};
    const ctx = { SCRIPT: { META: meta }, STYLE: {}, document: { documentElement: { style: { setProperty: (k, v) => { props[k] = v; } } } } };
    ctx.window = ctx;
    vm.createContext(ctx);
    vm.runInContext(read('runtime/lang.js'), ctx);
    vm.runInContext(read('runtime/look.js'), ctx);
    return { props, extra: ctx.EXTRA_FONTS };
  };
  const look = { fonts: { hand: "'Noto Serif SC Variable', 'Songti SC', serif" } };
  const ja = run({ lang: 'ja', look });
  assert.equal(ja.props['--hand'], "'Noto Serif JP Variable', 'Noto Serif SC Variable', 'Songti SC', serif");
  assert.ok(ja.extra.includes("700 40px 'Noto Serif JP Variable'"));
  const zh = run({ lang: 'zh', look });
  assert.equal(zh.props['--hand'], "'Noto Serif SC Variable', 'Songti SC', serif");
  assert.deepEqual([...zh.extra], ["400 40px 'Noto Serif SC Variable'", "700 40px 'Noto Serif SC Variable'"]);
});

test('timing: Japanese narration is estimated at its own pace (CPS_JA characters a second); Chinese as before', () => {
  const ctx = {};
  vm.createContext(ctx);
  vm.runInContext(read('runtime/timing.js'), ctx);
  const { TIMING } = ctx;
  const ja = 'これはテストのための少し長めの日本語のナレーションです。';   // 28 characters
  const n = [...ja].length - 1;   // the 。 is not spoken
  assert.ok(Math.abs(TIMING.cueDur(ja, true) - (n / TIMING.CPS_JA + TIMING.BREATH)) < 1e-9);
  assert.ok(TIMING.CPS_JA >= 7 && TIMING.CPS_JA <= 8);
  const zh = '这是一句用来测试的比较长的中文旁白。';
  assert.ok(Math.abs(TIMING.cueDur(zh) - ([...zh].length - 1) / 4.3 - TIMING.BREATH) < 1e-9, 'Chinese: 4.3 characters a second, as before');
  const pages = (text) => [{ id: 'p01', cues: [text, text] }];
  const Lja = TIMING.layout(pages(ja), { lang: 'ja-JP' }), Lzh = TIMING.layout(pages(ja), { lang: 'zh' }), Lnone = TIMING.layout(pages(ja), {});
  assert.ok(Lja.duration < Lzh.duration, 'a Japanese film reads the same characters faster');
  assert.equal(Lzh.duration, Lnone.duration);
  assert.equal(TIMING.layout(pages(ja), { title: 'にほんご' }).duration, Lja.duration, 'no lang, kana in the title: Japanese');
  // a word's onset is estimated with the same weights
  const cue = Lja.pages[0].cues[0];
  assert.ok(TIMING.wordTime(cue, 'ナレーション') > cue.start && TIMING.wordTime(cue, 'ナレーション') < cue.end);
  assert.equal(TIMING.subText('日本語です。'), '日本語です');
});

test('project: a Japanese film opens in Japanese with lang ja; zh as before; any other language falls back to English', () => {
  assert.equal(openingLang('ja-JP'), 'ja');
  assert.equal(openingLang('zh-TW'), 'zh');
  assert.equal(openingLang('es'), 'en');
  assert.equal(openingLang(undefined), 'zh');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'doc2video-lang-'));
  try {
    const make = (l) => { const d = path.join(dir, l || 'none'); createProject(d, { title: 'T', lang: l }); return { script: fs.readFileSync(path.join(d, 'script.js'), 'utf8'), html: fs.readFileSync(path.join(d, 'index.html'), 'utf8') }; };
    const ja = make('ja');
    assert.match(ja.script, /lang: "ja"/);
    assert.match(ja.script, /オープニング/);
    assert.match(ja.html, /<html lang="ja">/);
    const zh = make('zh');
    assert.doesNotMatch(zh.script, /lang:/);
    assert.match(zh.script, /开场/);
    assert.match(zh.html, /<html lang="zh-CN">/);
    const es = make('es');
    assert.match(es.script, /Opening/);
    assert.match(es.script, /lang: "es"/);
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});

const chrome = findChrome();
test('Chrome: a Japanese film draws in Klee One with Japanese kinsoku, its subtitles never start a line with 、。」ー or a small kana', { skip: !chrome && 'no Chrome', timeout: 120000 }, async () => {
  const { chromium } = createRequire(import.meta.url)('playwright-core');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'doc2video-ja-'));
  try {
    const make = (l, text) => {
      const d = path.join(dir, l);
      createProject(d, { title: 'T', lang: l });
      fs.writeFileSync(path.join(d, 'pages/p01.js'), `ENGINE.visual('p01', (P) => {\n  P.text(${JSON.stringify(text)}, { x: 200, y: 300, w: 600, size: 44, at: 0, mode: 'fade' });\n});\n`);
      return d;
    };
    const SUB = 'ちょっと待って、「キャッシュ」ってなに？　それはデータを一時的に保存しておく仕組みのことで、ページの表示がぐっと速くなるんだ。ジャパニーズ・テキストのレイアウトは、っ・ゃ・ー・々などの扱いが大事です。';
    const browser = await chromium.launch({ executablePath: chrome });
    try {
      const open = async (d) => {
        const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
        const errors = [];
        page.on('pageerror', (e) => errors.push(e.message));
        await page.goto('file://' + path.join(d, 'index.html') + '?render&subs');
        await page.evaluate(() => window.__ready);
        return { page, errors };
      };
      const { page, errors } = await open(make('ja', SUB));
      assert.deepEqual(errors, []);
      const ja = await page.evaluate(async (sub) => {
        const root = getComputedStyle(document.documentElement);
        const span = document.querySelector('.subs span');
        // the line each character starts, at many widths (each width moves the breaks), by its box's top
        const starts = new Set();
        span.textContent = sub;
        span.parentElement.style.opacity = '1';
        for (let w = 300; w <= 1600; w += 23) {
          span.style.maxWidth = w + 'px';
          const node = span.firstChild, r = document.createRange();
          let top = null;
          for (let i = 0; i < sub.length; i++) {
            r.setStart(node, i); r.setEnd(node, i + 1);
            const b = r.getClientRects()[0];
            if (!b) continue;
            if (top !== null && b.top > top + 5) starts.add(sub[i]);
            top = b.top;
          }
        }
        // the page's own text: the line starts of a wrapped block
        const tx = document.querySelector('.tx');
        const lines = [];
        let top = null;
        for (const sp of tx.querySelectorAll('.ch')) { const b = sp.getBoundingClientRect(); if (top === null || b.top > top + 5) lines.push(sp.textContent); top = b.top; }
        await document.fonts.ready;
        return {
          lang: document.documentElement.lang, hand: root.getPropertyValue('--hand').trim(), lineBreak: getComputedStyle(span).lineBreak,
          starts: [...starts], txStarts: lines,
          klee: [...document.fonts].some((f) => f.family.replace(/"/g, '') === 'Klee One' && f.status === 'loaded'),
          subFont: getComputedStyle(span).fontFamily,
        };
      }, SUB);
      assert.equal(ja.lang, 'ja');
      assert.match(ja.hand, /^'Klee One'/);
      assert.match(ja.subFont, /Klee One/);
      assert.ok(ja.klee, 'Klee One is loaded');
      assert.ok(ja.starts.length > 5, 'the widths moved the breaks');
      const BAD = /[、。，．」』）】〕ー〜…‥・っゃゅょぁぃぅぇぉッャュョァィゥェォ々？！]/;
      assert.deepEqual(ja.starts.filter((c) => BAD.test(c)), [], 'no subtitle line starts with a closing mark, ー or a small kana');
      assert.deepEqual(ja.txStarts.filter((c) => BAD.test(c)), [], 'nor a line of on-screen text');
      assert.ok(ja.txStarts.length > 3);
      assert.equal(ja.lineBreak, 'strict');
      // a Chinese film: its own lang and LXGW WenKai, as before
      const zh = await open(make('zh', '这是中文。'));
      const z = await zh.page.evaluate(() => ({ lang: document.documentElement.lang, hand: getComputedStyle(document.documentElement).getPropertyValue('--hand').trim(), lb: getComputedStyle(document.getElementById('frame')).lineBreak }));
      assert.deepEqual(z, { lang: 'zh-CN', hand: "'LXGW WenKai', 'Kaiti SC', serif", lb: 'auto' });
    } finally { await browser.close(); }
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
});
