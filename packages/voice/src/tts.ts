// Text-to-speech providers. Each returns the audio (mp3) and per-word timestamps (Chinese: one entry per character),
// which narrate() uses to cut a page-long utterance back into cues and to place words on the timeline.
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';

export interface WordTime { word: string; startTime: number; endTime: number }
export interface SynthResult { audio: Buffer; words: WordTime[] }

export interface SynthOptions {
  voice: string;
  /** -50..100 (Volcengine speech_rate); ElevenLabs and OpenAI map it onto speed */
  rate?: number;
  /** a tone instruction in the voice's language, e.g. relaxed and sincere, like sharing a find with a friend
   *  (Volcengine; OpenAI's gpt-4o-mini-tts reads it as `instructions`) */
  instruction?: string;
  pitch?: number;
  /** the language of the text (ISO 639-1: es, fr, fa…), so a short line is not taken for another (ElevenLabs only) */
  lang?: string;
  signal?: AbortSignal;
}

export interface TtsProvider {
  readonly id: 'openai' | 'volcengine' | 'elevenlabs';
  /** 'estimated': the service gives no timestamps; the words' times are spread over the take by their length, so
   *  narrate() asks for one take per cue (the cut between cues is then exact) */
  readonly timestamps?: 'estimated';
  synth(text: string, opts: SynthOptions): Promise<SynthResult>;
}

async function retry<T>(fn: () => Promise<T>, tries = 4): Promise<T> {
  let last: unknown;
  for (let i = 0; i < tries; i++) {
    try { return await fn(); } catch (e) { last = e; if ((e as Error).name === 'AbortError' || e instanceof Mismatch) break; await new Promise((r) => setTimeout(r, 1500 * (i + 1))); }
  }
  throw last;
}

/**
 * A request's signal: the caller's stop, and its own deadline. The deadline holds even when the caller passes a stop
 * signal (as narrating a film always does), so a provider that stops answering fails the take, and retry asks again,
 * instead of the request waiting forever.
 */
function deadline(stop: AbortSignal | undefined, ms = 90_000): AbortSignal {
  const timeout = AbortSignal.timeout(ms);
  return stop ? AbortSignal.any([stop, timeout]) : timeout;
}

/** The voice is not one this resource serves (or not one the account has): the next resource may serve it. */
class Mismatch extends Error {}

/**
 * The resources a Volcengine voice may belong to, the likeliest first: TTS 2.0 presets (…_uranus_bigtts), TTS 1.0
 * presets (…_moon_bigtts, …_mars_bigtts and the rest of the 1.0 library), cloned voices (S_…). A voice sent to the
 * wrong one fails with a mismatch, which is also all an unknown id gets.
 */
export function volcengineResources(voice: string): string[] {
  if (voice.startsWith('S_')) return ['seed-icl-2.0', 'seed-icl-1.0'];
  if (/_uranus_/.test(voice)) return ['seed-tts-2.0', 'seed-tts-1.0'];
  if (/_(moon|mars|saturn)_|_bigtts$/.test(voice)) return ['seed-tts-1.0', 'seed-tts-2.0'];
  return ['seed-tts-2.0', 'seed-tts-1.0', 'seed-icl-2.0', 'seed-icl-1.0'];
}
/** voice → the resource that served it, so a whole film asks once */
const resolved = new Map<string, string>();

/** where a service is reached: its own address when absent, else a gateway that forwards the same paths to it */
export interface TtsEndpoint { baseUrl?: string }
const base = (endpoint: TtsEndpoint, own: string) => (endpoint.baseUrl || own).replace(/\/+$/, '');

/**
 * Volcengine TTS (v3 unidirectional HTTP): preset voices of TTS 2.0 and 1.0, and cloned voices (S_…). The key is the
 * new console's API key, or an older app's credentials written "AppID:Access Token".
 */
