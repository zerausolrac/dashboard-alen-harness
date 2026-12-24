"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { ResourceView } from "@/components/states/ResourceView";
import { ViewToggle } from "@/components/ui/Card";
import type { DeliveriesMap as DeliveriesMapData } from "@/lib/api/types";
import { useI18n } from "@/lib/i18n/I18nContext";
import type { Resource } from "@/lib/hooks/useApiResource";
import { buildMapModel, OTIF_COLOR_VAR, SEMAFORO_COLOR_VAR, type MapModel, type OtifBand, type Semaforo } from "@/lib/maps/deliveries";
import { loadGoogleMaps, MAP_ID } from "@/lib/maps/loadGoogleMaps";

// Se lee de forma literal para que Next.js lo incluya en el bundle del navegador.
const API_KEY = process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY ?? "";
const MEXICO = { lat: 23.6, lng: -102.5 };
const OTIF_ICON: Record<OtifBand, string> = { good: "✓", warning: "●", critical: "▲", none: "–" };

function cssVar(name: string, fallback: string): string {
  if (typeof window === "undefined") return fallback;
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim() || fallback;
}

/** Contenido de InfoWindow con nodos de texto (nunca innerHTML con datos de la API). */
function infoNode(title: string, lines: string[]): HTMLElement {
  const root = document.createElement("div");
  root.style.cssText = "font: 12px/1.4 system-ui, sans-serif; color: #191919; min-width: 160px";
  const h = document.createElement("p");
  h.style.cssText = "font-weight: 600; margin: 0 0 4px";
  h.textContent = title;
  root.appendChild(h);
  for (const l of lines) {
    const p = document.createElement("p");
    p.style.margin = "0";
    p.textContent = l;
    root.appendChild(p);
  }
  return root;
}

