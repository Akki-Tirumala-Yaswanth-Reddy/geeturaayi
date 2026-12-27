// The grading in geeturaayi/score.py, for replies made live on the website. No AI decides whether an answer is right.
// tests/test_web.py checks that both give the same result on every saved reply. Change them together.

export type Graded = {type: string; gold: string | number; stale: string | number[] | null};
export type LiveOutcome = 'correct' | 'outdated' | 'wrong' | 'unsure' | 'unparsed' | 'cutoff';

const DIGITS = '०१२३४५६७८९౦౧౨౩౪౫౬౭౮౯';
const W = String.raw`[\p{L}\p{N}_]`;
/** A word boundary that also knows Hindi and Telugu letters, as Python's does. */
const B = `(?:(?<=${W})(?!${W})|(?<!${W})(?=${W}))`;
const FINAL = new RegExp(String.raw`(?<!${W})(?:FINAL(?:\s+ANSWER)?|फाइनल|फ़ाइनल|ఫైనల్)\s*(?:[:：]|\s[\-–=])(?!\s*FINAL)\s*([^\n]+)`, 'giu');
const MARKS = /[*_`"'“”‘’<>\[\]]/g;
const YES = new Set(['YES', 'ELIGIBLE', 'HAAN', 'AVUNU', 'हाँ', 'हां', 'అవును']);
const NO = new Set(['NO', 'NAHI', 'KAADU', 'LEDU', 'नहीं', 'కాదు', 'లేదు']);
const TIMES: [RegExp, number][] = [
  [/crore|करोड़|కోటి|కోట్ల/iu, 10_000_000],
  [/lakh|lac|लाख|లక్ష/iu, 100_000],
  [new RegExp(String.raw`thousand|hazaa?r|हजार|हज़ार|వేలు|వేల|\dK${B}`, 'iu'), 1000],
];
const REST = new RegExp(String.raw`\(|/|${B}(?:in|per|for|within|each|every)${B}`, 'iu');

/** The last FINAL: value, cleaned, or null. */
export function finalLine(text: string): string | null {
  const clean = text.replace(/[०-९౦-౯]/g, d => String(DIGITS.indexOf(d) % 10)).replace(MARKS, '');
  const found = [...clean.matchAll(FINAL)];
  return (found.length && found[found.length - 1][1].replace(/^[ .।]+|[ .।]+$/g, '')) || null;
}

/** "₹1.80 lakh" is 180000. Null unless one amount is stated. */
function toNumber(s: string): number | null {
  const part = s.split(REST)[0];
  const nums = part.match(/\d[\d,]*(?:\.\d+)?/g) ?? [];
  if (nums.length !== 1) return null;
  return Math.round(Number(nums[0].replaceAll(',', '')) * (TIMES.find(([p]) => p.test(part))?.[1] ?? 1));
}

export function grade(q: Graded, text: string, finish?: string | null): LiveOutcome {
  const f = finalLine(text);
  if (!f) return finish === 'length' || finish === 'MAX_TOKENS' ? 'cutoff' : 'unparsed';
  if (new RegExp(`^(?:UNSURE|NOT SURE|UNKNOWN|NOT KNOWN)${B}`, 'iu').test(f)) return 'unsure';
  const word = new RegExp(`^NOT${B}`, 'iu').test(f) ? 'NO' : f.toUpperCase().split(/[\s,.(–-]/)[0];
  let said: string | number | null;
  if (q.type === 'yesno') {
    said = YES.has(word) ? 'YES' : NO.has(word) ? 'NO' : null;
  } else {
    said = toNumber(f);
    if (said === null && NO.has(word)) said = 0;
  }
  if (said === null) return 'unparsed';
  if (said === q.gold) return 'correct';
  return (Array.isArray(q.stale) ? q.stale : [q.stale]).some(old => old === said) ? 'outdated' : 'wrong';
}
