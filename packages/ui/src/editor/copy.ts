// The editor's words in the panel's language, as one object (its messages take arguments): i18n/<locale>/editor.ts
import { useT, type Locale } from '../i18n';
import zh from '../i18n/zh/editor';
import en from '../i18n/en/editor';
import ja from '../i18n/ja/editor';

export type EditorCopy = typeof zh;
const COPY: Record<Locale, EditorCopy> = { ja, en, zh };
export const useShellCopy = (): { editor: EditorCopy } => ({ editor: COPY[useT().locale] ?? en });
/** the panel's language, as the editor names it */
export const useLang = (): { lang: Locale } => ({ lang: useT().locale });
