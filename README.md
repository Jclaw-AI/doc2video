<p align="center">
  <img src="docs/brand/hero.png" alt="doc2video — 資料から、AI が日本語の解説動画を。" width="100%">
</p>

<p align="center"><b>アイデアや資料を渡すと、AI ディレクターが絵コンテを切り、ナレーションを書いて読み上げ、1 ページずつ描いて、日本語の解説動画に仕上げます。</b></p>

<p align="center">
  <a href="https://github.com/Jclaw-AI/doc2video/actions/workflows/ci.yml"><img alt="CI" src="https://img.shields.io/github/actions/workflow/status/Jclaw-AI/doc2video/ci.yml?branch=main&style=for-the-badge&label=CI&labelColor=0A0D14&color=00D2FF"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/badge/License-AGPL_3.0-2E5BFF?style=for-the-badge&labelColor=0A0D14"></a>
  <a href="https://apirouter.jp/register?utm_source=github&utm_medium=readme&utm_campaign=doc2video"><img alt="Powered by APIRouter" src="https://img.shields.io/badge/Powered_by-APIRouter-2E5BFF?style=for-the-badge&labelColor=0A0D14"></a>
  <a href="https://jclawai.net"><img alt="JClawAI" src="https://img.shields.io/badge/JClawAI-open_source-00D2FF?style=for-the-badge&labelColor=0A0D14"></a>
</p>

<p align="center"><b>日本語</b> · <a href="README.en.md">English</a> · <a href="#はじめかた">はじめかた</a> · <a href="https://jclawai.net">jclawai.net</a></p>

