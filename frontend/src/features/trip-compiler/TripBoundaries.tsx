import React from "react";
import type { FormalTripIntentContract } from "../intent-confirmation/intentTypes";

export type BoundaryContract = Partial<Pick<FormalTripIntentContract,
  "arrival_boundary" | "departure_boundary" | "availability_windows"
>>;

/** Read-only projection of the saved intent, never evidence of planner enforcement. */
export function TripBoundaries({ contract }: { contract: BoundaryContract }) {
  const boundaries = [
    { label: "到达边界", value: contract.arrival_boundary },
    { label: "离开边界", value: contract.departure_boundary },
  ];
  return <section className="tc-boundaries" aria-labelledby="trip-boundaries-title">
    <p className="tc-eyebrow">YOUR TRAVEL BOUNDARIES</p>
    <h2 id="trip-boundaries-title">这趟旅行的边界</h2>
    <p>下面是这份草稿已识别的信息，不是路线的约束核验结果。</p>
    <p>机场接驳按驾车时长校验；这不代表公共交通班次、排队或值机时间已核验。</p>
    <dl>{boundaries.map(({ label, value }) => <div key={label}>
      <dt>{label}</dt>
      <dd>{value ? <>
        <strong>{value.local_datetime ? value.local_datetime.replace("T", " ").slice(0, 16) : value.day && value.local_time ? `第 ${value.day} 天 ${value.local_time.slice(0, 5)}` : "时间待确认"}</strong>
        {value.arrive_by_time ? <span>{value.arrive_by_time.slice(0, 5)} 前到达 · 接驳待核验</span> : null}
        <span>{value.location_text || "地点尚未识别"} · {value.timezone === "unknown" ? "时区待确认" : value.timezone}</span>
      </> : <span>尚未识别，不代表没有限制</span>}</dd>
    </div>)}</dl>
    {contract.availability_windows?.length ? <details className="tc-boundary-windows">
      <summary>已识别的可用时段 · {contract.availability_windows.length} 条，展开核对</summary>
      <ul>{contract.availability_windows.map((window, index) => <li key={`${window.date}:${index}`}>
        {window.date || (window.day ? `第 ${window.day} 天` : "日期待确认")} · {window.start_time ? `${window.start_time.replace(/:00$/, window.start_time.length > 5 ? "" : ":00")} 起` : ""}{window.start_time && window.end_time ? " — " : ""}{window.end_time ? `${window.end_time.replace(/:00$/, window.end_time.length > 5 ? "" : ":00")} 前` : ""}{window.crosses_midnight ? "（跨午夜）" : ""}
      </li>)}</ul>
    </details> : null}
    <p className="tc-boundary-warning">已识别的时间限制会用于限制活动排程；不代表机场接驳或交通班次已核验。生成后仍需核对，请勿仅据此判断能否赶上交通或预约。</p>
    <p>每天几点开始、步行上限和休息要求尚不能在这里逐项核对；未显示不代表已满足。</p>
    <style>{`
      .tc-boundaries { margin-bottom: 32px; padding: 24px 0; border-top: 1px solid var(--line); border-bottom: 1px solid var(--line); }
      .tc-boundaries h2 { margin: 8px 0 12px; font-size: 24px; }
      .tc-boundaries p { line-height: 1.65; text-wrap: pretty; }
      .tc-boundaries dl { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 20px; margin: 22px 0; }
      .tc-boundaries dt { font-size: 13px; margin-bottom: 8px; }
      .tc-boundaries dd { margin: 0; overflow-wrap: anywhere; }
      .tc-boundaries dd strong, .tc-boundaries dd span { display: block; }
      .tc-boundaries dd strong { font-size: 20px; margin-bottom: 6px; }
      .tc-boundary-warning { font-weight: 600; }
      .tc-boundary-windows summary { font-size: 16px; cursor: pointer; padding: 12px 0; min-height: 44px; }
      .tc-boundary-windows summary:focus-visible { outline: 2px solid currentColor; outline-offset: 4px; }
      @media (max-width: 600px) { .tc-boundaries dl { grid-template-columns: 1fr; } }
    `}</style>
  </section>;
}
