// Carga única de Google Maps JavaScript API (SPEC §12 E8).
// El idioma de los textos propios del mapa (calles, controles) se fija en la primera carga de la página.

let loading: Promise<void> | null = null;
const CALLBACK = "__alenGoogleMapsReady";

export function loadGoogleMaps(apiKey: string, language: string): Promise<void> {
  if (typeof window === "undefined") return Promise.reject(new Error("Google Maps solo carga en el navegador"));
  if (typeof window.google?.maps?.importLibrary === "function") return Promise.resolve();
  if (!loading) {
    loading = new Promise<void>((resolve, reject) => {
      (window as unknown as Record<string, unknown>)[CALLBACK] = () => resolve();
      const params = new URLSearchParams({ key: apiKey, v: "weekly", language, region: "MX", loading: "async", callback: CALLBACK });
      const script = document.createElement("script");
      script.src = `https://maps.googleapis.com/maps/api/js?${params.toString()}`;
      script.async = true;
      script.onerror = () => {
        loading = null; // permite reintentar
        script.remove();
        reject(new Error("No se pudo cargar Google Maps"));
      };
      document.head.appendChild(script);
    });
  }
  return loading;
}

/** Map ID para marcadores avanzados. DEMO_MAP_ID sirve para desarrollo; en producción definir uno propio. */
export const MAP_ID = process.env.NEXT_PUBLIC_GOOGLE_MAPS_MAP_ID || "DEMO_MAP_ID";