function GoogleMapCanvas({ model, onError }: { model: MapModel; onError: () => void }) {
  const { t, fmt, locale } = useI18n();
  const el = useRef<HTMLDivElement>(null);
  const mapRef = useRef<google.maps.Map | null>(null);
  const [ready, setReady] = useState(false);

  // 1) Carga la API y crea el mapa una sola vez.
  useEffect(() => {
    let cancelled = false;
    (window as unknown as { gm_authFailure?: () => void }).gm_authFailure = onError; // key inválida o dominio no permitido
    loadGoogleMaps(API_KEY, locale)
      .then(async () => {
        const { Map } = (await google.maps.importLibrary("maps")) as google.maps.MapsLibrary;
        if (cancelled || !el.current || mapRef.current) return;
        mapRef.current = new Map(el.current, {
          center: MEXICO, zoom: 5, mapId: MAP_ID, gestureHandling: "cooperative",
          streetViewControl: false, mapTypeControl: false, fullscreenControl: true,
        });
        setReady(true);
      })
      .catch(() => !cancelled && onError());
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps -- el idioma de Google Maps se fija en la primera carga
  }, []);

  // 2) Dibuja plantas, destinos y flujos; se redibuja al cambiar datos o idioma.
  useEffect(() => {
    const map = mapRef.current;
    if (!ready || !map) return;
    let cancelled = false;
    const cleanups: (() => void)[] = [];
    (async () => {
      const [{ Polyline, InfoWindow }, { AdvancedMarkerElement }, { LatLngBounds }] = await Promise.all([
        google.maps.importLibrary("maps") as Promise<google.maps.MapsLibrary>,
        google.maps.importLibrary("marker") as Promise<google.maps.MarkerLibrary>,
        google.maps.importLibrary("core") as Promise<google.maps.CoreLibrary>,
      ]);
      if (cancelled) return;
      const info = new InfoWindow();
      cleanups.push(() => info.close());
      const bounds = new LatLngBounds();

      for (const l of model.lines) {
        const f = l.flow;
        const line = new Polyline({
          map, geodesic: true, strokeColor: cssVar(OTIF_COLOR_VAR[l.band], "#5f6368"), strokeOpacity: 0.75, strokeWeight: l.weight,
          path: [{ lat: l.plant.latitud, lng: l.plant.longitud }, { lat: f.latitud, lng: f.longitud }],
        });
        line.addListener("click", (e: google.maps.MapMouseEvent) => {
          info.setContent(infoNode(`${l.plant.nombre_centro} → ${f.ciudad}`, [
            t.map.infoEmbarques(fmt.integer(f.total_embarques)), t.map.infoOtif(fmt.pct(f.otif_pct)),
            t.map.infoEnRuta(fmt.integer(f.en_ruta)), t.map.infoIncidencias(fmt.integer(f.incidencias)),
            t.map.infoCosto(fmt.mxn(f.costo_promedio_flete)),
          ]));
          info.setPosition(e.latLng);
          info.open({ map });
        });
        cleanups.push(() => line.setMap(null));
      }

      for (const c of model.cities) {
        const dot = document.createElement("div");
        dot.style.cssText = `width:${c.size}px;height:${c.size}px;border-radius:50%;background:${cssVar("--brand-blue", "#0b4f9c")};opacity:.8;border:2px solid #fff;box-shadow:0 1px 3px rgba(0,0,0,.35);transform:translateY(50%)`;
        const m = new AdvancedMarkerElement({ map, position: { lat: c.latitud, lng: c.longitud }, content: dot, title: `${c.ciudad} · ${t.map.infoEmbarques(fmt.integer(c.total_embarques))}`, gmpClickable: true });
        m.addListener("click", () => {
          info.setContent(infoNode(`${c.ciudad} (${c.pais})`, [
            t.region[c.region_destino] ?? c.region_destino, t.map.infoEmbarques(fmt.integer(c.total_embarques)),
            t.map.infoEnRuta(fmt.integer(c.en_ruta)), t.map.infoIncidencias(fmt.integer(c.incidencias)),
          ]));
          info.open({ map, anchor: m });
        });
        bounds.extend({ lat: c.latitud, lng: c.longitud });
        cleanups.push(() => { m.map = null; });
      }

      for (const p of model.plants) {
        const sq = document.createElement("div");
        sq.style.cssText = `width:18px;height:18px;border-radius:3px;background:${cssVar(SEMAFORO_COLOR_VAR[p.semaforo], "#5f6368")};border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.45);transform:translateY(50%)`;
        const m = new AdvancedMarkerElement({ map, position: { lat: p.latitud, lng: p.longitud }, content: sq, title: p.nombre_centro, zIndex: 1000, gmpClickable: true });
        m.addListener("click", () => {
          info.setContent(infoNode(p.nombre_centro, [
            t.tipoCentro[p.tipo_centro] ?? p.tipo_centro, t.map.infoEmbarques(fmt.integer(p.total_embarques)),
            ...(p.semaforo !== "NONE" ? [t.status[p.semaforo]] : []),
          ]));
          info.open({ map, anchor: m });
        });
        bounds.extend({ lat: p.latitud, lng: p.longitud });
        cleanups.push(() => { m.map = null; });
      }
      if (!bounds.isEmpty()) map.fitBounds(bounds, 48);
    })().catch(() => !cancelled && onError());
    return () => { cancelled = true; cleanups.forEach((c) => c()); };
  }, [ready, model, t, fmt, onError]);

  return <div ref={el} role="region" aria-label={t.map.aria} className="h-[28rem] w-full overflow-hidden rounded-lg border border-line bg-brand-wash" />;
}

