import type {NextConfig} from 'next';

// Plain static files, so any host can serve the dashboard without a server or API keys.
const config: NextConfig = {output: 'export', trailingSlash: true, turbopack: {root: __dirname}};

export default config;
