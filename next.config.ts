import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";

const withNextIntl = createNextIntlPlugin("./i18n/request.ts");

const nextConfig: NextConfig = {
  // Pages read request-time data (SQLite, chat sessions), so keep the default
  // dynamic behaviour rather than opting into Cache Components.
  cacheComponents: false,
  partialPrefetching: false,
  async rewrites() {
    return {
      beforeFiles: [
        { source: "/", destination: "/en" },
        { source: "/chat/:path*", destination: "/en/chat/:path*" },
        { source: "/tour/:path*", destination: "/en/tour/:path*" },
      ],
    };
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default withNextIntl(nextConfig);
