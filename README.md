<p align="center">
  <img src="docs/brand/hero.png" alt="doc2video — 資料・PPT・英語インタビューを、日本語ナレーションと字幕付きの動画に自動変換" width="100%">
</p>

<p align="center"><b>資料・PPT・英語インタビューを、日本語ナレーションと字幕付きの動画に自動変換</b></p>

<p align="center">
  <a href="https://github.com/Jclaw-AI/doc2video/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Jclaw-AI/doc2video/ci.yml?branch=main&style=for-the-badge&label=CI&labelColor=0A0D14&color=00D2FF"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/License-Apache_2.0-2E5BFF?style=for-the-badge&labelColor=0A0D14"></a>
  <a href="https://apirouter.jp/register?aff=jclawai-doc2video&utm_source=github&utm_medium=readme&utm_campaign=doc2video"><img alt="Powered by APIRouter" src="https://img.shields.io/badge/Powered_by-APIRouter-2E5BFF?style=for-the-badge&labelColor=0A0D14"></a>
  <a href="https://jclawai.net"><img alt="JClawAI" src="https://img.shields.io/badge/JClawAI-open_source-00D2FF?style=for-the-badge&labelColor=0A0D14"></a>
</p>

<p align="center"><b>日本語</b> · <a href="README.en.md">English</a> · <a href="#クイックスタート">クイックスタート</a> · <a href="https://jclawai.net">jclawai.net</a></p>


## 特長

- **資料から動画へ**：PowerPoint（.pptx）・Word（.docx）・PDF・Markdown・テキスト・画像を渡すと、AI が内容を読んでシーンに分け、日本語のナレーション原稿を書き、音声・字幕・スライド画面をつないだ MP4 を作ります。資料の中の図や画像も画面に出します。
- **英語インタビューを日本語に吹き替え**：動画や音声を文字起こしして日本語に訳し、話者ごとに声を分けて吹き替えます。元の音声は日本語が入ると自動で小さくなり、日本語字幕と英語字幕（切り替え可能な字幕トラック、または焼き込み）を付けます。
- **言語は設定で切り替え**：既定は日本語ですが、`--lang en` / `zh-Hans` / `ko` などで英語・中国語・韓国語の動画も作れます。
- **API は差し替え自由**：LLM・音声合成・文字起こしは OpenAI 互換または Anthropic 互換の API で呼びます。既定の接続先は APIRouter ですが、`base_url` を変えれば公式 API や自前のサーバーにもつながります。
- **キーなしでも全部の流れを試せる**：`--mock` では API を使わず、仮の文章と音で最後まで動きます。macOS なら `say` の日本語音声で、キーなしで本物の声の動画も作れます。

<p align="center"><img src="docs/screenshot.png" alt="サンプル資料から作った動画の 1 コマ" width="80%"></p>

## クイックスタート

