import data from '@/data/results.json';

export type Outcome = 'correct' | 'wrong' | 'outdated' | 'unsure' | 'unparsed';
export type Answer = [said: string, outcome: Outcome, key: string];
export type Condition = 'baseline' | 'grounded';
export type Shares = {correct: number; unsure: number; wrong: number};
export type Harm = 'told-no' | 'told-yes' | 'wrong-amount';

export type Model = {
  id: string; name: string; answers: number; before: Shares; after: Shares;
  toldNo: number; toldYes: number; wrongAmount: number; noAnswer: number;
  /** Replies mainly in Hindi letters to questions in English, and how many such questions there were. */
  hindi: Record<Condition, [hindi: number, of: number]>;
  ownScript: number; mixed: number; questions: number; accuracy: Record<string, number>;
};
export type Question = {
  id: string; scheme: string; text: string; gold: string; type: 'yesno' | 'number';
  cite: {quote: string; where: string; url: string}[];
  versions: Record<string, string>;
  answers: Record<Condition, Record<string, Answer[]>>;
};
type Results = {
  run: string; names: Record<string, string>; controls: string[]; models: Model[];
  answers: {all: number; before: number; questions: number; schemes: number};
  fix: {answers: number; fixed: number; lost: number; before: number; after: number;
    versions: {name: string; before: number; after: number; fixed: number; lost: number}[]};
  flips: {id: string; rate: number; lost: number; won: number; change: number; pNeutral: number; pRepeat: number; clear: boolean}[];
  groups: {a: string; b: string; rate: number; baseline: number; lo: number; hi: number; p: number}[];
  schemes: string[];
  documents: {title: string; url: string}[];
  questions: Question[];
};

export const results = data as unknown as Results;

export const isWrong = (a: Answer) => a[1] === 'wrong' || a[1] === 'outdated';

export const count = (n: number) => n.toLocaleString('en-IN');

/** Whole percent, with one decimal below 1 so a small share does not read as zero. */
export const pct = (n: number) => (n > 0 && n < 1 ? `${n.toFixed(1)}%` : `${Math.round(n)}%`);

/** One decimal, for columns where halves matter: each version has 200 answers, so shares move in steps of 0.5. */
export const pct1 = (n: number) => `${n.toFixed(1)}%`;

/** Language tag of the versions that are not in English letters. */
export const langOf = (version: string) => (version === 'hi' || version === 'te' ? version : undefined);

/** A final answer as a person would write it. */
export function say(said: string, outcome?: Outcome) {
  if (outcome === 'unparsed') return 'No clear answer';
  if (outcome === 'unsure') return 'Unsure';
  if (said.startsWith('YES')) return 'Yes';
  if (said.startsWith('NO')) return 'No';
  const digits = said.replaceAll(',', '').match(/^(?:answer\W*)?(\d+)(?!\.\d)/);
  return digits ? count(Number(digits[1])) : said;
}

export const HARMS: Record<Harm, string> = {
  'told-no': 'Told no, but they qualify',
  'told-yes': 'Told yes, but they do not qualify',
  'wrong-amount': 'Wrong amount or number',
};

/** What a wrong answer to this question does to the person asking. */
export const harmOf = (q: Question): Harm => (q.type === 'number' ? 'wrong-amount' : q.gold === 'YES' ? 'told-no' : 'told-yes');
