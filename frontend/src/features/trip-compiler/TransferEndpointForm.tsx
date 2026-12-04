"use client";

import React, { useRef, useState, type FormEvent } from "react";
import { postTripJson } from "@/components/trip/tripApiClient";
import { TRIP_API_ENDPOINTS } from "@/components/trip/tripRuntimeConfig";

import { transferEndpointError } from "./transferEndpointValidation";

type Props = { tripId: string; revisionId: string; draftVersion: number; role: "arrival" | "departure"; disabled?: boolean; savedQuery?: string | null; savedTime?: string | null };

export function TransferEndpointForm({ tripId, revisionId, draftVersion, role, disabled, savedQuery, savedTime }: Props) {
  const [query, setQuery] = useState(savedQuery ?? "");
  const [time, setTime] = useState(savedTime?.slice(0, 5) ?? "");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const attempt = useRef<{ key: string; query: string; time: string } | null>(null);
  const running = useRef(false);
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (running.current || disabled) return;
    const current = attempt.current ?? { key: `transfer-endpoint:${crypto.randomUUID()}`, query: query.trim(), time };
    const validationError = transferEndpointError(current.query, current.time);
    if (validationError) { setError(validationError); return; }
    attempt.current = current;
    running.current = true;
    setPending(true);
    setError(null);
    const result = await postTripJson(TRIP_API_ENDPOINTS.editPrePlanIntent(tripId), {
      base_intent_revision_id: revisionId, base_draft_version: draftVersion,
      operations: [{ operation: "set_transfer_endpoint", role, query: current.query, local_time: current.time }],
    }, "暂时无法保存接驳端点。", "连接中断，请重试原请求。", { headers: { "X-Idempotency-Key": current.key } });
    if (result.ok) { window.location.reload(); return; }
    setError(result.message);
    if (result.responseStatus && result.responseStatus < 500) attempt.current = null;
    running.current = false;
    setPending(false);
  }
  return <form onSubmit={submit} className="tc-ticket-section">
    <h3>{role === "arrival" ? "到达后接驳终点" : "离开前接驳起点"}（非景点）</h3>
    <p>填写酒店或其他接驳端点，保存后确认具体地点。</p>
    <fieldset disabled={disabled || pending || Boolean(attempt.current)}>
      <label>地点<input required maxLength={160} value={query} onChange={(event) => setQuery(event.target.value)} /></label>
      <label>{role === "arrival" ? "最晚到达接驳终点时间（当地时间）" : "最早可从接驳起点出发时间（当地时间）"}<input required type="time" value={time} onChange={(event) => setTime(event.target.value)} /></label>
    </fieldset>
    {error ? <p role="alert">{error}</p> : null}
    <button type="submit" disabled={disabled || pending}>{pending ? "正在保存…" : attempt.current ? "重试保存" : "保存接驳端点"}</button>
  </form>;
}