export function volcengineTts(apiKey: string, endpoint: TtsEndpoint = {}): TtsProvider {
  const app = /^(\d+):(\S+)$/.exec(apiKey.trim());
  const auth: Record<string, string> = app ? { 'X-Api-App-Id': app[1], 'X-Api-Access-Key': app[2] } : { 'X-Api-Key': apiKey };
  const once = async (text: string, o: SynthOptions, resource: string): Promise<SynthResult> => {
    const req: Record<string, unknown> = { text, speaker: o.voice, audio_params: { format: 'mp3', sample_rate: 24000, speech_rate: o.rate ?? 0, enable_subtitle: true, enable_timestamp: true } };   // timestamps: 2.0 reads the first, 1.0 the second
    if (o.pitch != null) req.additions = JSON.stringify({ post_process: { pitch: o.pitch } });   // semitones; only honoured inside additions
    if (o.instruction) req.context_texts = [o.instruction];                                        // must be top-level
    const res = await fetch(`${base(endpoint, 'https://openspeech.bytedance.com')}/api/v3/tts/unidirectional`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...auth, 'X-Api-Resource-Id': resource, 'X-Api-Request-Id': crypto.randomUUID() },
      body: JSON.stringify({ req_params: req }),
      signal: deadline(o.signal),
    });
    const raw = await res.text(), chunks: Buffer[] = [], words: WordTime[] = [];
    let err: string | null = null;
    for (const line of raw.split('\n')) {
      if (!line.trim()) continue;
      let f;
      try { f = JSON.parse(line); } catch { err = line.slice(0, 200); continue; }
      if (f.data) chunks.push(Buffer.from(f.data, 'base64'));
      if (f.sentence?.words) words.push(...f.sentence.words);
      if (f.code && f.code !== 20000000) err = `code=${f.code} ${f.message ?? ''}`;
    }
    if (err && /mismatch/i.test(err)) throw new Mismatch(err);
    if (res.status !== 200 || err || !chunks.length || !words.length) throw new Error(`Volcengine TTS ${res.status} ${err ?? 'returned no audio'}`);
    return { audio: Buffer.concat(chunks), words };
  };
  return {
    id: 'volcengine',
    async synth(text, o) {
      const known = resolved.get(o.voice);
      if (known) return retry(() => once(text, o, known));
      let last: unknown;
      for (const r of volcengineResources(o.voice)) {
        try { const out = await retry(() => once(text, o, r)); resolved.set(o.voice, r); return out; }
        catch (e) { last = e; if (!(e instanceof Mismatch)) throw e; }
      }
      throw new VoiceNotFound(o.voice, (last as Error).message);
    },
  };
}

/** no Volcengine resource serves this voice for this key: a wrong id, or a voice the account has not enabled */
export class VoiceNotFound extends Error {
  constructor(readonly voice: string, detail: string) { super(`Volcengine voice ${voice} not found for this key (${detail})`); this.name = 'VoiceNotFound'; }
}

/** ElevenLabs text-to-speech with character-level timestamps. v4 Turbo by default (2026-10-28): half the price of
 *  Multilingual v2 ($0.04 against $0.08 per 1,000 characters), second on Artificial Analysis's blind TTS arena (behind v4
 *  at full price), and it reads years and sums ("1582", "$1,000,000") as a narrator would. Turbo v2.5 is deprecated, and
 *  Flash v2.5 is a small model that misreads numbers. At most 10,000 characters a take (a page is a few hundred). A
 *  cached page keeps its audio whatever model made it, so a film narrated before keeps it until its words change */
