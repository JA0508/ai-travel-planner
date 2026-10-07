"use client";

import React, { useEffect, useRef, useState } from "react";
import { getTripJson } from "@/components/trip/tripApiClient";
import { TRIP_API_ENDPOINTS } from "@/components/trip/tripRuntimeConfig";

type Option = { provider_place_id: string; canonical_name: string; address_summary?: string | null; category?: string | null };
type State = { status: "idle" | "loading" } | { status: "error"; message: string } | { status: "ready"; options: Option[] };

export function PlaceLookupRetry({ tripId, identityId, name, busy, onConfirm }: {
  tripId: string; identityId: string; name: string; busy: boolean; onConfirm: (option: Option) => void;
}) {
  const [state, setState] = useState<State>({ status: "idle" });
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => { request.current?.abort(); }, []);

  async function lookup() {
    if (busy || request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setState({ status: "loading" });
    const result = await getTripJson<{ options: Option[] }>(
      TRIP_API_ENDPOINTS.getPrePlanPlaceIdentitySuggestions(tripId, identityId, name),
      "暂时无法查询地点。", undefined, { signal: controller.signal },
    );
    if (controller.signal.aborted) return;
    request.current = null;
    setState(result.ok ? { status: "ready", options: result.data.options } : {
      status: "error",
      message: result.code === "place_identity_provider_unavailable"
        ? "地点服务暂时不可用，你的需求已保留。可以稍后原地重试。"
        : "暂时无法查询地点，你的需求已保留。请重试；无需重新填写整段需求。",
    });
  }

  return <div aria-label={`重新查找${name}`}>
    <p className="tc-warning">还没有可确认的地点候选，「{name}」已保留，尚未加入路线。</p>
    <button type="button" className="tc-link-button" disabled={busy || state.status === "loading"} onClick={() => void lookup()}>
      {state.status === "loading" ? "正在查找…" : "重新查找地点"}
    </button>
    {state.status === "error" ? <p role="alert">{state.message}</p> : null}
    {state.status === "ready" && !state.options.length ? <p role="status">这次查询仍未返回可确认的候选。可以稍后重试；如需修改名称，可返回重新描述。当前需求没有变化。</p> : null}
    {state.status === "ready" && state.options.length ? <div className="tc-place-options">
      <p role="status">找到 {state.options.length} 个提供商候选，请确认具体地点；查询本身不会改动路线。</p>
      {state.options.map((option) => <button type="button" key={option.provider_place_id} disabled={busy} onClick={() => onConfirm(option)}><span><strong>{option.canonical_name}</strong><small>{option.address_summary ?? option.category ?? "地点信息"}</small></span></button>)}
    </div> : null}
  </div>;
}
