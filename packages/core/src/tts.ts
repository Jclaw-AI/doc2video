// SPDX-License-Identifier: AGPL-3.0-only
// Copyright 2026 JClawAI (https://jclawai.net)
// The narration services as the core uses them: which key and address each takes, and the tone a narrator is asked for.
// The OpenAI-compatible service (APIRouter by default) needs no key of its own: with none set it speaks with the
// APIRouter key the models use, so one key is enough for a whole film.
import { elevenLabsTts, openaiTts, volcengineTts, type TtsProvider } from '@doc2video/voice';
import type { Config } from './config.js';
import type { TtsProviderId } from './types.js';

export const TTS_PROVIDERS: TtsProviderId[] = ['openai', 'elevenlabs', 'volcengine'];

/** the key a service speaks with: its own, or (OpenAI-compatible only) the APIRouter model key */
export function ttsKey(cfg: Pick<Config, 'tts' | 'keys'>, p: TtsProviderId): string | undefined {
  return (p === 'openai' ? cfg.tts.openai || cfg.keys.apirouter : cfg.tts[p]) || undefined;
}

/** which services can speak now */
export const ttsConfigured = (cfg: Pick<Config, 'tts' | 'keys'>): Record<TtsProviderId, boolean> =>
  Object.fromEntries(TTS_PROVIDERS.map((p) => [p, !!ttsKey(cfg, p)])) as Record<TtsProviderId, boolean>;

/** the service, ready to speak with `key`. The OpenAI-compatible one borrowing the APIRouter key also takes the user's
 *  own APIRouter address, when they set one */
export function ttsFor(cfg: Pick<Config, 'tts' | 'keys' | 'baseUrls' | 'ttsBaseUrls' | 'ttsModels'>, p: TtsProviderId, key: string): TtsProvider {
  if (p === 'openai') return openaiTts(key, { baseUrl: cfg.ttsBaseUrls?.openai || (cfg.tts.openai ? undefined : cfg.baseUrls.apirouter), model: cfg.ttsModels?.openai });
  if (p === 'elevenlabs') return elevenLabsTts(key, undefined, { baseUrl: cfg.ttsBaseUrls?.elevenlabs });
  return volcengineTts(key, { baseUrl: cfg.ttsBaseUrls?.volcengine });
}

/** the tone a narrator is asked for, in the film's language (Volcengine and gpt-4o-mini-tts read it; ElevenLabs does not) */
export function narratorTone(lang = 'ja'): string {
  if (/^zh(-|$)/.test(lang)) return '像跟朋友分享一个实用的发现，语气轻松、真诚、自然，有轻重缓急';
  if (/^ja(-|$)/.test(lang)) return '役に立つ発見を友人に話すように、落ち着いて誠実に、自然な抑揚とメリハリをつけて読んでください。';
  return 'Like sharing a useful find with a friend: relaxed, sincere and natural, with emphasis where it matters.';
}

/** the sentence a voice is heard saying before it is chosen, in the interface's language (the same for every voice of
 *  a language, so they compare fairly) */
export function previewLine(locale: string): string {
  if (locale === 'zh') return '你好，我来给你的视频配音。我们一句一句，把道理讲清楚。';
  if (locale === 'ja') return 'こんにちは。あなたの動画のナレーションを担当します。一つずつ、わかりやすくお伝えします。';
  return 'Hi, I will narrate your video, one clear idea at a time.';
}
