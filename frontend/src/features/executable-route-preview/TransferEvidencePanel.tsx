import React from "react";
import type { SavedTransferCheck } from "./routePreviewModel";

function observationLabel(value: string): string | null {
  if (!/(Z|[+-]\d{2}:\d{2})$/.test(value)) return null;
  const date = new Date(value);
  if (!Number.isFinite(date.getTime())) return null;
  return new Intl.DateTimeFormat("zh-CN", { timeZone: "Asia/Shanghai", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" }).format(date);
}

const clock = (value: string) => /^\d{2}:\d{2}(?::00)?$/.test(value) ? value.slice(0, 5) : value;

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
      {selected.map((check, index) => <article key={`${check.role}-${index}`} style={{ paddingBlock: 16, borderTop: "1px solid currentColor" }}>
        <strong>{check.role === "departure" ? "离开" : "抵达"} · {check.boundary.place.canonical_name}</strong>
        <dl>
          <dt>{check.role === "departure" ? "离开时间" : "抵达时间"}</dt><dd>{clock(check.boundary.local_time)}</dd>
          {check.role === "departure" ? <><dt>最晚到达截止</dt><dd>{check.boundary.arrive_by_time ? clock(check.boundary.arrive_by_time) : "未提供最晚到达时间"}</dd></> : null}
        </dl>
        <p>高德驾车历史参考 · {Number.isFinite(check.duration_seconds) && check.duration_seconds >= 0
          ? `${Math.ceil(check.duration_seconds / 60)} 分钟` : "时长待核验"}</p>
        <p>{observationLabel(check.observed_at) ? <>观测时间：<time dateTime={check.observed_at}>{observationLabel(check.observed_at)}</time>（北京时间）</> : "观测时间待核验"}</p>
      </article>)}
      <p>当前交通未复核；历史时长不代表实时通行保证，请在出发前核验。</p>
      <p>此处仅为驾车接驳依据，不包含值机、安检排队或公共交通班次。</p>
    </div>
  </section>;
}
