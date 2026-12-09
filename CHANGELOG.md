# Changelog

このプロジェクトの主な変更を記録します。形式は [Keep a Changelog](https://keepachangelog.com/ja/1.1.0/)、バージョンは [Semantic Versioning](https://semver.org/lang/ja/) に従います。

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and versions follow [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.2.0] - 2026-12-09

doc2video を [Frametell](https://github.com/sitor-ai/frametell) 0.8.0（コミット `2fe598d`、© Hangzhou Sitor Cloud Technology Co., Ltd.、AGPL-3.0-only）から派生させ、作り直しました。Sitor AI とは関係のない独立した派生プロジェクトです。 / doc2video is rebuilt as an independent derivative of [Frametell](https://github.com/sitor-ai/frametell) 0.8.0 (commit `2fe598d`, © Hangzhou Sitor Cloud Technology Co., Ltd., AGPL-3.0-only); it is not affiliated with Sitor AI.

### 変更 / Changed
- **破壊的変更 / Breaking:** Python の CLI（`doc2video report` / `interview`）を、Node.js のスタジオ（ブラウザ・デスクトップ）と `doc2video run` / `serve` に置き換えました。AI ディレクターが絵コンテを出して確認を待ち、ナレーション・各ページの作画・自己チェック・書き出しまで行います。Python 版は v0.1.0 のタグで入手できます。 / The Python CLI (`doc2video report` / `interview`) is replaced by a Node.js studio (browser and desktop) and `doc2video run` / `serve`: an AI director drafts a storyboard for approval, then writes and voices the narration, draws and checks every page, and renders. The Python version stays available at tag v0.1.0.
- **破壊的変更 / Breaking:** ライセンスを Apache-2.0 から AGPL-3.0-only に変更しました（Frametell の改変物のため）。v0.1.0 以前は Apache-2.0 のままです。AGPL では、改変したものを配布したり、ネットワーク越しのサービスとして提供したりする場合、その利用者にソースコードを提供する必要があります。手元や社内で使うだけなら、また作った動画には、この義務はかかりません。 / The license changes from Apache-2.0 to AGPL-3.0-only, as a modified version of Frametell; v0.1.0 and earlier stay Apache-2.0. Under the AGPL, distributing a modified version or offering it as a network service means offering its users the source; using it yourself, and the videos you make, carry no such duty.
- **破壊的変更 / Breaking:** 設定は環境変数 `DOC2VIDEO_*` ではなく、スタジオの「設定」（`~/.doc2video/config.json`）か、`APIROUTER_API_KEY` などの環境変数で行います。 / Settings move to the studio's Settings (`~/.doc2video/config.json`) or variables such as `APIROUTER_API_KEY`, instead of the old `DOC2VIDEO_*` variables.

### 追加 / Added
- 日本語の画面・メッセージ・プロンプト。日本語の動画のための書き方のルール（です・ます、「、。」、半角数字、簡体字を使わない）。 / Japanese interface, messages and prompts, with writing rules for Japanese films.
- 日本語フォント（Klee One、Noto Sans JP、Noto Serif JP）、日本語の禁則処理、日本語の読み上げ速度（約 7.5 字/秒）での長さの見積もり。 / Japanese fonts (Klee One, Noto Sans JP, Noto Serif JP), Japanese line breaking, and length estimates at Japanese reading speed.
- APIRouter を既定のモデルプロバイダーに追加。 / APIRouter as the default model provider.
- OpenAI 互換の音声合成（`/audio/speech`、既定は APIRouter の `gpt-4o-mini-tts`）でのナレーション。専用のキーがなければ APIRouter のキーを使います。 / Narration through any OpenAI-compatible `/audio/speech` (APIRouter's `gpt-4o-mini-tts` by default), using the APIRouter key when it has none of its own.

### 修正 / Fixed
- 日本語の動画で、ナレーションの区切りに中国語の「，」が入り、ファイル名が中国語読み（「点」）で読まれていた問題。 / Japanese films no longer get the Chinese comma between lines or Chinese readings of file names in their narration.
- 日本語の動画で、漢字が中国語の字形で描かれていた問題。 / Kanji in Japanese films are no longer drawn with Chinese glyph shapes.
- 署名用の証明書がないと macOS アプリのリリースが失敗していた問題（アドホック署名で作るように）。 / The macOS release no longer fails without a signing certificate; it is signed ad hoc instead.

### 削除 / Removed
- インタビューの吹き替え（`doc2video interview`）。v0.1.0 で引き続き使えます。 / Interview dubbing (`doc2video interview`); still available in v0.1.0.
- Frametell の CLA、スポンサー表示、コミュニティの QR コード。 / Frametell's CLA, sponsor banners and community QR codes.

## [0.1.0] - 2026-12-09

### 追加 / Added
- 最初の公開リリース。PowerPoint・Word・PDF・Markdown を渡すと、AI が内容をシーンに分けて原稿を書き、音声・字幕・スライド画面をつないだ MP4 を作ります。英語のインタビューは日本語に吹き替えます。 / Initial public release. Give it PowerPoint, Word, PDF or Markdown and AI splits the content into scenes, writes the narration, and joins voice, subtitles and slides into an MP4. English interviews are dubbed into Japanese.

[Unreleased]: https://github.com/Jclaw-AI/doc2video/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/Jclaw-AI/doc2video/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/Jclaw-AI/doc2video/releases/tag/v0.1.0
