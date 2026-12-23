import React from "react";
export type WorkspaceView = "schedule" | "map";
export function WorkspaceViewSwitch({ view, onChange }: { view: WorkspaceView; onChange: (view: WorkspaceView) => void }) {
  return <nav className="roadbook-view-switch" aria-label="切换工作区视图">
    <button type="button" aria-pressed={view === "schedule"} onClick={() => onChange("schedule")}>日程</button>
    <button type="button" aria-pressed={view === "map"} onClick={() => onChange("map")}>地图与地点</button>
  </nav>;
}
