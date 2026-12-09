import { test } from 'node:test';
import assert from 'node:assert/strict';
import { elevenLabsTts, estimateWords, OPENAI_TTS_BASE_URL, openaiTts, volcengineTts, wavSeconds } from './tts.js';

// a provider that never answers until the request's signal gives up
function hangingFetch(answers: number) {
  let calls = 0;
  const fetch = (_url: string, init: { signal: AbortSignal }) => {
    calls++;
    if (calls > answers) return new Promise((_, reject) => init.signal.addEventListener('abort', () => reject(init.signal.reason)));
    const body = { audio_base64: Buffer.from('mp3').toString('base64'), alignment: { characters: ['a'], character_start_times_seconds: [0], character_end_times_seconds: [0.1] } };
    return Promise.resolve(new Response(JSON.stringify(body), { status: 200 }));
  };
  return { fetch, calls: () => calls };
}

function withFakes(fetch: unknown, run: () => Promise<void>) {
  const realFetch = globalThis.fetch, realTimeout = AbortSignal.timeout;
  globalThis.fetch = fetch as typeof globalThis.fetch;
  // the 90 s deadline, shortened (and holding the event loop open, as AbortSignal.timeout's own timer doesn't)
  AbortSignal.timeout = () => { const c = new AbortController(); setTimeout(() => c.abort(new DOMException('timed out', 'TimeoutError')), 50); return c.signal; };
  return run().finally(() => { globalThis.fetch = realFetch; AbortSignal.timeout = realTimeout; });
}

test('a take that never answers times out and is asked again, even with a stop signal', async () => {
  const f = hangingFetch(0);
  let n = 0;
  const flaky = (url: string, init: { signal: AbortSignal }) => (n++ === 0 ? f.fetch(url, init) : hangingFetch(1).fetch(url, init));
  await withFakes(flaky, async () => {
    const out = await elevenLabsTts('k').synth('hello', { voice: 'v', signal: new AbortController().signal });
    assert.equal(out.words.length, 1);
    assert.equal(n, 2);
  });
});

test('stopping a film ends a waiting take at once, without asking again', async () => {
  const f = hangingFetch(0);
  await withFakes(f.fetch, async () => {
    const stop = new AbortController();
    setTimeout(() => stop.abort(), 10);
    await assert.rejects(elevenLabsTts('k').synth('hello', { voice: 'v', signal: stop.signal }), { name: 'AbortError' });
    assert.equal(f.calls(), 1);
  });
});

/** a fetch that answers like the service and keeps what it was asked */
function recording(body: (url: string) => string) {
  const calls: { url: string; headers: Record<string, string> }[] = [];
  const fetch = (url: string, init: { headers: Record<string, string> }) => {
    calls.push({ url, headers: init.headers });
    return Promise.resolve(new Response(body(url), { status: 200 }));
  };
  return { fetch, calls };
}

test('both voices go to the address they are given, with the path the service expects', async () => {
  const eleven = JSON.stringify({ audio_base64: Buffer.from('mp3').toString('base64'), alignment: { characters: ['a'], character_start_times_seconds: [0], character_end_times_seconds: [0.1] } });
  const volc = [JSON.stringify({ data: Buffer.from('mp3').toString('base64') }), JSON.stringify({ sentence: { words: [{ word: 'a', startTime: 0, endTime: 0.1 }] } }), JSON.stringify({ code: 20000000 })].join('\n');
  const r = recording((url) => (url.includes('elevenlabs') ? eleven : volc));
  await withFakes(r.fetch, async () => {
    await elevenLabsTts('k', undefined, { baseUrl: 'http://gw.test/tts/elevenlabs/' }).synth('hello', { voice: 'v1', signal: new AbortController().signal });
    await volcengineTts('k', { baseUrl: 'http://gw.test/tts/volcengine' }).synth('你好', { voice: 'zh_male_yuanboxiaoshu_uranus_bigtts', signal: new AbortController().signal });
  });
  assert.equal(r.calls[0].url, 'http://gw.test/tts/elevenlabs/v1/text-to-speech/v1/with-timestamps?output_format=mp3_44100_128');
  assert.equal(r.calls[1].url, 'http://gw.test/tts/volcengine/api/v3/tts/unidirectional');
});

test('without an address the voices go to the services themselves, as before', async () => {
  const r = recording(() => JSON.stringify({ audio_base64: Buffer.from('mp3').toString('base64'), alignment: { characters: ['a'], character_start_times_seconds: [0], character_end_times_seconds: [0.1] } }));
  await withFakes(r.fetch, () => elevenLabsTts('k').synth('hello', { voice: 'v1', signal: new AbortController().signal }).then(() => {}));
  assert.ok(r.calls[0].url.startsWith('https://api.elevenlabs.io/v1/text-to-speech/v1/'));
});

