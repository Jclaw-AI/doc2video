// SPDX-License-Identifier: AGPL-3.0-only
// Copyright 2026 JClawAI (https://jclawai.net)
import type zh from '../zh';
import common from './common';
import home from './home';
import settings from './settings';
import workbench from './workbench';
import stage from './stage';
import conversation from './conversation';
import run from './run';
import picker from './picker';
import providers from './providers';
import assets from './assets';
import editor from './editor';

const ja: typeof zh = { common, home, settings, workbench, stage, conversation, run, picker, providers, assets, editor };
export default ja;
