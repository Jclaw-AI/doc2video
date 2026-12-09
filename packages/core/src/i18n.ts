// The core's own messages (errors, checks, progress notes) in the user's language. The panel has its own dictionaries;
// the core has few enough strings to keep each one as a zh / en / ja triple where it is used.
import { spawnSync } from 'node:child_process';
import { loadConfig } from './config.js';
import type { Locale, LocalePref } from './types.js';

/** macOS's preferred languages (what the user sees the system in; a terminal's LANG is often en_US regardless) */
let appleLanguage: string | undefined;
function macLanguage(): string {
  if (appleLanguage === undefined) {
    appleLanguage = '';
    if (process.platform === 'darwin') {
      const r = spawnSync('defaults', ['read', '-g', 'AppleLanguages'], { encoding: 'utf8', timeout: 2000 });
      appleLanguage = /"?([a-zA-Z]{2,3}(?:-[\w-]+)?)"?/.exec(r.stdout || '')?.[1] ?? '';
    }
  }
  return appleLanguage;
}

/** a language tag as one of the interface's languages: ja, zh, else en */
export const asLocale = (tag: string): Locale => (/^ja/i.test(tag) ? 'ja' : /^zh/i.test(tag) ? 'zh' : 'en');

/** the system's language: ja for Japanese, zh for any Chinese locale, else en — on a Mac its own setting, the same one
 *  the panel sees */
export function systemLocale(): Locale {
  const mac = macLanguage();
  if (mac) return asLocale(mac);
  const env = process.env.LC_ALL || process.env.LC_MESSAGES || process.env.LANG || '';
  const tag = env && env !== 'C' && env !== 'POSIX' ? env : Intl.DateTimeFormat().resolvedOptions().locale;
  return asLocale(tag);
}

export const resolveLocale = (pref?: LocalePref): Locale => (!pref || pref === 'auto' ? systemLocale() : pref);

/** the language the user chose in settings (or the system's), read fresh so a change applies at once */
export const locale = (): Locale => resolveLocale(loadConfig().locale);

/** the message in a language: Chinese, English or Japanese */
export const pick = (l: Locale, zh: string, en: string, ja: string): string => (l === 'zh' ? zh : l === 'ja' ? ja : en);

/** pick the message for the current language */
export const tr = (zh: string, en: string, ja: string): string => pick(locale(), zh, en, ja);
