import claude from '../assets/providers/claude.svg';
import gemini from '../assets/providers/gemini.svg';
import deepseek from '../assets/providers/deepseek.svg';
import zhipu from '../assets/providers/zhipu.svg';
import qwen from '../assets/providers/qwen.svg';
import minimax from '../assets/providers/minimax.svg';
import siliconflow from '../assets/providers/siliconflow.svg';
import doubao from '../assets/providers/doubao.svg';
import hunyuan from '../assets/providers/hunyuan.svg';
import volcengine from '../assets/providers/volcengine.svg';
import openai from '../assets/providers/openai.svg?raw';
import kimi from '../assets/providers/kimi.svg?raw';
import grok from '../assets/providers/grok.svg?raw';
import openrouter from '../assets/providers/openrouter.svg?raw';
import xiaomi from '../assets/providers/xiaomi.svg?raw';
import ollama from '../assets/providers/ollama.svg?raw';
import elevenlabs from '../assets/providers/elevenlabs.svg?raw';

// Each provider by its own mark (assets/providers, see NOTICE.md). Marks in colour are images; one-colour marks are
// drawn inline in the text colour, so they read on either theme. A provider without a mark gets its initial.

const COLOR: Record<string, string> = {
  anthropic: claude, google: gemini, deepseek, zhipu, qwen, 'minimax-cn': minimax, siliconflow,
  'volcengine-ark': doubao, hunyuan, volcengine,
};
// APIRouter: a plain, generic routing mark of our own (one input fanning out to three), not any company's logo
const apirouter = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="5" cy="12" r="2.5"/><path d="M7.5 12H11"/><path d="M11 12c2.5 0 3-6 6.5-6"/><path d="M11 12h6.5"/><path d="M11 12c2.5 0 3 6 6.5 6"/><circle cx="19.5" cy="6" r="1.5" fill="currentColor" stroke="none"/><circle cx="19.5" cy="12" r="1.5" fill="currentColor" stroke="none"/><circle cx="19.5" cy="18" r="1.5" fill="currentColor" stroke="none"/></svg>';
// drawn inline: one-colour marks (and APIRouter's generic one), and Kimi, whose letter is drawn in the text colour beside its blue dot
const MONO: Record<string, string> = { apirouter, 'moonshotai-cn': kimi, openai, xai: grok, openrouter, xiaomi, ollama, elevenlabs };

export function ProviderLogo({ id, name, size = 20, className = '' }: { id: string; name?: string; size?: number; className?: string }) {
  const box = `inline-flex shrink-0 items-center justify-center ${className}`;
  if (COLOR[id]) return <img src={COLOR[id]} alt="" width={size} height={size} className={box} draggable={false} />;
  if (MONO[id]) return <span className={`${box} text-ink [&>svg]:h-full [&>svg]:w-full`} style={{ width: size, height: size }} aria-hidden dangerouslySetInnerHTML={{ __html: MONO[id] }} />;
  return (
    <span className={`${box} rounded-[6px] bg-ink/[0.08] font-medium text-ink-2`} style={{ width: size, height: size, fontSize: Math.round(size * 0.52) }} aria-hidden>
      {(name || id).slice(0, 1).toUpperCase()}
    </span>
  );
}
