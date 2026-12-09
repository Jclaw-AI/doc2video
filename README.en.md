<p align="center">
  <img src="docs/brand/hero.png" alt="doc2video — Explainer videos in Japanese, directed by AI." width="100%">
</p>

<p align="center"><b>Give it an idea or your material: an AI director drafts the storyboard, writes and voices the narration, draws every page and delivers a finished explainer video, in Japanese first.</b></p>

<p align="center">
  <a href="https://github.com/Jclaw-AI/doc2video/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Jclaw-AI/doc2video/ci.yml?branch=main&style=for-the-badge&label=CI&labelColor=0A0D14&color=00D2FF"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/License-AGPL_3.0-2E5BFF?style=for-the-badge&labelColor=0A0D14"></a>
  <a href="https://apirouter.jp/register?utm_source=github&utm_medium=readme&utm_campaign=doc2video"><img alt="Powered by APIRouter" src="https://img.shields.io/badge/Powered_by-APIRouter-2E5BFF?style=for-the-badge&labelColor=0A0D14"></a>
  <a href="https://jclawai.net"><img alt="JClawAI" src="https://img.shields.io/badge/JClawAI-open_source-00D2FF?style=for-the-badge&labelColor=0A0D14"></a>
</p>

<p align="center"><a href="README.md">日本語</a> · <b>English</b> · <a href="#getting-started">Getting started</a> · <a href="https://jclawai.net">jclawai.net</a></p>

