import React, { useState } from "react";

type AtlasPlace = {
  stable_id: string;
  original_name: string;
  canonical_name?: string | null;
  resolution_status: string;
  latitude?: number | null;
  longitude?: number | null;
  anchor: string;
};

function hasPosition(place: AtlasPlace): place is AtlasPlace & { latitude: number; longitude: number } {
  return place.resolution_status === "verified"
    && typeof place.latitude === "number" && Math.abs(place.latitude) <= 90
    && typeof place.longitude === "number" && Math.abs(place.longitude) <= 180;
}

// Local equirectangular sketch. Preserve proportions and leave room for the pin radii.
export function projectPlaces(places: readonly AtlasPlace[]) {
  const located = places.filter(hasPosition);
  if (!located.length) return [];
  const latitudes = located.map(place => place.latitude);
  const longitudes = located.map(place => place.longitude);
  const north = Math.max(...latitudes);
  const south = Math.min(...latitudes);
  const west = Math.min(...longitudes);
  const east = Math.max(...longitudes);
  const latitude = (north + south) / 2;
  const parallel = Math.cos(latitude * Math.PI / 180);
  const scale = Math.max((east - west) * parallel / 260, (north - south) / 132, 1e-10);
  return located.map((place, index) => ({
    id: place.stable_id,
    name: place.canonical_name?.trim() || place.original_name,
    href: "#" + place.anchor.replace(/^#/, ""),
    number: index + 1,
    x: 160 + (place.longitude - (west + east) / 2) * parallel / scale,
    y: 90 - (place.latitude - latitude) / scale,
  }));
}

export function PlaceAtlas({ places }: { places: readonly AtlasPlace[] }) {
  const [active, setActive] = useState<string | null>(null);
  if (!places.length) return null;
  const pins = projectPlaces(places);
  const pending = places.filter(place => place.resolution_status !== "verified").length;
  const missing = places.length - pins.length - pending;
  const summary = [`${pins.length} 处已定位`, pending && `${pending} 处待确认`, missing && `${missing} 处缺少有效坐标`]
    .filter(Boolean).join(" · ");
  const foreground = pins.find(pin => pin.id === active);
  const ordered = foreground ? [...pins.filter(pin => pin !== foreground), foreground] : pins;

  function highlight(id: string) {
    const select = () => setActive(id);
    const clear = () => setActive(null);
    return { onMouseEnter: select, onMouseLeave: clear, onFocus: select, onBlur: clear };
  }

  return <section aria-label="地点分布" className="place-atlas">
    <style>{atlasCSS}</style>
    <div className="atlas-heading"><b>地点分布</b><span>{summary}</span></div>
    {pins.length > 0 && <div className="atlas-body">
      <svg viewBox="0 0 320 180" aria-hidden="true">
        <path d="M80 0V180 M160 0V180 M240 0V180 M0 45H320 M0 90H320 M0 135H320" stroke="#172f4220" />
        <path d="M6 20L11 6L16 20L11 16Z" fill="#172f42" />
        <text x="11" y="34" fontSize="11" textAnchor="middle" fill="#172f42">北</text>
        {ordered.map(pin => <g key={pin.id} transform={`translate(${pin.x} ${pin.y})`}>
          <a href={pin.href} tabIndex={-1} data-active={active === pin.id} {...highlight(pin.id)}>
            <title>{pin.name}</title>
            <circle r="13" stroke="#fffaf0" strokeWidth="2" />
            <text textAnchor="middle" y="4" fill="white" fontSize="12" fontWeight="bold">{pin.number}</text>
        </a>
        </g>)}
      </svg>
      <div className="atlas-index">
        {pins.map(pin => <a key={pin.id} href={pin.href} data-active={active === pin.id}
          {...highlight(pin.id)}>
          <b>{pin.number}</b><span>{pin.name}</span>
        </a>)}
      </div>
    </div>}
  </section>;
}

const atlasCSS = `
.place-atlas { container-type:inline-size; margin-block:16px; color:#172f42; font-size:14px }
.atlas-heading { display:flex; align-items:baseline; flex-wrap:wrap; gap:4px 12px; margin-bottom:8px }
.atlas-heading span { font-size:12px }
.atlas-body { display:grid; grid-template-columns: minmax(0,3fr) minmax(0,2fr); gap:12px }
.atlas-body svg { width:100%; height:100%; max-height:200px; background:#f8f4eb; border:1px solid #172f4224; box-sizing:border-box }
.atlas-body svg circle { fill:#b63c24 }
.atlas-body svg [data-active=true] circle { fill:#172f42 }
.atlas-index { max-height:200px; overflow:auto }
.atlas-index a { display:flex; align-items:center; gap:8px; min-height:42px; padding:0 6px; color:#172f42; overflow-wrap:anywhere; text-decoration:none; border-bottom:1px solid #172f4224 }
.atlas-index a:focus-visible { outline:2px solid #172f42; outline-offset:-2px }
.atlas-index a[data-active=true] { background:#f8f4eb; text-decoration:underline }
.atlas-index b { color:#b63c24; font-variant-numeric:tabular-nums }
@container (max-width: 490px) {
  .atlas-body { grid-template-columns:minmax(0,1fr); gap:4px }
  .atlas-body svg { height:auto }
  .atlas-index { max-height:140px }
}
`;
