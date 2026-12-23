"use client";

import React, { useRef, useState } from "react";
import { NoteReader } from "./NoteReader";
import { timedLines, appendNote, noteLinks } from "./noteSources";
import { sharePlaceHints, notePlaces, noteRequest, validDuration } from "./NoteImportModel";

type Props = { onInsert: (text: string) => void; disabled: boolean };
type Candidate = { name: string; selected: boolean };

export type NoteInbox = { receive: (text: string) => boolean };
export const NoteImport = React.forwardRef<NoteInbox, Props>(function NoteImport({ onInsert, disabled }, ref) {
  const toggle = useRef<HTMLButtonElement>(null);
  const [open, setOpen] = useState(false);
  const [notice, setNotice] = useState("");
  const [reading, setReading] = useState(false);
  const [lastSource, setLastSource] = useState("");
  const [source, setSource] = useState("");
  React.useEffect(() => {
    const url = new URL(window.location.href);
    if (url.searchParams.get("notes") !== "1") return;
    setOpen(true);
    if (url.searchParams.get("incoming") !== "1") return;
    url.searchParams.delete("incoming");
    window.history.replaceState(window.history.state, "", url);
    try {
      const incoming = sessionStorage.getItem("trip:incoming-note");
      sessionStorage.removeItem("trip:incoming-note");
      if (incoming && incoming.length <= 12000) setSource(incoming);
      else setNotice("未收到可用的分享文字，请直接粘贴。");
    } catch {
      setNotice("浏览器无法接收分享，请直接粘贴。");
    }
  }, []);
  const [city, setCity] = useState("");
  const [days, setDays] = useState("");
  const [edits, setEdits] = useState(new Map<string, Candidate>());
  React.useImperativeHandle(ref, () => ({
    receive(text) {
      if (disabled || !noteLinks(text).length) return false;
      const merged = appendNote(source, text);
      setOpen(true);
      if (reading || merged.length > 12000) {
        setNotice(reading ? "正在读取，请稍后再粘贴。" : "笔记合计超过 12000 字，请分批粘贴。");
      } else {
        setSource(merged);
        setNotice("");
      }
      toggle.current?.focus();
      return true;
    }
  }), [source, reading, disabled]);
  const times = timedLines(source);
  const stops = notePlaces(source);
  const hints = sharePlaceHints(source, stops);
  const candidates = [...stops, ...hints].map(key => {
    const hint = hints.includes(key);
    return { key, hint, ...(edits.get(key) ?? { name: key, selected: !hint }) };
  });
  const request = noteRequest(city, days, candidates.filter((item) => item.selected).map((item) => item.name));

  function insert() {
    if (!request || disabled) return;
    setLastSource(source);
    setSource("");
    setEdits(new Map());
    setDays("");
    setCity("");
    setNotice("");
    setOpen(false);
    toggle.current?.focus();
    onInsert(request);
  }

  return <div className="tc-note">
    <NoteStyles />
    <button ref={toggle} type="button" disabled={disabled || reading} aria-expanded={open} onClick={() => setOpen(!open)}>
      <span aria-hidden="true">{open ? "−" : "＋"}</span> 小红书笔记导入
    </button>
    {!open && lastSource && <details style={{ marginBlock: 8, overflowWrap: "anywhere" }}>
      <summary style={{ cursor: "pointer" }}>核对上次导入原文</summary>
      <p style={{ whiteSpace: "pre-wrap" }}>{lastSource}</p>
    </details>}
    {open && <fieldset disabled={disabled || reading} onKeyDown={(event) => {
      if (event.key === "Enter" && event.target instanceof HTMLInputElement && !event.nativeEvent.isComposing) event.preventDefault();
    }}>
      {notice && <span role="alert">{notice}</span>}
      <NoteReader source={source} update={value => { setNotice(""); setSource(value); }} busy={reading} setBusy={setReading} />
      {times.length > 0 && <div className="note-times"><strong>笔记里的时间 · 仅供参考</strong>
        {times.map(line => <div key={line}>{line}</div>)}
        <small>如有确定的预约，写入后请在旅行需求中补充日期和时间。</small>
      </div>}
      <div role="status">{noteLinks(source).length && candidates.length
        ? "根据上方笔记内容提取，未核验全文。请勾选想去的地点。"
        : candidateHint(source, candidates.length)}</div>
      {candidates.length > 0 && <>
        <div className="tc-note-places">
          {candidates.map(({ key, name, selected, hint }) => <div key={key}>
            {hint && <small>背景提及</small>}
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
});

function candidateHint(source: string, count: number) {
  if (count) return `找到 ${count} 个候选地点，请核对名称并勾选想去的地点。`;
  if (/xhslink\.com|xiaohongshu\.com|https?:\/\//i.test(source)) return "若无法直接读取分享链接，粘贴带标题的分享文字，或输入「景点：地点名」。";
  return source.trim() ? "未识别到地点。可以补充一行「景点：洪崖洞、解放碑」。" : "可合并多篇笔记，重复地点只保留一次。";
}

function NoteStyles() {
  return <style>{`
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
    .tc-note .tc-note-places{grid-template-columns:repeat(auto-fit,minmax(min(100%,210px),1fr));max-height:210px;overflow:auto;padding:3px}
    .tc-note-places small{white-space:nowrap;color:#704331}
    .tc-note-places>div{display:flex;align-items:center;gap:6px}
    .tc-note input[type=checkbox]{accent-color:var(--moss);width:18px;height:18px;flex:none}
    .tc-note .note-original{border-left:3px solid var(--moss);padding-left:10px}
    .tc-note .note-original div{display:flex;align-items:center;gap:8px 16px;flex-wrap:wrap}
    .tc-note .note-original a{font-weight:700;color:var(--moss);padding:10px 0;text-underline-offset:4px}
    .tc-note .note-original small{display:block;margin-top:6px;font-size:12px}
    .tc-note .note-tools{display:flex;gap:10px;flex-wrap:wrap}
    .tc-note .note-tools button{color:var(--ink);background:transparent;border:1px solid #9a9b95;padding:8px 12px}
    .tc-note .note-times{border-left:3px solid #b63c24;padding-left:10px}
    .tc-note [role=alert]{color:#9c291a}
    .tc-note fieldset button{justify-self:start;background:var(--ink);color:var(--paper-light);padding:10px 14px}
  `}</style>;
}
