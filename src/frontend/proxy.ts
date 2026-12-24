import { NextResponse, type NextRequest } from "next/server";

/**
 * Re-attaches the session token to the Authorization header before forwarding /api/v1/* to FastAPI
 * (via rewrites in next.config.ts).
 *
 * Rationale: certain reverse proxies in front of Next.js intercept Authorization headers (e.g. Google Cloud Shell
 * Web Preview, *.cloudshell.dev, redirects to its own login when Authorization is present). Therefore, the client
 * (lib/api/client.ts) transmits the token in X-AlEn-Token, which is mapped here back to Authorization.
 *
 * No authentication or RBAC evaluation occurs here: the backend API remains the sole authority for token
 * verification and RBAC (CLAUDE.md §2).
 */
export function proxy(request: NextRequest) {
  const token = request.headers.get("x-alen-token");
  if (!token) return NextResponse.next();

  const headers = new Headers(request.headers);
  headers.set("authorization", `Bearer ${token}`);
  headers.delete("x-alen-token");
  return NextResponse.next({ request: { headers } });
}

export const config = { matcher: "/api/v1/:path*" };