> doc2video is an independent derivative of [Frametell](https://github.com/sitor-ai/frametell) (© Hangzhou Sitor Cloud Technology Co., Ltd., AGPL-3.0-only), forked from commit `2fe598d` and modified by JClawAI for Japanese. It is not an official or Japanese edition of Frametell, is not affiliated with Sitor AI, and is not endorsed by them. Thanks to its authors.

## Features

- **Start from one sentence or from your material.** "Explain the uncertainty principle" is enough; notes, Word, PDF, PowerPoint, EPUB, Markdown and pictures work too.
- **Approve the storyboard first.** The director drafts the pages and their key moments and draws nothing until you approve. To change a page, point at it and say what to change.
- **Japanese that reads right.** Narration in polite です・ます, Japanese punctuation, half-width digits; on-screen text in Japanese fonts (never simplified-Chinese glyph shapes) and subtitles broken by Japanese line-breaking rules. English and Chinese films work too.
- **One key is enough.** [APIRouter](https://apirouter.jp/register?utm_source=github&utm_medium=readme&utm_campaign=doc2video) is the default: the models (Claude, GPT, Gemini …) and the narration run on the same key. Official APIs (Anthropic, OpenAI, Google …) and any OpenAI- or Anthropic-compatible endpoint work as well.
- **Finish by hand.** Open the film in the editor to move, retype, recolour or retime things without spending tokens. Every save is a version you can go back to.
- **Runs on your machine.** Material and keys stay local. Out come a 1080p MP4, SRT subtitles and publishing notes.

Built-in styles: `warm-story`, `study`, `chalkboard`, `whiteboard`, `tech-dark`.

## Under the hood

- **No video generated from scratch.** Each page is a short script for a video engine with ready styles, components and camera moves, drawn in Chrome and encoded with FFmpeg: stable pictures, few tokens.
- **It checks its own work.** Every page is linted and screenshotted, and overflow or clashes with the subtitles are fixed before moving on; the whole film is checked before rendering.
- **Pictures move with the voice.** Narration is cut per line at the real audio, and per-character timing lands a number or a diagram the moment its word is heard. For speech services that return no timestamps (OpenAI-compatible `/audio/speech`), every line is its own take, so the cut between lines is measured, not guessed.
- **Everything can be undone.** Each project is a git repository; every agent change and every hand edit is a commit.
- **The agent is boxed in.** Its shell and the engine's tools get only the environment they need, and `DOC2VIDEO_SANDBOX_NONET=1` keeps them off the network.

## Getting started

You need Node.js 22.19+, pnpm, and Chrome, Edge or Chromium. FFmpeg is bundled.

```bash
git clone https://github.com/Jclaw-AI/doc2video.git && cd doc2video
pnpm install && pnpm build

export APIROUTER_API_KEY=sk-...   # one key for the models and the narration

# open the studio in your browser
node apps/cli/dist/cli.js serve

# or make a film from the command line
node apps/cli/dist/cli.js run notes.pdf --style warm-story --duration 60 --lang en
```

Keys can also be entered under Settings in the studio. Keys and projects live in `~/.doc2video`. `pnpm package:desktop` builds the macOS app.

## APIs and narration

| What | Default | How to change it |
|---|---|---|
| Models (director, pages, review) | APIRouter (`https://apirouter.jp/v1`, OpenAI-compatible), models listed from `/models` | Pick a provider in Settings: Anthropic, OpenAI, Google, OpenRouter, DeepSeek, Ollama and more, or add any OpenAI/Anthropic-compatible endpoint as a custom provider |
| Narration | OpenAI-compatible `/audio/speech` (`gpt-4o-mini-tts`, voices Marin, Cedar …), using the APIRouter key when no key of its own is set | Settings → narration. ElevenLabs works too; Volcengine is for Chinese films |

Command-line environment: `APIROUTER_API_KEY`, `APIROUTER_BASE_URL`; `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `OPENROUTER_API_KEY` …; `OPENAI_TTS_API_KEY`, `OPENAI_TTS_BASE_URL`, `OPENAI_TTS_MODEL` for another OpenAI-compatible speech service; `ELEVENLABS_API_KEY`, `VOLCENGINE_TTS_API_KEY`.

## Powered by APIRouter

Every AI API this repository uses in development, testing and demos is provided by [APIRouter](https://apirouter.jp/register?utm_source=github&utm_medium=readme&utm_campaign=doc2video): the models that write the storyboard and the pages (Claude, GPT, Gemini …) and the speech synthesis for the narration, through one key.

APIRouter is run by the team behind JClawAI. doc2video works with any OpenAI- or Anthropic-compatible API, so official APIs and other compatible services work just as well.

## What changed from Frametell

doc2video starts from Frametell 0.8.0 (commit `2fe598d`). In short (see [CHANGELOG.md](CHANGELOG.md) and the git history):

- Japanese interface, messages and prompts (Japanese, English and Chinese), with writing rules for Japanese films
- Japanese fonts, Japanese line breaking, and length estimates at Japanese reading speed
- APIRouter as the default provider, and narration through any OpenAI-compatible `/audio/speech`
- Renamed to doc2video; Frametell's CLA, sponsor banners and community QR codes removed
- The macOS release builds without a signing certificate (signed ad hoc)

The earlier Python doc2video (0.1.x, with interview dubbing) remains available at [v0.1.0](https://github.com/Jclaw-AI/doc2video/tree/v0.1.0).

## Contributing

Issues and pull requests are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## License

[GNU Affero General Public License v3.0 only](LICENSE) (AGPL-3.0-only).

- **From v0.2.0** the license changes from Apache-2.0 to AGPL-3.0-only, as a modified version of Frametell. **v0.1.0 and earlier** (the Python version) stay Apache-2.0.
- Using it on your machine, running it inside your company, and publishing or selling the videos you make are unrestricted; the videos themselves are not covered by the AGPL.
- If you distribute a modified version, or **let others use it as a network service**, you must offer those users the corresponding source, modifications included, under the AGPL-3.0.
- Mark your modifications and their dates (AGPL section 5).

Copyright © 2026 JClawAI. Frametell, which doc2video is based on, is Copyright © 2026 Hangzhou Sitor Cloud Technology Co., Ltd. (Sitor AI). See [NOTICE](NOTICE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

---

<a href="https://jclawai.net">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logotype-dark-bg.svg">
    <img alt="JClawAI" src="docs/brand/logotype.svg" width="140">
  </picture>
</a>

JClawAI is an open-source community for AI developers and app builders in Japan. We publish the tools we use in real work, as they are. → [jclawai.net](https://jclawai.net)
