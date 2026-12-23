"use client";

import React, { useState } from "react";
import { postTripJson } from "@/components/trip/tripApiClient";
import { TRIP_API_ENDPOINTS } from "@/components/trip/tripRuntimeConfig";
import { editUrl } from "./editInvitation";

type Invite = { token: string; expires_at: string };
type Action = "rotate" | "revoke";

export function ShareRoadbook({ tripId, editor, initialActive }: { tripId: string; editor: boolean; initialActive?: boolean }) {
  const [active, setActive] = useState(initialActive ?? false);
  const [open, setOpen] = useState(false);
  const [confirm, setConfirm] = useState<Action | null>(null);
  const [busy, setBusy] = useState(false);
  const [invite, setInvite] = useState<Invite | null>(null);
  const [message, setMessage] = useState("");
  const link = invite ? editUrl(window.location.origin, tripId, invite.token) : "";
  const endpoint = TRIP_API_ENDPOINTS.getTrip(tripId) + "/edit-invite";

  async function change(action: Action) {
    setBusy(true);
    setMessage("");
    if (action === "rotate") {
      const result = await postTripJson<Invite>(endpoint, {}, "暂时无法生成链接。");
      if (result.ok) { setActive(true); setInvite(result.data); }
      else setMessage(result.message);
    } else {
      const result = await postTripJson(endpoint + "/revoke", {}, "暂时无法停止共享。");
      if (result.ok) { setActive(false); setInvite(null); }
      setMessage(result.ok ? "已停止共享" : result.message);
    }
    setConfirm(null);
    setBusy(false);
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(link);
      setMessage("链接已复制，可粘贴给微信好友。");
    } catch {
      setMessage("请长按或选中上方链接，手动复制。");
    }
  }

  if (editor) return <div className="tc-editor"><strong>同行编辑中</strong> · 刷新查看最新安排</div>;
  return <div className="tc-share">
    <button type="button" aria-expanded={open} disabled={busy}
      onClick={() => { setOpen(!open); setConfirm(null); setMessage(""); }}>邀请同行人</button>
    {open && <section aria-label="共享行程">
      <h2>一起改这份行程</h2>
      <p>持链接的人可以查看路线和历史版本、修改安排。只发给信任的朋友。刷新页面可查看对方保存的更新。</p>
      {invite && <><label>同行编辑链接<input readOnly value={link} onFocus={e => e.target.select()} /></label>
        <p>有效至 {new Date(invite.expires_at).toLocaleString("zh-CN")}</p></>}
      {confirm ? <>
        <p>原链接和已加入的同行人都会失去访问权限，已保存的修改会保留。</p>
        <button disabled={busy} onClick={() => void change(confirm)}>{confirm === "rotate" ? "确认重新生成" : "确认停止共享"}</button>
        <button disabled={busy} onClick={() => setConfirm(null)}>取消</button>
      </> : <>
        {invite && <button onClick={() => void copy()}>复制链接</button>}
        <button disabled={busy} onClick={() => active ? setConfirm("rotate") : void change("rotate")}>{active ? "重新生成" : "生成编辑链接"}</button>
        {active && <button disabled={busy} onClick={() => setConfirm("revoke")}>停止共享</button>}
        {!invite && <p>链接有效期 7 天。生成新链接会让旧链接和已加入的同行人失效。</p>}
      </>}
      <div role="status">{busy ? "正在处理…" : message}</div>
    </section>}
    <style>{`.tc-share{margin-bottom:14px}.tc-share button{cursor:pointer;min-height:42px;border:1px solid #b5b9af;border-radius:8px;padding:9px 15px;margin:0 8px 6px 0;background:#fffdf8;color:#263c36;font-weight:600}.tc-share button:first-of-type{background:#234e44;color:white}.tc-share section{padding:16px 0;max-width:620px;line-height:1.6}.tc-share p{font-size:14px;color:#505a54;margin:10px 0}.tc-share input{display:block;padding:12px;width:100%;box-sizing:border-box;font:inherit;border:1px solid #999;border-radius:6px}`}</style>
  </div>;
}