test("ElevenLabs is told the film's language, and reads it from the text when the code is not taken", async () => {
  const ok = JSON.stringify({ audio_base64: Buffer.from('mp3').toString('base64'), alignment: { characters: ['a'], character_start_times_seconds: [0], character_end_times_seconds: [0.1] } });
  const bodies: Record<string, unknown>[] = [];
  let refuse = false;
  const fetch = (_url: string, init: { body: string }) => {
    const b = JSON.parse(init.body); bodies.push(b);
    return Promise.resolve(refuse && b.language_code ? new Response('{"detail":"unsupported language"}', { status: 400 }) : new Response(ok, { status: 200 }));
  };
  await withFakes(fetch as never, async () => {
    await elevenLabsTts('k').synth('¿Qué tal?', { voice: 'v1', lang: 'es', signal: new AbortController().signal });
    refuse = true;
    await elevenLabsTts('k').synth('Salut', { voice: 'v1', lang: 'xx', signal: new AbortController().signal });
  });
  assert.equal(bodies[0].language_code, 'es');
  assert.equal(bodies[1].language_code, 'xx');
  assert.equal(bodies[2].language_code, undefined);
  assert.equal(bodies.length, 3);
});

/** a WAV of `seconds` of 24 kHz mono 16-bit tone */
function wav(seconds: number): Buffer {
  const n = Math.round(seconds * 24000), pcm = Buffer.alloc(n * 2), head = Buffer.alloc(44);
  for (let i = 0; i < n; i++) pcm.writeInt16LE(Math.round(8000 * Math.sin(i / 10)), i * 2);
  head.write('RIFF', 0); head.writeUInt32LE(36 + pcm.length, 4); head.write('WAVEfmt ', 8); head.writeUInt32LE(16, 16); head.writeUInt16LE(1, 20); head.writeUInt16LE(1, 22);
  head.writeUInt32LE(24000, 24); head.writeUInt32LE(48000, 28); head.writeUInt16LE(2, 32); head.writeUInt16LE(16, 34); head.write('data', 36); head.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([head, pcm]);
}

test('a WAV says how long it is, a streamed one with no data size too; anything else does not', () => {
  assert.equal(wavSeconds(wav(1.5)), 1.5);
  const streamed = wav(2); streamed.writeUInt32LE(0xffffffff, 40);
  assert.equal(wavSeconds(streamed), 2);
  assert.equal(wavSeconds(Buffer.from('ID3 not a wav at all, an mp3 header and more bytes to pass the length check')), undefined);
});

test('estimated times cover every character in order, end inside the take and pause longer at punctuation', () => {
  const w = estimateWords('今日は、晴れ。', 2);
  assert.equal(w.length, 7);
  assert.deepEqual(w.map((x) => x.word).join(''), '今日は、晴れ。');
  for (let i = 1; i < w.length; i++) assert.ok(w[i].startTime >= w[i - 1].startTime);
  assert.ok(w[0].startTime > 0 && w.at(-1)!.endTime <= 2);
  const len = (x: { startTime: number; endTime: number }) => x.endTime - x.startTime;
  assert.ok(len(w[3]) > len(w[2]), 'the comma takes longer than a kana');
});

test('the OpenAI-compatible voice asks APIRouter for WAV with the voice, speed and tone, and estimates the timing', async () => {
  const asked: { url: string; auth: string | null; body: Record<string, unknown> }[] = [];
  const fake = async (url: string, init: { headers: Record<string, string>; body: string }) => {
    asked.push({ url, auth: init.headers.Authorization, body: JSON.parse(init.body) });
    return new Response(wav(1.2), { status: 200, headers: { 'content-type': 'audio/wav' } });
  };
  await withFakes(fake, async () => {
    const out = await openaiTts('sk-test').synth('こんにちは。', { voice: 'marin', rate: 10, instruction: '落ち着いた解説の口調で' });
    assert.equal(asked[0].url, `${OPENAI_TTS_BASE_URL}/audio/speech`);
    assert.equal(asked[0].auth, 'Bearer sk-test');
    assert.deepEqual(asked[0].body, { model: 'gpt-4o-mini-tts', voice: 'marin', input: 'こんにちは。', response_format: 'wav', speed: 1.1, instructions: '落ち着いた解説の口調で' });
    assert.equal(out.words.length, 6);
    // tts-1 refuses instructions: they are left out; a base URL of the user's own is used as given
    await openaiTts('k', { baseUrl: 'https://relay.example.com/v1/', model: 'tts-1' }).synth('hi', { voice: 'alloy', instruction: 'calm' });
    assert.equal(asked[1].url, 'https://relay.example.com/v1/audio/speech');
    assert.equal(asked[1].body.instructions, undefined);
  });
});

test('an OpenAI-compatible answer that is not audio fails the take, saying what came back', async () => {
  const fake = async () => new Response('{"error":"no"}', { status: 200, headers: { 'content-type': 'application/json' } });
  await withFakes(fake, async () => {
    await assert.rejects(openaiTts('k').synth('x', { voice: 'marin' }), /no WAV audio \(application\/json/);
  });
});
