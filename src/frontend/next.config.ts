import type { NextConfig } from "next";

// The browser calls same-origin /api/v1/*; Next.js proxies/rewrites the request to FastAPI.
// Eliminates CORS issues and ensures the token only travels via the Authorization header.
const API_BASE_URL = process.env.API_BASE_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  reactStrictMode: true,
  poweredByHeader: false,
  // Only applies to `next dev`: permits Cloud Shell "Web Preview"
  // (e.g. 3000-cs-XXXX-default.cs-us-central1-pits.cloudshell.dev). "**" covers multiple subdomain levels.
  allowedDevOrigins: ["**.cloudshell.dev"],
  async rewrites() {
    return [{ source: "/api/v1/:path*", destination: `${API_BASE_URL}/api/v1/:path*` }];
  },
};

export default nextConfig;
