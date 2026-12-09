<p align="center">
  <img src="docs/brand/hero.png" alt="doc2video — Turn documents, slides and English interviews into narrated, subtitled videos (Japanese by default)" width="100%">
</p>

<p align="center"><b>Turn documents, slides and English interviews into narrated, subtitled videos (Japanese by default)</b></p>

<p align="center">
  <a href="https://github.com/Jclaw-AI/doc2video/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Jclaw-AI/doc2video/ci.yml?branch=main&style=for-the-badge&label=CI&labelColor=0A0D14&color=00D2FF"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/License-Apache_2.0-2E5BFF?style=for-the-badge&labelColor=0A0D14"></a>
  <a href="https://apirouter.jp/register?aff=jclawai-doc2video&utm_source=github&utm_medium=readme&utm_campaign=doc2video"><img alt="Powered by APIRouter" src="https://img.shields.io/badge/Powered_by-APIRouter-2E5BFF?style=for-the-badge&labelColor=0A0D14"></a>
  <a href="https://jclawai.net"><img alt="JClawAI" src="https://img.shields.io/badge/JClawAI-open_source-00D2FF?style=for-the-badge&labelColor=0A0D14"></a>
</p>

<p align="center"><a href="README.md">日本語</a> · <b>English</b> · <a href="#quick-start">Quick start</a> · <a href="https://jclawai.net">jclawai.net</a></p>


## Features

- **Documents to video**: give it a PowerPoint (.pptx), Word (.docx), PDF, Markdown, text file or image. An LLM reads it, splits it into scenes and writes a narration script; doc2video then synthesizes the voice, times the subtitles and renders slide frames into an MP4. Figures in the source are shown on screen.
- **Dub English interviews into Japanese**: transcribe a video or audio file, translate it, and re-voice it with one voice per speaker. The original audio is ducked under the dub, and Japanese and English subtitles are added (as selectable tracks, or burned in).
- **Any output language**: Japanese by default; `--lang en`, `zh-Hans`, `ko` and others work too.
- **Bring your own API**: LLM, text-to-speech and speech-to-text go through OpenAI- or Anthropic-compatible APIs. The default endpoint is APIRouter, but any compatible `base_url` works.
- **Try everything without a key**: `--mock` runs the whole pipeline offline with placeholder text and audio. On macOS the `say` provider gives real Japanese voices without a key.

<p align="center"><img src="docs/screenshot.png" alt="A frame from a video made from the sample document" width="80%"></p>

## Quick start

Requirements: Python 3.10+, [FFmpeg](https://ffmpeg.org/), a CJK font (`fonts-noto-cjk` on Linux; macOS and Windows fonts are detected automatically).

```bash
git clone https://github.com/Jclaw-AI/doc2video.git
cd doc2video
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[web]"

# No key needed: make two videos from the bundled samples (written to output/demo/)
doc2video demo

# With an API key
cp .env.example .env          # set OPENAI_API_KEY etc.
doc2video doctor              # check FFmpeg, fonts and API settings
doc2video report slides.pptx
```

Web UI with Docker:

```bash
cp .env.example .env
docker compose up -d --build   # http://127.0.0.1:7860/
```

## Usage

### Documents to video

```bash
doc2video report deck.pptx --style "business explainer" --audience "new employees" --lang en
```

Output in `output/deck/`: `video.mp4`, `subtitles.<lang>.srt`, `plan.json` / `plan.md` (scenes and script) and `narration.wav`.

To edit the script before rendering, run with `--plan-only`, edit `plan.json`, and render it with `--plan output/deck/plan.json` (the LLM is not called again). Images referenced in Markdown as `![alt](figure.png)` are shown in the scene where they appear.

### Dub an interview

```bash
doc2video interview interview.mp4
doc2video interview interview.mp4 --transcript interview.en.srt   # skip speech-to-text
doc2video interview talk.m4a --no-original                        # replace the original audio
doc2video interview interview.mp4 --burn                          # burn in two-line subtitles (needs libass)
```

Output: `dubbed.ja.mp4` plus `subtitles.ja.srt`, `subtitles.en.srt`, `subtitles.bilingual.ass` and `segments.json`.
Cues starting with a name (`Host: ...`) are voiced with a different voice from `DOC2VIDEO_TTS_VOICES` per speaker.
Lines that run longer than the original are sped up (up to `DOC2VIDEO_MAX_DUB_SPEED`) and, if still too long, rewritten shorter by the LLM.

> Only dub videos you own or have permission to use. doc2video does not download videos.

### Web UI

```bash
doc2video serve            # http://127.0.0.1:7860/
doc2video serve --mock     # try the UI without a key
```

There is no authentication: run it on your own machine or a trusted network.

## API settings

Set these in `.env` or the environment. See [.env.example](.env.example) for all options.

| Variable | Default | Description |
|---|---|---|
| `OPENAI_BASE_URL` / `OPENAI_API_KEY` | `https://apirouter.jp/v1` | OpenAI-compatible API for LLM, TTS and speech-to-text |
| `ANTHROPIC_BASE_URL` / `ANTHROPIC_API_KEY` | `https://apirouter.jp` | Anthropic-compatible API (with `DOC2VIDEO_LLM_PROVIDER=anthropic`) |
| `DOC2VIDEO_TARGET_LANG` | `ja` | Narration / dubbing / subtitle language |
| `DOC2VIDEO_SOURCE_LANG` | `en` | Language spoken in interviews |
| `DOC2VIDEO_LLM_PROVIDER` / `DOC2VIDEO_LLM_MODEL` | `openai` / `gpt-4.1-mini` | LLM for scripts and translation |
| `DOC2VIDEO_TTS_PROVIDER` / `DOC2VIDEO_TTS_MODEL` | `openai` / `gpt-4o-mini-tts` | Text-to-speech (`openai`, `say`, `mock`) |
| `DOC2VIDEO_TTS_VOICES` | `alloy` | Comma-separated voices, one per speaker |
| `DOC2VIDEO_STT_PROVIDER` / `DOC2VIDEO_STT_MODEL` | `openai` / `whisper-1` | Speech-to-text (`/audio/transcriptions`) |

We recommend [APIRouter](https://apirouter.jp/register?aff=jclawai-doc2video&utm_source=github&utm_medium=readme&utm_campaign=doc2video): one key for the major models. Official provider APIs and other compatible services work as well.

## Development

```bash
pip install -e ".[web,dev]"
python -m pytest -q          # no API key or network needed
python -m pyflakes doc2video tests
```

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).
For questions and discussion, join the [JClawAI community](https://jclawai.net).

## License

[Apache-2.0](LICENSE)

---

<a href="https://jclawai.net">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logotype-dark-bg.svg">
    <img alt="JClawAI" src="docs/brand/logotype.svg" width="140">
  </picture>
</a>

Open source and community for AI builders in Japan. Powered by [APIRouter](https://apirouter.jp/register?aff=jclawai-doc2video&utm_source=github&utm_medium=readme&utm_campaign=doc2video).
