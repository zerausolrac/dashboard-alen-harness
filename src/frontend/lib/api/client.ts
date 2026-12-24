import { getToken } from "./session";

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string) {
    super(message);
  }
  get unauthorized(): boolean {
    return this.status === 401 || this.status === 403;
  }
}

type Params = Record<string, string | number | null | undefined>;

export function buildQuery(params: Params = {}): string {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== null && v !== undefined && v !== "") q.set(k, String(v));
  }
  const s = q.toString();
  return s ? `?${s}` : "";
}

async function request<T>(method: "GET" | "POST", path: string, opts: { params?: Params; body?: unknown; signal?: AbortSignal } = {}): Promise<T> {
  const token = getToken();
  const res = await fetch(`/api/v1${path}${buildQuery(opts.params)}`, {
    method,
    signal: opts.signal,
    headers: {
      Accept: "application/json",
      ...(opts.body !== undefined ? { "Content-Type": "application/json" } : {}),
      // El navegador NO manda Authorization: algunos proxies delante de Next.js lo interceptan
      // (la Vista previa web de Cloud Shell redirige a su propio login si lo ve). proxy.ts convierte
      // X-AlEn-Token en Authorization antes de reenviar a la API, que es la única que lo valida.
      ...(token ? { "X-AlEn-Token": token } : {}),
    },
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  });
  if (!res.ok) {
    let code = "HTTP_ERROR";
    let message = `Error ${res.status}`;
    try {
      const j = await res.json();
      code = j?.error?.code ?? code;
      message = j?.error?.message ?? message;
    } catch {
      /* cuerpo no JSON */
    }
    throw new ApiError(res.status, code, message);
  }
  return (await res.json()) as T;
}

export const api = {
  get: <T>(path: string, params?: Params, signal?: AbortSignal) => request<T>("GET", path, { params, signal }),
  post: <T>(path: string, body: unknown) => request<T>("POST", path, { body }),
};