> doc2video は、[Frametell](https://github.com/sitor-ai/frametell)（© Hangzhou Sitor Cloud Technology Co., Ltd.、AGPL-3.0-only）のコミット `2fe598d` から派生し、JClawAI が日本語向けに改変した独立の派生プロジェクトです。Frametell の公式版や日本語版ではなく、Sitor AI とは関係がなく、その推奨・保証も受けていません。上流の作者に感謝します。

## 特長

- **一言からでも、資料からでも。** 「量子力学の不確定性原理を説明して」のような一言で始められます。メモ、Word、PDF、PowerPoint、EPUB、Markdown、画像を渡すこともできます。
- **先に絵コンテを確認。** ディレクターはまず絵コンテ（ページ構成と各ページの見せ場）を出し、あなたが OK を出すまで 1 ページも描きません。直したいページは、そのページを指して言うだけです。
- **日本語の動画として自然に。** ナレーションは です・ます調で、句読点は「、。」、数字は半角。画面の文字は日本語フォントで描き、簡体字の字形にはなりません。字幕も日本語の禁則に合わせて改行します。
- **API キーは 1 つで足ります。** 既定の接続先は [APIRouter](https://apirouter.jp/register?utm_source=github&utm_medium=readme&utm_campaign=doc2video) です。モデル（Claude・GPT・Gemini など）もナレーションの音声合成も、同じキーで動きます。Anthropic・OpenAI・Google などの公式 API や、任意の OpenAI / Anthropic 互換 API にも切り替えられます。
- **仕上げは手で。** できた動画はエディターで開いて、ドラッグで動かす、文字を直す、色を変える、出るタイミングをずらす、といった小さな修正をトークンを使わずにできます。保存のたびに版が残り、いつでも戻せます。
- **手元で動く。** 資料もキーも自分の PC の中に置いたままです。1080p の MP4、SRT 字幕、公開用の説明文まで書き出します。

内蔵スタイル：`warm-story`（あたたかいイラスト）、`study`（静かな書斎）、`chalkboard`（黒板）、`whiteboard`（ホワイトボード）、`tech-dark`（ダークなテック系）。

## 技術的なポイント

- **動画を一から生成しない。** 各ページは、スタイル・部品・カメラワークがそろった動画エンジン用の短いスクリプトとして書かれ、Chrome で描画してから FFmpeg で書き出します。だから絵が安定し、トークンも少なくて済みます。
- **自分で描いて、自分で見直す。** ページごとに lint とスクリーンショットで確認し、はみ出しや字幕との重なりを直してから次に進みます。最後に全体をチェックしてから書き出します。
- **音声に合わせて絵が動く。** ナレーションは 1 文ずつ実際の音声の長さで区切り、文字単位のタイミングで「その言葉が聞こえた瞬間」に数字や図が出るようにしています。タイムスタンプを返さない音声合成（OpenAI 互換の `/audio/speech`）では 1 文ずつ合成して、文の切れ目を推測ではなく実測にしています。
- **元に戻せる。** プロジェクトはそれぞれ git リポジトリで、エージェントの変更も手での修正も 1 つずつコミットされます。
- **エージェントは閉じ込めて動かす。** エージェントのシェルとエンジンのツールには必要な環境変数だけを渡し、`DOC2VIDEO_SANDBOX_NONET=1` でネットワークからも切り離せます。

## はじめかた

Node.js 22.19 以上、pnpm、Chrome・Edge・Chromium のどれかが必要です。FFmpeg は同梱しています。

```bash
git clone https://github.com/Jclaw-AI/doc2video.git && cd doc2video
pnpm install && pnpm build

export APIROUTER_API_KEY=sk-...   # モデルもナレーションもこの 1 つで

# ブラウザでスタジオを開く
node apps/cli/dist/cli.js serve

# コマンドラインで 1 本作る
node apps/cli/dist/cli.js run 資料.pdf --style warm-story --duration 60 --lang ja
```

スタジオでは「設定」からキーを入れることもできます。キーと作ったプロジェクトは `~/.doc2video` に保存されます。

macOS 用のデスクトップアプリは `pnpm package:desktop` で作れます（ビルド済みのものは [Releases](https://github.com/Jclaw-AI/doc2video/releases) に置く予定です）。

## API とナレーションの設定

| 用途 | 既定 | 変える方法 |
|---|---|---|
| モデル（ディレクター・ページ・レビュー） | APIRouter（`https://apirouter.jp/v1`、OpenAI 互換）。モデル一覧は `/models` から取得 | 設定画面でプロバイダーを選びます。Anthropic・OpenAI・Google・OpenRouter・DeepSeek・Ollama なども使え、任意の OpenAI / Anthropic 互換 API も「カスタム」で追加できます |
| ナレーション | OpenAI 互換の `/audio/speech`（`gpt-4o-mini-tts`、声は Marin・Cedar など）。専用のキーを入れなければ APIRouter のキーを使います | 設定画面のナレーション欄。ElevenLabs も使えます。火山エンジン（Volcengine）は中国語の動画向けです |

コマンドラインで使う環境変数：

| 変数 | 説明 |
|---|---|
| `APIROUTER_API_KEY` | APIRouter のキー（モデルとナレーションの両方） |
| `APIROUTER_BASE_URL` | APIRouter の代わりに使う OpenAI 互換の接続先 |
| `ANTHROPIC_API_KEY`・`OPENAI_API_KEY`・`GEMINI_API_KEY`・`OPENROUTER_API_KEY` など | 各社の公式 API を使う場合 |
| `OPENAI_TTS_API_KEY`・`OPENAI_TTS_BASE_URL`・`OPENAI_TTS_MODEL` | ナレーションだけ別の OpenAI 互換サービスにする場合 |
| `ELEVENLABS_API_KEY`・`VOLCENGINE_TTS_API_KEY` | ElevenLabs・火山エンジンでナレーションする場合 |

## Powered by APIRouter

このリポジトリの開発・テスト・デモで使っている AI API は、すべて [APIRouter](https://apirouter.jp/register?utm_source=github&utm_medium=readme&utm_campaign=doc2video) が提供しています。絵コンテと各ページを書くモデル（Claude・GPT・Gemini など）とナレーションの音声合成を、1 つのキーでまとめて呼び出せます。

APIRouter は JClawAI を運営するチームが提供しているサービスです。doc2video 自体は OpenAI / Anthropic 互換の API ならどれでも動くので、公式 API やほかの互換サービスもそのまま使えます。

## Frametell との違い

doc2video は Frametell 0.8.0（コミット `2fe598d`）をもとにしています。主な変更は次のとおりです（詳しくは [CHANGELOG.md](CHANGELOG.md) と git の履歴）。

- 画面・メッセージ・プロンプトを日本語に対応（日本語・英語・中国語の 3 言語）。日本語の動画のための書き方のルール（です・ます、「、。」、半角数字、簡体字を使わない）を追加
- 日本語フォント、日本語の禁則処理、日本語の読み上げ速度に合わせた長さの見積もり
- APIRouter を既定のプロバイダーにし、OpenAI 互換の音声合成（`/audio/speech`）でナレーションできるように
- 名前とブランドを doc2video に変更し、Frametell の CLA・スポンサー表示・コミュニティの QR コードを削除
- 署名用の証明書がなくても macOS アプリのリリースが通るように

以前の Python 版 doc2video（0.1.x、インタビューの吹き替え機能つき）は [v0.1.0](https://github.com/Jclaw-AI/doc2video/tree/v0.1.0) で入手できます。

## コントリビュート

Issue や Pull Request を歓迎します。[CONTRIBUTING.md](CONTRIBUTING.md) をご覧ください。脆弱性は [SECURITY.md](SECURITY.md) の窓口から非公開で報告してください。

## ライセンス

[GNU Affero General Public License v3.0 only](LICENSE)（AGPL-3.0-only）。

- **v0.2.0 から**、ライセンスは Apache-2.0 から AGPL-3.0-only に変わりました（Frametell の改変物のため）。**v0.1.0 以前**（Python 版）は引き続き Apache-2.0 です。
- 自分のパソコンで使う、社内で動かす、作った動画を公開・販売する：制限はありません。作った動画そのものに AGPL はかかりません。
- 改変したものを配布する場合や、**ネットワーク越しのサービスとして他の人に使わせる場合**は、その利用者に対応するソースコード（改変部分を含む）を AGPL-3.0 で提供する必要があります。
- 改変した場合は、変更したことと日付をわかるように残してください（AGPL 第 5 条）。

Copyright © 2026 JClawAI. 元になった Frametell は Copyright © 2026 Hangzhou Sitor Cloud Technology Co., Ltd.（Sitor AI）です。[NOTICE](NOTICE) と [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) もご覧ください。

---

<a href="https://jclawai.net">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/logotype-dark-bg.svg">
    <img alt="JClawAI" src="docs/brand/logotype.svg" width="140">
  </picture>
</a>

JClawAI は、日本の AI 開発者とアプリ開発者のためのオープンソースコミュニティです。現場で使っているツールを、そのまま公開しています。 → [jclawai.net](https://jclawai.net)
