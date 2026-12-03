/** @type {import('next').NextConfig} */
const nextConfig = {
  // Static export settings (used for production builds)
  // output: 'export',
  // distDir: 'out',

  env: {
    NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL || '',
  },

  async rewrites() {
    const supplierApi = process.env.SUPPLIER_API_PROXY_TARGET || 'http://127.0.0.1:8002';
    return {
      beforeFiles: [
        {
          source: '/supplier-directory.html',
          destination: `${supplierApi}/`,
        },
      ],
      afterFiles: [
        {
          source: '/api/:path*',
          destination: `${process.env.INCIDENT_API_PROXY_TARGET || process.env.API_PROXY_TARGET || 'http://127.0.0.1:8001'}/api/:path*`,
        },
        {
          source: '/suppliers/:path*',
          destination: `${supplierApi}/suppliers/:path*`,
        },
      ],
      fallback: [],
    };
  },
};

module.exports = nextConfig;