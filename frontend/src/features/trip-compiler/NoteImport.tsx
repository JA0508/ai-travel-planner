"use client";

import React, { useRef, useState } from "react";
import { notePlaces, noteRequest, validDuration } from "./NoteImportModel";

type Props = { onInsert: (text: string) => void; disabled: boolean };
type Candidate = { name: string; selected: boolean };

export function NoteImport({ onInsert, disabled }: Props) {
  const toggle = useRef<HTMLButtonElement>(null);
  const [open, setOpen] = useState(false);
  const [source, setSource] = useState("");
  const [city, setCity] = useState("");
  const [days, setDays] = useState("");
  const [edits, setEdits] = useState(new Map<string, Candidate>());
  const candidates = notePlaces(source).map((key) => ({ key, ...(edits.get(key) ?? { name: key, selected: true }) }));
  const request = noteRequest(city, days, candidates.filter((item) => item.selected).map((item) => item.name));

  function insert() {
    if (!request || disabled) return;
    setOpen(false);
    toggle.current?.focus();
    onInsert(request);
  }

  return <div className="tc-note">
    <NoteStyles />
    <button ref={toggle} type="button" disabled={disabled} aria-expanded={open} onClick={() => setOpen(!open)}>
      <span aria-hidden="true">{open ? "−" : "＋"}</span> 小红书笔记导入
    </button>
    {open && <fieldset disabled={disabled} onKeyDown={(event) => {
      if (event.key === "Enter" && event.target instanceof HTMLInputElement && !event.nativeEvent.isComposing) event.preventDefault();
    }}>
      <label>笔记内容
        <textarea rows={3} maxLength={12000} placeholder={"粘贴微信分享的标题或正文，多篇请换行。\n例如，Day 1：洪崖洞 → 解放碑"}
          value={source} onChange={(event) => setSource(event.target.value)} />
      </label>
      <div role="status">{candidateHint(source, candidates.length)}</div>
      {candidates.length > 0 && <>
        <div className="tc-note-places">
          {candidates.map(({ key, name, selected }) => <div key={key}>
            <input type="checkbox" aria-label={`选取${key}`} checked={selected}
              onChange={() => setEdits(new Map(edits).set(key, { name, selected: !selected }))} />
            <input aria-label={`编辑${key}`} value={name} maxLength={60} disabled={!selected}
              onChange={(event) => setEdits(new Map(edits).set(key, { name: event.target.value, selected }))} />
          </div>)}
        </div>
        <div className="tc-note-trip">
          <label>目的地城市<input placeholder="选填" maxLength={40} value={city} onChange={(event) => setCity(event.target.value)} /></label>
          <label>旅行天数<input placeholder="选填" inputMode="numeric" maxLength={2} value={days} onChange={(event) => setDays(event.target.value)} /></label>
        </div>
        <div>{request || (!validDuration(days) ? "请输入 1 至 99 的整数天数。" : "请至少选择一个地点并填写名称。")}</div>
        <button type="button" disabled={!request} onClick={insert}>写入旅行需求</button>
      </>}
    </fieldset>}
  </div>;
}

function candidateHint(source: string, count: number) {
  if (count) return `找到 ${count} 个候选地点，请核对名称并勾选想去的地点。`;
  if (/xhslink\.com|xiaohongshu\.com|https?:\/\//i.test(source)) return "请粘贴笔记正文或标题，无法直接读取分享链接。";
  return source.trim() ? "未识别到地点。可以补充一行「景点：洪崖洞、解放碑」。" : "仅从粘贴的文字中提取候选地点，不读取链接。";
}

function NoteStyles() {
  return <style>{`
    .tc-page[data-visual-shell="road-movie-v0"].tc-input:has(.tc-note fieldset){grid-template-rows:minmax(100svh,auto)}
    .tc-note{min-width:0;width:min(100%,760px);font-size:14px;color:var(--ink)}
    .tc-note > button[aria-expanded]{background:var(--paper-light);padding:10px 14px;border-radius:4px}
    .tc-note > button[aria-expanded] span{color:#456859}
    .tc-note button{background:none;border:0;padding:6px 0;font:inherit;font-weight:700;color:var(--ink);cursor:pointer}
    .tc-note button span{color:var(--lake)}
    .tc-note button:hover:not(:disabled){text-decoration:underline;text-underline-offset:4px}
    .tc-note :disabled{opacity:.55;cursor:default}
    .tc-note fieldset{display:grid;gap:10px;min-width:0;margin:6px 0 0;border:0;padding:12px;background:var(--paper);font-size:13px;line-height:1.55;overflow-wrap:anywhere}
    .tc-note label{display:grid;gap:4px;min-width:0;font-weight:600}
    .tc-note input:not([type=checkbox]),.tc-note textarea{box-sizing:border-box;width:100%;min-width:0;border:1px solid var(--line);padding:7px;background:var(--paper-light);font:inherit;color:var(--ink);font-size:16px;font-weight:400}
    .tc-note :focus-visible{outline:2px solid #366656;outline-offset:1px}
    .tc-note-places,.tc-note-trip{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr));gap:8px}
    .tc-note-places{max-height:210px;overflow:auto;padding:3px}
    .tc-note-places>div{display:flex;align-items:center;gap:6px}
    .tc-note input[type=checkbox]{accent-color:var(--moss);width:18px;height:18px;flex:none}
    .tc-note fieldset button{justify-self:start;background:var(--ink);color:var(--paper-light);padding:10px 14px}
  `}</style>;
}
