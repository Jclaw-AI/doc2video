// SPDX-License-Identifier: AGPL-3.0-only
// Copyright 2026 JClawAI (https://jclawai.net)
/* Film language: which films are Japanese, what counts as CJK text, and the Japanese faces that stand in for the Chinese
 * ones. Shared by the browser (window.LANG, loaded by boot.js before look.js) and node (tools, tests).
 * A Japanese film (META.lang ja / ja-JP, or no lang and kana in its title) is drawn with <html lang="ja"> (boot.js), so
 * Chrome picks Japanese glyph variants and applies Japanese line breaking; its hand face is Klee One (the Japanese
 * original LXGW WenKai was made from), and a look's Chinese faces get their Japanese counterparts in front of them.
 * Everything else, Chinese films above all, is drawn exactly as before. */
(function (root) {
  const KANA = '\u3040-\u30ff\u31f0-\u31ff\uff66-\uff9f';   // hiragana, katakana (ー included), small katakana, half-width katakana
  const HAN = '\u3400-\u9fff';
  const COMPAT = '\uf900-\ufaff';   // CJK compatibility ideographs (some Japanese names)
  // CJK punctuation (、。「」『』【】〜・…) and the full-width forms (（）！？：Ａ１) are wide in Japanese text
  const WIDE_PUNCT = '\u3000-\u303f\uff01-\uff60\uffe0-\uffe6';

  /** a Japanese language tag: ja, ja-JP, ja_JP, jpn */
  const isJa = (lang) => /^(ja|jpn)([-_]|$)/i.test(String(lang || ''));
  /** a language written without spaces between words (Chinese, Japanese) */
  const unspacedLang = (lang) => /^(zh|ja|jpn|cmn|yue)([-_]|$)/i.test(String(lang || ''));
  /** the film's language from its META: META.lang, else ja when its title has kana, else '' (Chinese by default, as before) */
  const filmLang = (meta) => {
    const m = meta || {};
    if (m.lang) return String(m.lang);
    return new RegExp('[' + KANA + ']').test(String(m.title || '')) ? 'ja' : '';
  };

  /** CJK characters (one em wide, one spoken unit). Kana always count; CJK punctuation and full-width forms count in a
   *  Japanese film (a Chinese film keeps its old measure, Han only, plus kana it never has). */
  const cjkRe = (ja) => new RegExp('[' + HAN + KANA + (ja ? COMPAT + WIDE_PUNCT : '') + ']');

  // Japanese line breaking (kinsoku shori): never at the start of a line …
  const CLOSE_JA = '、。，．・：；？！‼⁇⁈⁉ー〜～…‥゛゜ゝゞヽヾ々〻ぁぃぅぇぉっゃゅょゎゕゖァィゥェォッャュョヮヵヶㇰ-ㇿ）］｝〕〉》」』】〙〗〟｠’”％‰℃°′″｡｣､･ｰﾞﾟ';
  // … and never at the end of one
  const OPEN_JA = '（［｛〔〈《「『【〘〖〝｟‘“｢';

  // the Japanese face put in front of each Chinese one (same role, Japanese glyphs); css: under engine/styles/
  const FACES_JA = {
    'LXGW WenKai': 'Klee One',
    'Kaiti SC': 'Klee One',
    'Noto Sans SC Variable': 'Noto Sans JP Variable',
    'Noto Sans SC': 'Noto Sans JP Variable',
    'Noto Serif SC Variable': 'Noto Serif JP Variable',
    'Noto Serif SC': 'Noto Serif JP Variable',
    'ZCOOL KuaiLe': 'Klee One',
    'Ma Shan Zheng': 'Klee One',
  };
  // kept in step with boot.js, which links these for a Japanese film (it runs before this file)
  const CSS_JA = ['_fonts/klee-one/400.css', '_fonts/klee-one/600.css', '_fonts/noto-sans-jp/wght.css', '_fonts/noto-serif-jp/wght.css'];

  /** a font stack for a Japanese film: each Chinese face gets its Japanese counterpart in front of it (once) */
  function jaStack(stack) {
    const items = String(stack).split(',').map((s) => s.trim()).filter(Boolean);
    const name = (s) => s.replace(/^['"]|['"]$/g, '');
    const have = new Set(items.map(name));
    const out = [];
    for (const it of items) {
      const ja = FACES_JA[name(it)];
      if (ja && !have.has(ja)) { out.push(`'${ja}'`); have.add(ja); }
      out.push(it);
    }
    return out.join(', ');
  }

  const meta = root.SCRIPT && root.SCRIPT.META;
  const lang = meta ? filmLang(meta) : '';
  const ja = isJa(lang);
  root.LANG = {
    lang, ja,
    isJa, unspacedLang, filmLang, cjkRe, jaStack, FACES_JA, CSS_JA, CLOSE_JA, OPEN_JA,
    /** the CJK test for this film's text */
    CJK: cjkRe(ja),
    /** a font stack for this film: Japanese faces first in a Japanese film, unchanged otherwise */
    stack: (s) => (ja ? jaStack(s) : s),
  };
  // the hand face's glyphs are loaded before the first frame, like LXGW WenKai's (main.js reads EXTRA_FONTS)
  if (ja && root.document) root.EXTRA_FONTS = (root.EXTRA_FONTS || []).concat(['400 40px "Klee One"', '700 40px "Klee One"']);
})(typeof window !== 'undefined' ? window : globalThis);
