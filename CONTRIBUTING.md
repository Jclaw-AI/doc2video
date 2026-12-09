# コントリビューションガイド / Contributing

doc2video への貢献を歓迎します。不具合の報告、アイデア、新しいスタイル、Pull Request、どれも助かります。

## 進め方

1. 大きな変更の前に Issue で相談してください（小さな修正はそのまま PR で OK です）。脆弱性は公開の Issue に書かず、[SECURITY.md](SECURITY.md) の窓口から報告してください
2. リポジトリを fork して、トピックブランチで作業してください
3. Pull Request を作成し、テンプレートに沿って変更内容を書いてください
4. CI が通ること、レビューで承認されることがマージの条件です

## 開発環境

Node.js 22.19 以上、pnpm 10、Chrome・Edge・Chromium のどれかが必要です。FFmpeg は同梱されています。

```bash
git clone https://github.com/Jclaw-AI/doc2video.git && cd doc2video
pnpm install
pnpm build

# ブラウザでスタジオを開く
node apps/cli/dist/cli.js serve
```

動画を作るには、モデルの API キー（[APIRouter](https://apirouter.jp/register?utm_source=github&utm_medium=contributing&utm_campaign=doc2video) なら 1 つのキーでモデルとナレーションの両方に使えます）が必要です。スタジオの「設定」で入力するか、環境変数で渡してください（README 参照）。

プロジェクト、設定、キーは `~/.doc2video` に保存されます。このフォルダの中身はリポジトリに入れないでください。

## コードの構成

| パッケージ | 役割 |
|---|---|
| `apps/cli` | `doc2video` コマンドと、スタジオ用のローカル HTTP サーバー |
| `apps/desktop` | Electron のデスクトップアプリ |
| `packages/ui` | スタジオの画面（React・Vite・Tailwind） |
| `packages/core` | プロジェクト、設定、実行、書き出し |
| `packages/agent` | ディレクターエージェントとプロンプト |
| `packages/engine` | 動画エンジン（スタイル、部品、チェック、レンダリング） |
| `packages/models` | モデルプロバイダーの一覧 |
| `packages/voice` | 音声合成サービスと声 |

全体の仕組みは [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)（英語）にあります。

## PR を出す前に

```bash
pnpm build
pnpm typecheck
pnpm test
```

CI もこの 3 つを実行します。

- 1 つの PR には 1 つの変更だけを入れてください
- まわりのコードに合わせて書いてください（命名、コメントの量、書き方）
- 画面の文言は `packages/ui/src/i18n/<locale>/` にあり、`ja`・`en`・`zh` の 3 言語すべてに入れてください。どれかが欠けるとビルドが通りません
- ユーザーに見える変更は [CHANGELOG.md](CHANGELOG.md) の `[Unreleased]` に 1 行追加してください
- PR は squash merge します。タイトルは [Conventional Commits](https://www.conventionalcommits.org/ja/v1.0.0/) の形で、パッケージをスコープにしてください（例：`fix(engine): …`、`feat(ui): …`）。互換性のない変更には `!` を付け、本文に移行方法を書いてください
- バージョンは [Semantic Versioning](https://semver.org/lang/ja/) に従い、メンテナーがリリース時に決めます
- API キー、個人情報、社内情報をコミットしないでください。新しい依存ライブラリを追加する場合は、ライセンスを PR に書いてください
- Issue・PR は日本語でも英語でも大丈夫です

## ライセンス

doc2video は [AGPL-3.0](LICENSE) で公開しています（Sitor AI の [Frametell](https://github.com/sitor-ai/frametell) を改変したものです。詳しくは [NOTICE](NOTICE)）。コントリビュートされたコードも同じ AGPL-3.0 で公開されることに同意したものとみなします。CLA への署名は不要で、著作権は各コントリビューターに残ります。

上流の Frametell にも役立つ修正は、上流にも提案していただけるとうれしいです（上流への PR には Sitor AI の CLA が必要です）。

---

## How to contribute

1. Open an issue before large changes (small fixes can go straight to a PR). Report security problems privately, see [SECURITY.md](SECURITY.md)
2. Fork the repository and work on a topic branch
3. Open a pull request and fill in the template
4. CI must pass and a maintainer must approve before merge

Development needs Node.js 22.19+, pnpm 10 and Chrome, Edge or Chromium (FFmpeg is bundled): `pnpm install && pnpm build`, then `node apps/cli/dist/cli.js serve`. Run `pnpm build`, `pnpm typecheck` and `pnpm test` before you open a pull request; CI runs the same. The package layout is in the table above and [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) explains how the pieces fit together.

Interface text lives in `packages/ui/src/i18n/<locale>/` and goes into all three locales (`ja`, `en`, `zh`). PRs are squash-merged, so write the PR title as a [Conventional Commit](https://www.conventionalcommits.org/en/v1.0.0/) with the package as scope (`fix(engine): …`; add `!` for breaking changes) and add a line to `[Unreleased]` in [CHANGELOG.md](CHANGELOG.md) for user-visible changes. Versions follow [Semantic Versioning](https://semver.org/) and are set by maintainers at release time. Never commit API keys, personal data, or private information. Issues and PRs are welcome in Japanese or English.

doc2video is licensed under the [AGPL-3.0](LICENSE) as a modified version of Sitor AI's [Frametell](https://github.com/sitor-ai/frametell) (see [NOTICE](NOTICE)). By contributing, you agree that your contributions are licensed under the same AGPL-3.0. There is no CLA; you keep the copyright in your work. Fixes that would help upstream Frametell too are welcome there as well (upstream asks for Sitor AI's CLA).
