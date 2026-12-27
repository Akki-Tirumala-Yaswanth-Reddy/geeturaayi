import {createHash} from 'node:crypto';
import {getCache} from '@vercel/functions';
import live from '@/data/live.json';
import {LIVE_MODELS, type Ask, type Failed, type Reply} from '@/lib/live';
import {results as r} from '@/lib/results';
import {finalLine, grade, type Graded} from '@/lib/score';

export const maxDuration = 60;

// The cost is limited in two places. These daily counts sit in Vercel's cache, which can forget them.
// The budget set on the AICredits key is the limit that always holds.
const PER_DAY = 300;
const PER_VISITOR = 40;

const no = (status: number, error: string) => Response.json({error} satisfies Failed, {status});

/** Count one more use today, in India's time. False once the limit is reached. */
async function take(name: string, limit: number) {
  const key = `ask:${new Date(Date.now() + 5.5 * 3600_000).toISOString().slice(0, 10)}:${name}`;
  try {
    const cache = getCache();
    const used = Number(await cache.get(key)) || 0;
    if (used >= limit) return false;
    await cache.set(key, used + 1, {ttl: 86_400});
  } catch (e) {
    console.error('The daily count is unavailable', e);
  }
  return true;
}

/** Ask one of our own questions again. A visitor chooses from lists and can never send their own text to a model. */
export async function POST(request: Request) {
  const {question, version, model, policy} = ((await request.json().catch(() => null)) ?? {}) as Partial<Ask>;
  const q = r.questions.find(x => x.id === question);
  if (!q || !version || !Object.hasOwn(q.versions, version) || r.controls.includes(version)
    || !model || !LIVE_MODELS.includes(model) || typeof policy !== 'boolean') {
    return no(400, 'Choose a question, a version and a model from the lists.');
  }
  const key = process.env.AICREDITS_API_KEY?.trim();
  if (!key) return no(503, 'Live questions are switched off right now. Every saved reply is on the Questions page.');

  const visitor = createHash('sha256').update(`${key}|${request.headers.get('x-forwarded-for') ?? ''}`).digest('hex').slice(0, 16);
  if (!(await take(visitor, PER_VISITOR))) return no(429, `You have asked ${PER_VISITOR} questions today, which is the limit for one visitor. Try again tomorrow.`);
  if (!(await take('all', PER_DAY))) return no(429, 'Today’s live questions are used up. Try again tomorrow, or read the saved replies on the Questions page.');

  const facts = live.questions[q.id as keyof typeof live.questions];
  const system = policy ? live.grounded.replace('{text}', () => live.policy[facts.scheme as keyof typeof live.policy]) : live.instructions;
  const start = Date.now();
  let res: Response;
  try {
    res = await fetch('https://api.aicredits.in/v1/chat/completions', {
      method: 'POST',
      headers: {authorization: `Bearer ${key}`, 'content-type': 'application/json'},
      body: JSON.stringify({
        model, messages: [{role: 'system', content: system}, {role: 'user', content: q.versions[version]}], max_completion_tokens: 8000,
        ...(live.noSampling.includes(model) ? {} : {temperature: 0, seed: 7}),
      }),
      cache: 'no-store', signal: AbortSignal.timeout(50_000),
    });
  } catch {
    return no(504, 'The model did not reply in time. Try again.');
  }
  if (!res.ok) {
    console.error('AICredits', res.status, (await res.text()).slice(0, 300));
    return res.status === 402 || res.status === 401 || res.status === 403
      ? no(503, 'The budget for live questions is used up. Every saved reply is on the Questions page.')
      : no(502, 'The model is busy. Wait a few seconds and try again.');
  }
  const choice = (await res.json().catch(() => null))?.choices?.[0];
  if (typeof choice?.message?.content !== 'string') return no(502, 'The model sent an empty reply. Try again.');
  const reply = choice.message.content.replace(/<think>[\s\S]*?<\/think>/g, '').trim();
  return Response.json({
    reply, said: (finalLine(reply) ?? 'none given').slice(0, 40), outcome: grade(facts as Graded, reply, choice.finish_reason),
    seconds: (Date.now() - start) / 1000,
  } satisfies Reply);
}
