export declare const ENGINE_DIR: string;
export declare function engineModulesDir(): string;
export declare function linkProject(dir: string): void;
export declare function createProject(dir: string, opts?: { title?: string; style?: string; lang?: string; portrait?: boolean }): void;
export declare function openingLang(lang?: string): 'zh' | 'ja' | 'en';
