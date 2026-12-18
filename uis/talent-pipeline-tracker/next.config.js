const path = require("path");

/** @type {import('next').NextConfig} */
const nextConfig = {
  // Keep Next's output tracing scoped to this monorepo, which has multiple lockfiles.
  outputFileTracingRoot: path.join(__dirname, "../.."),
};

module.exports = nextConfig;