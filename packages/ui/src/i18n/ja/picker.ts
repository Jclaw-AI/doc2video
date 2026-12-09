// SPDX-License-Identifier: AGPL-3.0-only
// Copyright 2026 JClawAI (https://jclawai.net)
import type zh from '../zh/picker';

const ja: typeof zh = {
  none: 'モデルを選択',
  search: '検索',
  searchHint: 'モデルを検索、またはモデル ID を入力',
  voiceSearch: '音声を検索',
  voiceHint: '左のボタンで、選ばずに試聴できます',
  recommended: 'おすすめ',
  noVision: '画像非対応',
  useTyped: '入力したモデル ID を使う',
  useOn: (v) => `${v.provider} で「${v.id}」を使う`,
  noMatch: '該当なし',
  noProvider: 'まだプロバイダーが接続されていません',
  providers: 'プロバイダー',
  manage: 'プロバイダーとモデル',
  mine: 'マイ音声',
  mineTag: 'マイ音声',
  addById: 'Volcengine の音声 ID を使う',
  addByIdTag: 'クローン音声も可',
  addByIdTitle: 'Volcengine の音声 ID を貼り付け',
  keyFirst: '先に Volcengine の API キーを入力してください',
  keyLabel: 'Volcengine API キー',
  keyPlaceholder: 'Volcengine API キー',
  keySave: '保存',
  keyWhere: 'Volcengine コンソールで取得',
  idLabel: '音声 ID',
  idPlaceholder: 'zh_female_…_bigtts または S_…',
  nameLabel: '名前（任意）',
  namePlaceholder: '名前を付ける（任意）',
  addVoice: '追加',
  checking: '確認中',
  checkingHint: 'この音声で一文読み上げて、使えるか確認しています…',
  idHint: 'Volcengine コンソールの音声一覧から voice_type をコピーしてください。リクエスト全体を貼り付けても大丈夫です。追加するときに一文読み上げて確認します。',
};
export default ja;