function FlowsTable({ model }: { model: MapModel }) {
  const { t, fmt } = useI18n();
  const rows = [...model.lines].sort((a, b) => a.plant.nombre_centro.localeCompare(b.plant.nombre_centro) || b.flow.total_embarques - a.flow.total_embarques);
  return (
    <div className="max-h-[28rem] overflow-auto">
      <table className="tabular w-full text-sm">
        <thead className="sticky top-0 bg-surface text-left text-xs text-ink-2">
          <tr><th className="py-1">{t.map.colOrigen}</th><th>{t.map.colDestino}</th><th>{t.map.colPais}</th><th className="text-right">{t.map.colEmbarques}</th><th className="text-right">{t.map.colOtif}</th><th className="text-right">{t.map.colEnRuta}</th><th className="text-right">{t.map.colIncidencias}</th><th className="text-right">{t.map.colCosto}</th></tr>
        </thead>
        <tbody>
          {rows.map(({ flow: f, plant, band }) => (
            <tr key={`${f.werks_origen}-${f.ciudad}`} data-otif={band} className="border-t border-line">
              <td className="py-1.5">{plant.nombre_centro}</td>
              <td className="font-medium">{f.ciudad}</td>
              <td>{f.pais}</td>
              <td className="text-right">{fmt.integer(f.total_embarques)}</td>
              <td className="text-right"><span aria-hidden className="mr-1" style={{ color: `var(${OTIF_COLOR_VAR[band]})` }}>{OTIF_ICON[band]}</span>{fmt.pct(f.otif_pct)}</td>
              <td className="text-right">{fmt.integer(f.en_ruta)}</td>
              <td className="text-right">{fmt.integer(f.incidencias)}</td>
              <td className="text-right">{fmt.mxn(f.costo_promedio_flete)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Legend() {
  const { t } = useI18n();
  const otif: [OtifBand, string][] = [["good", t.map.otifGood], ["warning", t.map.otifWarn], ["critical", t.map.otifBad], ["none", t.map.otifNone]];
  return (
    <ul aria-label={t.map.legend} className="mt-3 flex flex-wrap gap-x-5 gap-y-1 text-xs text-ink-2">
      <li className="flex items-center gap-1.5"><span aria-hidden className="inline-block h-3 w-3 rounded-sm border border-line" style={{ background: "var(--status-good)" }} />{t.map.legendPlant}</li>
      <li className="flex items-center gap-1.5"><span aria-hidden className="inline-block h-3 w-3 rounded-full" style={{ background: "var(--brand-blue)" }} />{t.map.legendCity}</li>
      {otif.map(([band, label]) => (
        <li key={band} className="flex items-center gap-1.5">
          <svg width="18" height="6" aria-hidden><line x1="0" y1="3" x2="18" y2="3" stroke={`var(${OTIF_COLOR_VAR[band]})`} strokeWidth="3" /></svg>
          <span aria-hidden style={{ color: `var(${OTIF_COLOR_VAR[band]})` }}>{OTIF_ICON[band]}</span>{label}
        </li>
      ))}
    </ul>
  );
}

function MapContent({ data, semaforos }: { data: DeliveriesMapData; semaforos: Record<string, Semaforo> }) {
  const { t } = useI18n();
  const [failed, setFailed] = useState(false);
  const canMap = API_KEY !== "" && !failed;
  const [table, setTable] = useState(false);
  const model = useMemo(() => buildMapModel(data, semaforos), [data, semaforos]);
  const onError = useMemo(() => () => setFailed(true), []);
  return (
    // Sin título propio: la sección que lo contiene ya tiene el encabezado "Mapa de entregas".
    <div className="rounded-xl border border-line bg-surface p-5 shadow-sm">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <p className="text-sm text-ink-2">{t.map.subtitle}</p>
        {canMap && <ViewToggle table={table} onChange={setTable} visualLabel={t.common.map} />}
      </div>
      {!canMap && (
        <p role="status" className="mb-3 rounded-lg border border-line bg-brand-wash px-4 py-2 text-sm">
          {API_KEY === "" ? t.map.notConfigured : t.map.loadError}
        </p>
      )}
      {canMap && !table ? <GoogleMapCanvas model={model} onError={onError} /> : <FlowsTable model={model} />}
      <Legend />
    </div>
  );
}

/** DR-3 (SPEC §12 E8) — Estados: loading | success | empty | error, y "no configurado" sin API key. */
export function DeliveriesMap({ mapData, semaforos }: { mapData: Resource<DeliveriesMapData>; semaforos: Record<string, Semaforo> }) {
  const { t } = useI18n();
  return (
    <ResourceView resource={mapData} emptyMessage={t.map.empty} errorMessage={t.map.error}>
      {(d) => <MapContent data={d} semaforos={semaforos} />}
    </ResourceView>
  );
}

