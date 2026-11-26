import React from "react";
import type { SavedTransferCheck } from "./routePreviewModel";

/** Saved provider snapshots never imply that today's traffic was checked. */
export function TransferEvidencePanel({ checks, day }: {
  checks?: SavedTransferCheck[];
  day: number;
}) {
  const selected = checks?.filter((check) => check.boundary.day === day) ?? [];
  if (!selected.length) return null;
  return <section className="roadbook__entry-guide" aria-label="接驳证据">
    <p>TRANSFER / EVIDENCE</p>
    <div>
      <h3>接驳时间凭据</h3>
      {selected.map((check, index) => <article key={`${check.role}-${index}`}>
        <strong>{check.role === "departure" ? "离开" : "抵达"} · {check.boundary.place.canonical_name}</strong>
        <p>用户时间边界 {check.boundary.local_time}
          {check.boundary.arrive_by_time ? ` · 要求最晚到达 ${check.boundary.arrive_by_time}` : " · 未提供最晚到达时间"}</p>
        <p>高德驾车历史参考 · {Number.isFinite(check.duration_seconds) && check.duration_seconds >= 0
          ? `${Math.ceil(check.duration_seconds / 60)} 分钟` : "时长待核验"}</p>
        <p>观测时间：<time dateTime={check.observed_at}>{check.observed_at}</time></p>
      </article>)}
      <p>当前交通未复核；历史时长不代表实时通行保证，请在出发前核验。</p>
    </div>
  </section>;
}
