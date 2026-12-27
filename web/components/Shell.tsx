'use client';

import NextLink from 'next/link';
import {usePathname} from 'next/navigation';
import type {ReactNode} from 'react';
import {AppShell} from '@astryxdesign/core/AppShell';
import {LinkProvider} from '@astryxdesign/core/Link';
import {useMediaQuery} from '@astryxdesign/core/hooks';
import {Theme} from '@astryxdesign/core/theme';
import {TopNav, TopNavHeading, TopNavItem} from '@astryxdesign/core/TopNav';
import {counterTheme} from '@/theme/counter';

export function Shell({children}: {children: ReactNode}) {
  const path = usePathname();
  const onQuestions = path.startsWith('/questions');
  const onProject = path.startsWith('/project');
  const onTry = path.startsWith('/try');
  const onFix = path.startsWith('/fix');
  // On a phone the links go under the name. Less space around each keeps them on one line, even on a small phone.
  const tight = useMediaQuery('(max-width: 479px)') ? {paddingInline: 'var(--spacing-1-5)'} : undefined;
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
                  <TopNavItem label="Findings" href="/" isSelected={!onQuestions && !onProject && !onTry && !onFix} style={tight} />
                  <TopNavItem label="Questions" href="/questions/" isSelected={onQuestions} style={tight} />
                  <TopNavItem label="The fix" href="/fix/" isSelected={onFix} style={tight} />
                  <TopNavItem label="Try it" href="/try/" isSelected={onTry} style={tight} />
                  <TopNavItem label="Project" href="/project/" isSelected={onProject} style={tight} />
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
