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
    <dl>{boundaries.map(({ label, value }) => <div key={label}>
      <dt>{label}</dt>
      <dd>{value ? <>
        <strong>{value.local_datetime.replace("T", " ").slice(0, 16)}</strong>
        <span>{value.location_text || "地点尚未识别"} · {value.timezone === "unknown" ? "时区待确认" : value.timezone}</span>
      </> : <span>尚未识别，不代表没有限制</span>}</dd>
    </div>)}</dl>
    {contract.availability_windows?.length ? <div className="tc-boundary-windows">
      <h3>已识别的可用时段</h3>
      <ul>{contract.availability_windows.map((window, index) => <li key={`${window.date}:${index}`}>
        {window.date} · {window.start_time} — {window.end_time}{window.crosses_midnight ? "（跨午夜）" : ""}
      </li>)}</ul>
    </div> : null}
    <p className="tc-boundary-warning">当前生成器尚未应用到路线：到达、离开及可用时段。生成后仍需核对；请勿据此判断能否赶上交通或预约。</p>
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
      .tc-boundary-windows h3 { font-size: 16px; }
      @media (max-width: 600px) { .tc-boundaries dl { grid-template-columns: 1fr; } }
    `}</style>
  </section>;
}
