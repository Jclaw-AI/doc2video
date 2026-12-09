export { Studio, type MaterialFile, type OpenFile, type StudioOptions } from './studio.js';
export { DATA_DIR, PROJECTS_DIR, configFile, withDefaults, type Config, type ConfigContext, type ConfigStore } from './config.js';
export type * from './types.js';
export type { Renderer, CreditFacts } from '@doc2video/agent';
/** a file written into a project through the checked helper (never through a link) */
export { writeIn, readIn, listIn } from '@doc2video/agent';
export { tr, locale, systemLocale } from './i18n.js';
export { narratorTone, previewLine, ttsConfigured, ttsKey, TTS_PROVIDERS } from './tts.js';
/** the sample shipped with a built-in voice (no key needed to hear it) */
export { bundledSample as voiceSample } from '@doc2video/voice';
export { COVER_IMAGE } from './runner.js';
/** the user's pictures for a film (素材) */
export { USER_ASSETS_DIR, type UserAsset, type UserAssetType } from '@doc2video/agent';
export { sniff, type NewUserAsset, type Sniffed } from './assets.js';
export { sanitizeSvg, type CleanSvg } from './svg.js';
/** a film edited by hand: a page's text and base, a version of its history */
export type { FilmVersion, PageSource } from './edit.js';
