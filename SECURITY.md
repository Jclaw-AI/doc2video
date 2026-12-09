# セキュリティポリシー / Security Policy

## 脆弱性の報告

脆弱性を見つけた場合は、公開の Issue には書かず、GitHub の
[Private vulnerability reporting](https://github.com/Jclaw-AI/doc2video/security/advisories/new)
からご報告ください。

- 何が問題で、攻撃者に何ができるか
- 再現手順または PoC
- 確認したバージョンまたはコミット

受領の連絡は 5 営業日以内を目安にお送りします。修正と公開のタイミングは報告者と相談して決めます。API キーなどの秘密情報が誤って公開されているのを見つけた場合も、同じ窓口からお知らせください。

### 特に重視する問題

doc2video は手元のコンピューターで動きます。次のような問題を特に重視します。

- API キーやプロキシのパスワードが `~/.doc2video`、設定画面、ログから漏れる
- 別の Web サイトや同じマシンの別ユーザーが、トークンで守られたローカルのスタジオサーバーに届く
- 資料やモデルの出力によって、プロジェクトの外でコマンドが実行されたり、ファイルが読まれたりする

### 対象バージョン

doc2video は開発中です。セキュリティ修正は最新リリースと `main` にのみ入ります。

上流の Frametell（sitor-ai/frametell）にも影響する問題は、上流にも報告してください。

## Reporting a vulnerability

Please do not open a public issue. Report it privately through
[GitHub private vulnerability reporting](https://github.com/Jclaw-AI/doc2video/security/advisories/new),
with what the problem is, how to reproduce it, and the version or commit you tested.
We aim to acknowledge reports within 5 business days and will agree on the fix and disclosure timeline with you.

What matters most: API keys or proxy passwords leaking out of `~/.doc2video`, the settings panel or the logs; another
website or another user on the same machine reaching the local studio server (protected by a token); material or a
model's output making doc2video run commands or read files outside the project. Security fixes go into the latest
release and `main` only. If the problem also affects upstream Frametell (sitor-ai/frametell), please report it there too.
