'use client';

import NextLink from 'next/link';
import {usePathname} from 'next/navigation';
import type {ReactNode} from 'react';
import {AppShell} from '@astryxdesign/core/AppShell';
import {LinkProvider} from '@astryxdesign/core/Link';
import {Theme} from '@astryxdesign/core/theme';
import {TopNav, TopNavHeading, TopNavItem} from '@astryxdesign/core/TopNav';
import {counterTheme} from '@/theme/counter';

export function Shell({children}: {children: ReactNode}) {
  const onQuestions = usePathname().startsWith('/questions');
  return (
    <Theme theme={counterTheme}>
      <LinkProvider component={NextLink}>
        <AppShell
          height={onQuestions ? 'fill' : 'auto'}
          variant="section"
          mobileNav={false}
          topNav={
            <TopNav
              heading={<TopNavHeading heading="Geeturaayi" headingHref="/" />}
              endContent={
                <>
                  <TopNavItem label="Findings" href="/" isSelected={!onQuestions} />
                  <TopNavItem label="Questions" href="/questions/" isSelected={onQuestions} />
                </>
              }
            />
          }>
          {children}
        </AppShell>
      </LinkProvider>
    </Theme>
  );
}