export function elevenLabsTts(apiKey: string, model = 'eleven_v4_turbo', endpoint: TtsEndpoint = {}): TtsProvider {
  return {
    id: 'elevenlabs',
    synth: (text, o) => retry(async () => {
      const speed = Math.min(1.2, Math.max(0.7, 1 + (o.rate ?? 0) / 100));
      const ask = (lang?: string) => fetch(`${base(endpoint, 'https://api.elevenlabs.io')}/v1/text-to-speech/${encodeURIComponent(o.voice)}/with-timestamps?output_format=mp3_44100_128`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'xi-api-key': apiKey },
        body: JSON.stringify({ text, model_id: model, ...(lang ? { language_code: lang } : {}), voice_settings: { stability: 0.5, similarity_boost: 0.75, speed } }),
        signal: deadline(o.signal),
      });
      let res = await ask(o.lang);
      // a language the model doesn't take by its code: it tells the language from the text itself
      if (o.lang && (res.status === 400 || res.status === 422)) res = await ask();
      if (!res.ok) throw new Error(`ElevenLabs ${res.status} ${(await res.text()).slice(0, 200)}`);
      const j = (await res.json()) as { audio_base64: string; alignment?: { characters: string[]; character_start_times_seconds: number[]; character_end_times_seconds: number[] } };
      const a = j.alignment;
      if (!a) throw new Error('ElevenLabs returned no timestamps');
      const words = a.characters.map((ch, i) => ({ word: ch, startTime: a.character_start_times_seconds[i], endTime: a.character_end_times_seconds[i] }));
      return { audio: Buffer.from(j.audio_base64, 'base64'), words };
    }),
  };
}

/** the length of a WAV file's audio in seconds (its data chunk over its byte rate), undefined when it is not one */
export function wavSeconds(b: Buffer): number | undefined {
  if (b.length < 44 || b.toString('ascii', 0, 4) !== 'RIFF' || b.toString('ascii', 8, 12) !== 'WAVE') return undefined;
  let byteRate = 0;
  for (let i = 12; i + 8 <= b.length;) {
    const id = b.toString('ascii', i, i + 4);
    let size = b.readUInt32LE(i + 4);
    if (id === 'fmt ') byteRate = b.readUInt32LE(i + 16);
    if (id === 'data') {
      // a streamed WAV may say 0 or 0xFFFFFFFF for its data size: the rest of the file is the data
      if (!size || size === 0xffffffff || i + 8 + size > b.length) size = b.length - i - 8;
      return byteRate ? size / byteRate : undefined;
    }
    i += 8 + size + (size & 1);
  }
  return undefined;
}

/** how long a character takes to say, relative to a letter: pauses at punctuation, little for a space */
function weight(ch: string): number {
  if (/\s/u.test(ch)) return 0.3;
  if (/[。．.!?！？]/u.test(ch)) return 3;
  if (/[、，,;；:：]/u.test(ch)) return 2;
  if (/[\p{P}\p{S}]/u.test(ch)) return 0.5;
  return 1;
}

/**
 * Per-character times spread over a take of `seconds` by each character's weight, for a service that gives none: one
 * entry per character (Array.from order), like ElevenLabs' character alignment. A little of each end is left as the
 * take's own lead-in and tail.
 */
export function estimateWords(text: string, seconds: number): WordTime[] {
  const chars = Array.from(text);
  const total = chars.reduce((a, c) => a + weight(c), 0) || 1;
  const lead = Math.min(0.1, seconds * 0.03), span = Math.max(0, seconds - lead - Math.min(0.15, seconds * 0.04));
  let t = lead;
  return chars.map((ch) => {
    const d = (span * weight(ch)) / total;
    const w = { word: ch, startTime: +t.toFixed(3), endTime: +(t + d).toFixed(3) };
    t += d;
    return w;
  });
}

/** the OpenAI-compatible endpoint narration uses by default: APIRouter, one key for the models and the voice */
export const OPENAI_TTS_BASE_URL = 'https://apirouter.jp/v1';
export const OPENAI_TTS_MODEL = 'gpt-4o-mini-tts';

/**
 * An OpenAI-compatible text-to-speech endpoint (POST {base}/audio/speech): OpenAI itself, or a gateway such as
 * APIRouter that serves the same API. gpt-4o-mini-tts speaks Japanese, English, Chinese and many more with the same
 * voices, and takes a tone instruction. It returns no timestamps, so they are estimated (timestamps: 'estimated').
 * Asks for WAV so the take's length is known without decoding it.
 */
