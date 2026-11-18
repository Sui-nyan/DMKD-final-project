import createMiddleware from "next-intl/middleware";

import { routing } from "./i18n/routing";

// Next.js 16 renamed Middleware to Proxy; next-intl's middleware factory works
// unchanged. This negotiates Accept-Language and handles the locale prefix.
export default createMiddleware(routing);

export const config = {
  // Skip API routes, Next internals and static files.
  matcher: "/((?!api|trpc|_next|_vercel|.*\\..*).*)",
};
