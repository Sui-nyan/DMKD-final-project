import type { NextRequest } from "next/server";
import createMiddleware from "next-intl/middleware";

import { routing } from "./i18n/routing";

// Next.js 16 renamed Middleware to Proxy; next-intl's middleware factory works
// unchanged. This negotiates Accept-Language and handles the locale prefix.
const negotiate = createMiddleware(routing);

export default function proxy(request: NextRequest) {
  const response = negotiate(request);
  // NextURL normalizes 127.0.0.1 to localhost. An absolute rewrite can
  // re-enter this proxy and redirect /en back to /. Let Next handle
  // default-locale rewrites locally after negotiation (including cookies).
  if (response.headers.has("x-middleware-rewrite")) {
    response.headers.delete("x-middleware-rewrite");
    response.headers.set("x-middleware-next", "1");
  }
  return response;
}

export const config = {
  // Skip API routes, Next internals and static files.
  matcher: "/((?!api|trpc|_next|_vercel|.*\\..*).*)",
};
