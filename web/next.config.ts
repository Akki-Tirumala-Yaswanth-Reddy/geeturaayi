import type {NextConfig} from 'next';

const isDev = process.env.NODE_ENV === 'development';

const config: NextConfig = {
  // A build is plain static files, so any host can serve the dashboard without a server or API keys.
  output: isDev ? undefined : 'export',
  // The .local.ts files read the models' full replies, which are not published. Builds must not include them.
  pageExtensions: isDev ? ['local.ts', 'tsx', 'ts'] : ['tsx', 'ts'],
  trailingSlash: true,
  turbopack: {root: __dirname},
};

export default config;
