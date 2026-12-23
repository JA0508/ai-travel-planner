"use client";

import React, { useRef, useState } from "react";
import { getTripApiBaseUrl } from "@/components/trip/tripRuntimeConfig";
import { appendNote, noteLinks } from "./noteSources";

export function NoteReader({source, update, busy, setBusy}: {
  source: string; update: (text: string) => void; busy: boolean; setBusy: (value: boolean) => void;
}) {
  const file = useRef<HTMLInputElement>(null);
  const [error, setError] = useState("");
  const [done, setDone] = useState<string[]>([]);
  const links = noteLinks(source).filter(link => !done.includes(link));
  async function read(image?: File) {
    if (busy) return;
    if (image && (!["image/png", "image/jpeg"].includes(image.type) || image.size > 8 * 1024 * 1024)) {
      setError("请选择 8 MB 以内的 PNG 或 JPG 截图。");
      return;
    }
    setError("");
    setBusy(true);
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 45000);
    try {
      const form = new FormData();
      if (image) form.append("file", image, "note");
      const response = await fetch(getTripApiBaseUrl() + (image ? "/imports/note-ocr" : "/imports/public-note"), {
        method: "POST", credentials: "include", signal: controller.signal,
        ...(image ? {body: form} : {headers: {"Content-Type":"application/json"}, body: JSON.stringify({url:links[0]})}),
      });
      if (!response.ok) {
        if (!image && response.status === 422) {
          const failure = await response.json().catch(() => null);
          if (failure?.detail === "public_note_policy_unavailable") {
            setError("未能确认网站的访问规则，未读取笔记。可继续使用标题中的地点，或补充正文、截图。");
            return;
          }
        }
        setError(response.status === 429 ? "读取太频繁，请稍后重试。"
          : response.status === 503 ? "当前服务暂不支持这种读取方式，请粘贴正文。"
          : [408,504].includes(response.status) ? "读取超时，请重试。"
          : image
          ? "没能识别截图，请换一张清晰的图片或粘贴正文。"
          : "未能读取公开摘要。请粘贴正文或上传截图。");
        return;
      }
      const data = await response.json();
      if (typeof data?.text !== "string" || !data.text.trim()) {
        setError("没有读到可用文字，请粘贴正文。");
        return;
      }
      const next = appendNote(source, data.text);
      if (next.length > 12000) return setError("合并后超过 12000 字，请精简原文再试。");
      update(next);
      if (!image) setDone(previous => [...previous, links[0]]);
    } catch {
      setError("连接失败或读取超时，请原地重试。");
    } finally {
      window.clearTimeout(timer);
      setBusy(false);
    }
  }
  return <>
    <label>笔记内容
      <textarea rows={4} maxLength={12000} placeholder={"粘贴小红书分享链接、攻略正文或截图\n多篇笔记可以分行粘贴"} value={source}
        onPaste={event => {
          const picture = event.clipboardData.files[0];
          if (picture) { event.preventDefault(); void read(picture); }
        }}
        onChange={event => { update(event.target.value); setError(""); }} />
    </label>
    <div className="note-tools">
      <input ref={file} type="file" hidden accept="image/png,image/jpeg" onChange={e => {
        const image = e.target.files?.[0];
        e.target.value = "";
        if (image) void read(image);
      }}/>
      <button type="button" onClick={() => file.current?.click()}>＋ 上传截图</button>
      {links.length > 0 && <button type="button" onClick={() => void read()}>读取公开笔记{links.length > 1 && " · 剩余 " + links.length + " 篇"}</button>}
    </div>
    <small>截图会发至本站识别，请先裁掉聊天头像、订单号等隐私信息。</small>
    {busy && <span role="status">正在读取，请稍候…</span>}
    {error && <span role="alert">{error}</span>}
  </>;
}
