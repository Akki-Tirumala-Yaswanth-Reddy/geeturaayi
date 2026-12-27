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
  const path = usePathname();
  const onQuestions = path.startsWith('/questions');
  const onProject = path.startsWith('/project');
  return (
    <Theme theme={counterTheme} mode="dark">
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
                  <TopNavItem label="Findings" href="/" isSelected={!onQuestions && !onProject} />
                  <TopNavItem label="Questions" href="/questions/" isSelected={onQuestions} />
                  <TopNavItem label="Project" href="/project/" isSelected={onProject} />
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
