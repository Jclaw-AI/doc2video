// SPDX-License-Identifier: AGPL-3.0-only
// Copyright 2026 JClawAI (https://jclawai.net)
import type zh from '../zh/workbench';

const ja: typeof zh = {
  brand: 'doc2video',
  spentTitle: 'このプロジェクトで使った分',
  costDetails: '費用の内訳',
  costHeading: 'この動画で使った分',
  model: 'モデル',
  director: '監督モデル',
  pages: '作画モデル',
  input: '入力',
  output: '出力',
  cacheHit: 'キャッシュヒット',
  status: {
    revising: '修正中',
    exporting: '書き出し中',
    done: '完成',
    awaitingApproval: '絵コンテの確認待ち',
    awaitingFirstPage: '1 ページ目の確認待ち',
    paused: '一時停止中',
    pausing: '一時停止しています…',
    stageRunning: '{stage}中',
    preparing: '準備中',
  },
  backHome: 'ホームに戻る',
  backHomeAria: 'ホームに戻る',
  reconnecting: '接続が切れました。再接続しています',
  pauseTitle: 'いつでも再開できます。できあがった部分は作り直しません',
  pause: '一時停止',
  pausing: '一時停止しています…',
  resume: '制作を再開',
  views: '表示',
  talk: '会話',
  stage: '映像',
  conversationAria: '監督との会話',
  workbenchAria: 'ワークベンチ',
  resize: '会話パネルの幅を調整',
};

export default ja;
