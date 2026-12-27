// What the Try it page and its server route agree on.
import type {LiveOutcome} from './score';

export type Ask = {question: string; version: string; model: string; policy: boolean};
export type Reply = {reply: string; said: string; outcome: LiveOutcome; seconds: number};
export type Failed = {error: string};

/** The models that can be asked live. All three go through the one AICredits key. */
export const LIVE_MODELS = ['amazon/nova-2-lite-v1', 'anthropic/claude-haiku-5.5', 'openai/gpt-6-luna'];
