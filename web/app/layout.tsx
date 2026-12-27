import type {Metadata, Viewport} from 'next';
import {Anek_Devanagari, Anek_Latin, Anek_Telugu} from 'next/font/google';
import type {ReactNode} from 'react';
import {Analytics} from '@vercel/analytics/next';
import '@astryxdesign/core/reset.css';
import '@astryxdesign/core/astryx.css';
import '@/theme/counter.css';
import {Shell} from '@/components/Shell';

// Anek is one family drawn for Latin, Devanagari and Telugu, so the same question looks alike in every language.
const latin = Anek_Latin({subsets: ['latin'], variable: '--font-latin'});
const devanagari = Anek_Devanagari({subsets: ['devanagari'], variable: '--font-devanagari', preload: false});
const telugu = Anek_Telugu({subsets: ['telugu'], variable: '--font-telugu', preload: false});

export const metadata: Metadata = {
  title: {default: 'Geeturaayi', template: '%s | Geeturaayi'},
  description: 'How often AI models give wrong answers about Indian government schemes, and what fixes it.',
};

// The site is always dark, whatever the visitor's device is set to. Shell passes the same mode to the theme.
export const viewport: Viewport = {colorScheme: 'dark', themeColor: '#141415'};

export default function RootLayout({children}: {children: ReactNode}) {
  return (
    <html lang="en" data-theme="dark" className={`${latin.variable} ${devanagari.variable} ${telugu.variable}`}>
      <body>
        <Shell>{children}</Shell>
        <Analytics />
      </body>
    </html>
  );
}
