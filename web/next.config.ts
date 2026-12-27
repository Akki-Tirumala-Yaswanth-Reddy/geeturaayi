import type {NextConfig} from 'next';

// Every page is a plain static file. Only app/api/ask runs on a server, for the Try it page.
const config: NextConfig = {trailingSlash: true, turbopack: {root: __dirname}};

export default config;
