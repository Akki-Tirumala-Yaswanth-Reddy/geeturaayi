import {readFile} from 'node:fs/promises';
import path from 'node:path';
import {results} from '@/lib/results';

/**
 * The full replies behind the given answers: /replies/?keys=a,b. They can contain false advice, so they stay on this computer.
 * next.config.ts only knows about .local.ts files while `npm run dev` runs, so this is never part of a build.
 */
export async function GET(request: Request) {
  const keys = new Set(new URL(request.url).searchParams.get('keys')?.split(','));
  const file = path.join(process.cwd(), '..', 'runs', `${results.run.replace(/_public$/, '')}.jsonl`);
  let lines: string[];
  try {
    lines = (await readFile(file, 'utf8')).split('\n').filter(Boolean);
  } catch {
    return Response.json({error: `There are no full replies on this computer. They are saved in runs/${path.basename(file)} by a run.`}, {status: 404});
  }
  const replies: Record<string, string> = {};
  for (const line of lines) {
    const row = JSON.parse(line) as {key: string; answer: string};
    if (keys.has(row.key)) replies[row.key] = row.answer;
  }
  return Response.json({replies});
}
