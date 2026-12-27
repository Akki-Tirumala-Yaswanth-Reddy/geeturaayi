import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral';

// The scheme counter: grey office paper, blue-black ink for everything you can press, and red pencil only for wrong answers.
// Each pair is [light, dark]. The site only uses dark, set in app/layout.tsx and components/Shell.tsx.
// After a change run: npm run theme
const family = 'var(--font-latin, system-ui), var(--font-devanagari, system-ui), var(--font-telugu, system-ui), sans-serif';

export const counterTheme = defineTheme({
  name: 'counter',
  extends: neutralTheme,
  tokens: {
    '--font-family-body': family,
    '--font-family-heading': family,
    '--color-background-body': ['#f6f6f5', '#141415'],
    '--color-background-surface': ['#f6f6f5', '#141415'],
    '--color-background-card': ['#ffffff', '#1b1b1d'],
    '--color-background-popover': ['#ffffff', '#232325'],
    '--color-text-primary': ['#17191c', '#ededed'],
    '--color-text-secondary': ['#50545a', '#a6a7ab'],
    '--color-accent': ['#1f4470', '#a9c6e8'],
    '--color-text-accent': ['#1f4470', '#a9c6e8'],
    '--color-on-accent': ['#ffffff', '#111315'],
  },
  localTokens: {
    '--verdict-wrong': ['#bf3a22', '#e0674f'],
    '--verdict-wrong-text': ['#a83019', '#f08973'],
    '--verdict-on-wrong': ['#ffffff', '#16110f'],
    '--verdict-unsure': ['#8d97a5', '#7d8795'],
    '--verdict-on-unsure': ['#111315', '#0e1013'],
    '--verdict-correct': ['#d3d9e1', '#3d444e'],
    '--verdict-on-correct': ['#17191c', '#ededed'],
  },
});
