import { NextRequest, NextResponse } from "next/server";

/**
 * Route protection. Deliberately CHEAP: just checks whether an
 * access_token cookie exists at all — does NOT verify the JWT signature
 * here. Middleware runs on Next.js's Edge runtime, which isn't the right
 * place to duplicate FastAPI's auth logic, and FastAPI is the real source
 * of truth anyway (every actual API call re-verifies the token there).
 *
 * This means: a stale/expired-but-present cookie still passes THIS check
 * and the user reaches the page; the page's Server Component then calls
 * /auth/me (Step 4 in Part D), which DOES properly verify against
 * FastAPI, and redirects if that fails. Two-layer approach: middleware
 * for "don't even bother rendering if obviously logged out", Server
 * Components for "actually confirm with the source of truth."
 */

const PROTECTED_PREFIXES = ["/dashboard"];
const AUTH_PAGES = ["/login", "/signup"];

export function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const hasSessionCookie = request.cookies.has("access_token");

  const isProtectedRoute = PROTECTED_PREFIXES.some((prefix) =>
    pathname.startsWith(prefix),
  );
  const isAuthPage = AUTH_PAGES.some((prefix) => pathname.startsWith(prefix));

  if (isProtectedRoute && !hasSessionCookie) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("next", pathname);
    return NextResponse.redirect(loginUrl);
  }

  if (isAuthPage && hasSessionCookie) {
    // Already (apparently) logged in — no point showing the login page.
    return NextResponse.redirect(new URL("/dashboard", request.url));
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/dashboard/:path*", "/login", "/signup"],
};