export function openaiTts(apiKey: string, o: { baseUrl?: string; model?: string } = {}): TtsProvider {
  const url = `${(o.baseUrl || OPENAI_TTS_BASE_URL).replace(/\/+$/, '')}/audio/speech`;
  const model = o.model || OPENAI_TTS_MODEL;
  return {
    id: 'openai',
    timestamps: 'estimated',
    synth: (text, s) => retry(async () => {
      const speed = Math.min(1.5, Math.max(0.6, 1 + (s.rate ?? 0) / 100));
      const res = await fetch(url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${apiKey}` },
        // tts-1 and tts-1-hd refuse instructions; only gpt-4o-mini-tts (and later) take them
        body: JSON.stringify({ model, voice: s.voice, input: text, response_format: 'wav', speed, ...(s.instruction && !/^tts-1/.test(model) ? { instructions: s.instruction } : {}) }),
        signal: deadline(s.signal),
      });
      if (!res.ok) throw new Error(`OpenAI-compatible TTS ${res.status} ${(await res.text()).slice(0, 200)}`);
      const audio = Buffer.from(await res.arrayBuffer());
      const seconds = wavSeconds(audio);
      if (!seconds) throw new Error(`OpenAI-compatible TTS returned no WAV audio (${res.headers.get('content-type') ?? 'no content type'}, ${audio.length} bytes)`);
      return { audio, words: estimateWords(text, seconds) };
    }),
  };
}

/** gpt-4o-mini-tts's voices: every one speaks every language it knows, Japanese included. marin and cedar first: the
 *  most natural of them */
export const OPENAI_VOICES: Voice[] = [
  { provider: 'openai', id: 'marin', name: 'Marin', gender: 'female' },
  { provider: 'openai', id: 'cedar', name: 'Cedar', gender: 'male' },
  { provider: 'openai', id: 'coral', name: 'Coral', gender: 'female' },
  { provider: 'openai', id: 'ash', name: 'Ash', gender: 'male' },
  { provider: 'openai', id: 'sage', name: 'Sage', gender: 'female' },
  { provider: 'openai', id: 'ballad', name: 'Ballad', gender: 'male' },
  { provider: 'openai', id: 'nova', name: 'Nova', gender: 'female' },
  { provider: 'openai', id: 'onyx', name: 'Onyx', gender: 'male' },
  { provider: 'openai', id: 'shimmer', name: 'Shimmer', gender: 'female' },
  { provider: 'openai', id: 'echo', name: 'Echo', gender: 'male' },
  { provider: 'openai', id: 'alloy', name: 'Alloy' },
  { provider: 'openai', id: 'fable', name: 'Fable' },
  { provider: 'openai', id: 'verse', name: 'Verse', gender: 'male' },
];

export interface Voice { provider: TtsProvider['id']; id: string; name: string; gender?: 'female' | 'male'; lang?: string; /** a hosted sample (ElevenLabs) */ previewUrl?: string; /** added by the user by its id (「我的音色」) */ mine?: boolean }

/**
 * Volcengine preset narrators (TTS 2.0), chosen for explainers: the four flagship voices, then narrators and
 * presenters. Earlier presets that left the list (甜美小源, 温暖阿虎, 爽快思思) still speak, and still have samples, for
 * the films that use them.
 */
export const VOLCENGINE_VOICES: Voice[] = [
  { provider: 'volcengine', id: 'zh_male_yuanboxiaoshu_uranus_bigtts', name: '渊博小叔', gender: 'male', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_female_vv_uranus_bigtts', name: 'Vivi', gender: 'female', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_male_m191_uranus_bigtts', name: '云舟', gender: 'male', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_female_xiaohe_uranus_bigtts', name: '小何', gender: 'female', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_male_taocheng_uranus_bigtts', name: '小天', gender: 'male', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_female_cancan_uranus_bigtts', name: '知性灿灿', gender: 'female', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_male_cixingjieshuonan_uranus_bigtts', name: '磁性解说男声', gender: 'male', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_female_zhixingnv_uranus_bigtts', name: '知性女声', gender: 'female', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_male_jieshuoxiaoming_uranus_bigtts', name: '解说小明', gender: 'male', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_female_liuchangnv_uranus_bigtts', name: '流畅女声', gender: 'female', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_male_ruyayichen_uranus_bigtts', name: '儒雅逸辰', gender: 'male', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_female_qinqienv_uranus_bigtts', name: '亲切女声', gender: 'female', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_male_dongfanghaoran_uranus_bigtts', name: '东方浩然', gender: 'male', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_female_yingyujiaoxue_uranus_bigtts', name: 'Tina 老师', gender: 'female', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_male_shenyeboke_uranus_bigtts', name: '深夜播客', gender: 'male', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_female_wenroushunv_uranus_bigtts', name: '温柔淑女', gender: 'female', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_male_xuanyijieshuo_uranus_bigtts', name: '悬疑解说', gender: 'male', lang: 'zh' },
  { provider: 'volcengine', id: 'zh_male_yangguangqingnian_uranus_bigtts', name: '阳光青年', gender: 'male', lang: 'zh' },
];

/**
 * The preview of a built-in Volcengine voice, generated once and shipped with Studio (samples/<id>.mp3), so listening
 * to a voice never spends the user's TTS credit. ElevenLabs voices carry their own hosted previewUrl.
 */
export function bundledSample(id: string): string | undefined {
  if (!/^[\w.-]+$/.test(id)) return undefined;
  // found through the package itself, so it still resolves when the code is bundled (the desktop app)
  const f = path.join(path.dirname(createRequire(import.meta.url).resolve('@doc2video/voice/package.json')), 'samples', `${id}.mp3`);
  return fs.existsSync(f) ? f : undefined;
}

/** Why the ElevenLabs voice list could not be read: the key lacks the Voices permission, the key is wrong, ElevenLabs
 * could not be reached, or something else (detail says what). */
export type ElevenLabsProblem = 'permission' | 'key' | 'network' | 'other';
export class ElevenLabsError extends Error {
  constructor(readonly problem: ElevenLabsProblem, detail: string) { super(`ElevenLabs voices: ${detail}`); this.name = 'ElevenLabsError'; }
}

/** ElevenLabs' default voices, which every account can speak with: listed when the key may speak but not read voices.
 * Their samples are spoken with the key, like any voice without a hosted preview. */
export const ELEVENLABS_DEFAULT_VOICES: Voice[] = [
  { provider: 'elevenlabs', id: 'hpp4J3VqNfWAUOO0d1Us', name: 'Bella - Professional, Bright, Warm', gender: 'female' },
  { provider: 'elevenlabs', id: 'gOupLcAkjEnguROwi4oS', name: 'Darian - Warm Grounded Storyteller', gender: 'male' },
  { provider: 'elevenlabs', id: 'OZ0L6eISlOejga3XjDFt', name: 'Talia - Warm Soft Guide', gender: 'female' },
  { provider: 'elevenlabs', id: 'WQP7cQUF5aAS6Axh5yaa', name: 'Elara - Crisp Pro Narrator', gender: 'female' },
  { provider: 'elevenlabs', id: 'jSuBIjxMKhqIfb0wCK1F', name: 'Baxter - Dry Calm Aussie', gender: 'male' },
  { provider: 'elevenlabs', id: '6WwXjDDEMyNmFG95zycZ', name: 'Eldrin - Crisp British Baritone', gender: 'male' },
  { provider: 'elevenlabs', id: 'fs2OqxduwXgp9foh2xjK', name: 'Callum - Husky Trickster', gender: 'male' },
  { provider: 'elevenlabs', id: 'dvbL7qkNGZY1IqPGZAjM', name: 'Elowen - Upbeat Modern Narrator' },
  { provider: 'elevenlabs', id: '10NkTYmU7tSz3Kkl3Lex', name: 'Kaelen - Amateur Warrior', gender: 'male' },
  { provider: 'elevenlabs', id: 'ktkP7Nsj67dw2zcplQYt', name: 'Lawrence - Bright and Informative', gender: 'male' },
  { provider: 'elevenlabs', id: 'BFd5oBc2DDna33pSi4Gf', name: 'Alicia - Polished Global Anchor', gender: 'female' },
  { provider: 'elevenlabs', id: 'QtY3JBOUKEB5xzrRfOKc', name: 'Maisie - Friendly Casual Neighbor', gender: 'female' },
  { provider: 'elevenlabs', id: '7QN34D2r3hCNwbOYIeK0', name: 'Warren - Effortless and Cool', gender: 'male' },
  { provider: 'elevenlabs', id: 'g7LVvkPWALzPxOQbF6OE', name: 'Jade - Upbeat and Natural', gender: 'female' },
  { provider: 'elevenlabs', id: 'l7kNoIfnJKPg7779LI2t', name: 'Eddie - Natural and Helpful', gender: 'male' },
  { provider: 'elevenlabs', id: 'AaOhDHYJ1XLZk74lXhdE', name: 'Caleb - Trusted Guide', gender: 'male' },
  { provider: 'elevenlabs', id: '8dEUmyPMdDdK91vboYih', name: 'Sawyer - Midnight Storyteller', gender: 'male' },
  { provider: 'elevenlabs', id: 'fnYMz3F5gMEDGMWcH1ex', name: 'Finley - Articulate Anchor', gender: 'male' },
  { provider: 'elevenlabs', id: '22N9cF8z0o7y23njdyaY', name: 'Florence - Atmospheric Storyteller', gender: 'female' },
  { provider: 'elevenlabs', id: 'pNInz6obpgDQGcFmaJgB', name: 'Adam - Dominant, Firm', gender: 'male' },
  { provider: 'elevenlabs', id: 'FrS6cKLB1wg4WYgPa9GW', name: 'Wyatt - Seasoned Mentor', gender: 'male' },
];

/** The user's ElevenLabs voices (their library includes the premade ones). Throws an ElevenLabsError saying why not. */
export async function listElevenLabsVoices(apiKey: string): Promise<Voice[]> {
  let res: Response;
  try {
    res = await fetch('https://api.elevenlabs.io/v2/voices?page_size=100', { headers: { 'xi-api-key': apiKey }, signal: AbortSignal.timeout(15_000) });
  } catch (e) {
    const err = e as Error & { cause?: { code?: string; message?: string } };
    throw new ElevenLabsError('network', err.cause?.code || err.cause?.message || err.message);
  }
  if (!res.ok) {
    const body = await res.text().catch(() => '');
    let status = '', message = '';
    try { const d = JSON.parse(body).detail; status = d?.status || d?.code || ''; message = d?.message || (typeof d === 'string' ? d : ''); } catch {}
    const problem: ElevenLabsProblem = status === 'missing_permissions' || /permission/i.test(message) ? 'permission'
      : res.status === 401 || /invalid_api_key|unauthorized/.test(status) ? 'key' : 'other';
    throw new ElevenLabsError(problem, `${res.status} ${message || status || body.slice(0, 200)}`.trim());
  }
  const j = (await res.json()) as { voices: { voice_id: string; name: string; labels?: { gender?: string }; preview_url?: string }[] };
  return j.voices.map((v) => ({ provider: 'elevenlabs', id: v.voice_id, name: v.name, previewUrl: v.preview_url, gender: v.labels?.gender === 'female' ? 'female' : v.labels?.gender === 'male' ? 'male' : undefined }));
}