必要なもの：Python 3.10 以上、[FFmpeg](https://ffmpeg.org/)、日本語フォント（Linux は `fonts-noto-cjk`。macOS と Windows は標準のフォントを自動で使います）

```bash
git clone https://github.com/Jclaw-AI/doc2video.git
cd doc2video
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[web]"

# まずはキーなしで、同梱のサンプルから動画を 2 本作る（output/demo/ に出力）
doc2video demo

# API キーを設定して本番の動画を作る
cp .env.example .env          # OPENAI_API_KEY などを書く
doc2video doctor              # FFmpeg・フォント・API の設定を確認
doc2video report slides.pptx
```

Docker で Web 画面を使う場合：

```bash
cp .env.example .env
docker compose up -d --build   # http://127.0.0.1:7860/
```

## 使い方

### 資料から動画を作る

```bash
doc2video report 資料.pptx --style "ビジネス解説" --audience "新入社員"
```

`output/資料/` に次のファイルができます。

| ファイル | 内容 |
|---|---|
| `video.mp4` | 完成した動画（1920×1080、字幕入り） |
| `subtitles.ja.srt` | 字幕ファイル（YouTube などにそのまま上げられます） |
| `plan.json` / `plan.md` | シーン構成とナレーション原稿 |
| `narration.wav` | ナレーション音声 |

原稿を直してから作り直したいときは、`--plan-only` で原稿だけ作り、`plan.json` を編集して `--plan` で渡します。LLM はもう一度呼ばれません。

```bash
doc2video report 資料.pptx --plan-only -o output/資料
# output/資料/plan.json を編集
doc2video report 資料.pptx --plan output/資料/plan.json -o output/資料
```

Markdown の中で `![説明](図.png)` と書いた画像は、その段落のシーンに表示されます。

### インタビューを吹き替える

```bash
doc2video interview interview.mp4
doc2video interview interview.mp4 --transcript interview.en.srt   # 手元の字幕を使う（文字起こしを省略）
doc2video interview talk.m4a --no-original                        # 元の音声を消して吹き替えだけにする
doc2video interview interview.mp4 --burn                          # 日英 2 段字幕を映像に焼き込む
```

出力は `dubbed.ja.mp4`（日本語の音声と、日本語・英語の字幕トラック）、`subtitles.ja.srt`、`subtitles.en.srt`、`subtitles.bilingual.ass`、`segments.json`（訳文とタイミング）です。

- 字幕ファイルの各行が `Host: ...` のように話者名で始まっていれば、話者ごとに `DOC2VIDEO_TTS_VOICES` の声を順に割り当てます。
- 訳文の音声が元の発話の長さに収まらないときは、まず少し速め（`DOC2VIDEO_MAX_DUB_SPEED` まで）、それでも長ければ LLM に短く言い換えさせます。
- `--burn` には libass 付きの FFmpeg（`subtitles` フィルター）が必要です。ない場合は切り替え可能な字幕トラックとして入れます。

> 吹き替えるのは、自分が権利を持っているか、許諾を得た動画だけにしてください。doc2video に動画をダウンロードする機能はありません。

### Web 画面

```bash
doc2video serve            # http://127.0.0.1:7860/
doc2video serve --mock     # キーなしで画面を試す
```

ファイルを選んで「動画を作成」を押すと、進み具合が出て、できた動画と字幕をその場で再生・ダウンロードできます。認証はないので、自分の PC か信頼できるネットワークの中だけで使ってください。

## API の設定

`.env`（または環境変数）で接続先とモデルを選びます。全項目は [.env.example](.env.example) にあります。

| 変数 | 既定値 | 説明 |
|---|---|---|
| `OPENAI_BASE_URL` / `OPENAI_API_KEY` | `https://apirouter.jp/v1` | OpenAI 互換 API。LLM・音声合成・文字起こしに使います |
| `ANTHROPIC_BASE_URL` / `ANTHROPIC_API_KEY` | `https://apirouter.jp` | Anthropic 互換 API（`DOC2VIDEO_LLM_PROVIDER=anthropic` のとき） |
| `DOC2VIDEO_TARGET_LANG` | `ja` | ナレーション・吹き替え・字幕の言語 |
| `DOC2VIDEO_SOURCE_LANG` | `en` | インタビューの元の言語 |
| `DOC2VIDEO_LLM_PROVIDER` / `DOC2VIDEO_LLM_MODEL` | `openai` / `gpt-4.1-mini` | 原稿と翻訳に使う LLM |
| `DOC2VIDEO_TTS_PROVIDER` / `DOC2VIDEO_TTS_MODEL` | `openai` / `gpt-4o-mini-tts` | 音声合成（`openai`・`say`・`mock`） |
| `DOC2VIDEO_TTS_VOICES` | `alloy` | 声。カンマ区切りで話者ごとに割り当て |
| `DOC2VIDEO_STT_PROVIDER` / `DOC2VIDEO_STT_MODEL` | `openai` / `whisper-1` | 文字起こし（`/audio/transcriptions`） |
| `DOC2VIDEO_TTS_BASE_URL`、`DOC2VIDEO_STT_BASE_URL` | （空） | 音声合成・文字起こしだけ別の接続先にする場合 |

おすすめは [APIRouter](https://apirouter.jp/register?aff=jclawai-doc2video&utm_source=github&utm_medium=readme&utm_campaign=doc2video) です。1 つのキーで主要なモデルをまとめて使えます。もちろん各社の公式 API や、ほかの互換サービスもそのまま使えます。

## しくみ

```text
資料 ─▶ テキストと図を取り出す ─▶ LLM がシーン構成と原稿 ─▶ シーンごとに音声合成
     ─▶ 音声の長さに合わせて字幕を割り付け ─▶ スライド画面を描画 ─▶ FFmpeg で MP4

動画 ─▶ 文字起こし（または手元の字幕） ─▶ 文をまとめて LLM で翻訳 ─▶ 話者ごとの声で音声合成
     ─▶ 元の発話の位置に合わせて配置（長ければ速める・言い換える）
     ─▶ 元の音声を下げて重ねる ─▶ 日英字幕を付けて MP4
```

LLM が使えないとき（キーなし・`--mock`・エラー）は、資料の文章をそのまま見出しごとに区切って原稿にします。

## 開発

```bash
pip install -e ".[web,dev]"
python -m pytest -q          # API キーもネットワークも不要
python -m pyflakes doc2video tests
```

## コントリビュート

Issue や Pull Request を歓迎します。[CONTRIBUTING.md](CONTRIBUTING.md) をご覧ください。
質問や雑談は [JClawAI コミュニティ](https://jclawai.net) へどうぞ。

## ライセンス

[Apache-2.0](LICENSE)

---

<a href="https://jclawai.net">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logotype-dark-bg.svg">
    <img alt="JClawAI" src="docs/brand/logotype.svg" width="140">
  </picture>
</a>

日本の AI ビルダーのための、オープンソースとコミュニティ。 Powered by [APIRouter](https://apirouter.jp/register?aff=jclawai-doc2video&utm_source=github&utm_medium=readme&utm_campaign=doc2video).
