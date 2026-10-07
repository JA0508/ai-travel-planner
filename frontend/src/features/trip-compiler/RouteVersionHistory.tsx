"use client";

import React, { useEffect, useId, useState } from "react";
import { getTripJson } from "@/components/trip/tripApiClient";
import { TRIP_API_ENDPOINTS } from "@/components/trip/tripRuntimeConfig";
import { describeTripRevisionSource, type TripRevisionMetadata } from "@/features/trip-workspace/tripPersistence";
import { buildRevisionRouteOutline, type RevisionRouteOutlineSnapshot } from "@/features/trip-workspace/revisionRouteOutline";

type Props = { tripId: string; currentRevisionId: string };
type ReadState<T> = { status: "loading" } | { status: "error" } | { status: "ready"; data: T };

// Each mounted reader owns one URL. Closing/changing the selection aborts its read.
function useHistoryRead<T>(url: string) {
  const [state, setState] = useState<ReadState<T>>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    void getTripJson<T>(url, "暂时无法读取版本记录。", undefined, { signal: controller.signal })
      .then((result) => {
        if (!controller.signal.aborted) setState(result.ok ? { status: "ready", data: result.data } : { status: "error" });
      });
    return () => controller.abort();
  }, [url, attempt]);
  return { state, retry: () => { setState({ status: "loading" }); setAttempt((value) => value + 1); } };
}

export function RouteVersionHistory(props: Props) {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  return <div className="route-history">
    <button type="button" aria-expanded={open} aria-controls={open ? panelId : undefined} onClick={() => setOpen(!open)}>版本记录</button>
    {open ? <section id={panelId} aria-label="路线版本记录">
      <h2>路线版本记录</h2>
      <p>这里只查看已保存的快照，不会改变当前路线。恢复历史版本暂未接入此工作台。</p>
      <HistoryList key={`${props.tripId}:${props.currentRevisionId}`} {...props} />
    </section> : null}
    <style>{`.route-history{margin-bottom:20px;color:var(--ink);overflow-wrap:anywhere}.route-history section{padding:16px 0;border-bottom:1px solid var(--line)}.route-history p{color:var(--muted);font-size:14px}.route-history ul{list-style:none;padding:0}.route-history li{padding:12px 0;border-top:1px solid var(--line)}.route-history button{min-height:44px;padding:8px 12px;border:1px solid var(--line);background:var(--paper-light);color:var(--ink);font:inherit;cursor:pointer}.route-history button:focus-visible{outline:3px solid var(--sunset);outline-offset:3px}.route-history h3{font-size:20px}.route-history li>strong{display:block;margin-bottom:8px}`}</style>
  </div>;
}

function HistoryList({ tripId, currentRevisionId }: Props) {
  const { state, retry } = useHistoryRead<{ revisions: TripRevisionMetadata[] }>(TRIP_API_ENDPOINTS.listTripRevisions(tripId));
  const [selected, setSelected] = useState<TripRevisionMetadata | null>(null);
  if (state.status === "loading") return <p role="status">正在读取版本记录…</p>;
  if (state.status === "error") return <ReadError retry={retry} />;
  if (!state.data.revisions.length) return <p>暂无可查看的已保存版本。</p>;
  return <ul>{state.data.revisions.map((revision) => <li key={revision.id}>
    <strong>版本 {revision.revision_number} · {describeTripRevisionSource(revision.source_type)}{revision.id === currentRevisionId ? " · 当前版本" : ""}</strong>
    <button type="button" aria-expanded={selected?.id === revision.id} onClick={() => setSelected(selected?.id === revision.id ? null : revision)}>查看当时路线</button>
    {selected?.id === revision.id ? <HistorySnapshot key={revision.id} tripId={tripId} revision={revision} /> : null}
  </li>)}</ul>;
}

function HistorySnapshot({ tripId, revision }: { tripId: string; revision: TripRevisionMetadata }) {
  const { state, retry } = useHistoryRead<{ itinerary: RevisionRouteOutlineSnapshot }>(TRIP_API_ENDPOINTS.getTripRevision(tripId, revision.id));
  if (state.status === "loading") return <p role="status">正在读取当时路线…</p>;
  if (state.status === "error") return <ReadError retry={retry} />;
  const outline = buildRevisionRouteOutline(state.data.itinerary);
  return <section aria-label={`版本 ${revision.revision_number} 的当时路线`} aria-live="polite">
    <h3>版本 {revision.revision_number} 的当时路线（只读）</h3>
    <p>这是保存当时的路线快照；出行前仍需核实实时路线与预约状态。</p>
    <p>{outline.tripDays} 天 · {outline.stopCount} 项安排</p>
    {outline.days.map((day) => <p key={day.day}>第 {day.day} 天：{day.stopNames.join(" → ") || "暂无安排"}</p>)}
  </section>;
}

function ReadError({ retry }: { retry: () => void }) {
  return <div><p role="alert">暂时无法读取版本记录，当前路线没有变化。</p><button type="button" onClick={retry}>重试读取</button></div>;
}
