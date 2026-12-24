// Token de sesión. En producción lo emite Google Identity (AUTH_MODE=google en la API);
// en desarrollo /login guarda un token estático. El frontend nunca decide permisos.
const KEY = "alen_token";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.sessionStorage.getItem(KEY);
}

export function setToken(token: string): void {
  window.sessionStorage.setItem(KEY, token);
}

export function clearToken(): void {
  window.sessionStorage.removeItem(KEY);
}
