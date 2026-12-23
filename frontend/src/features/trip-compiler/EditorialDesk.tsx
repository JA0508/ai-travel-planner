import React from "react";
import { NoteImport, type NoteInbox } from "./NoteImport";

export function Imprint() {
  return <span className="desk-imprint" style={{display:"inline-flex",alignItems:"center",gap:10,fontFamily:"Songti SC, STSong, serif",fontWeight:900}}>
    <svg viewBox="0 0 44 40" width="44" height="40" fill="none" aria-hidden="true">
      <path d="M2 10 15 4l14 6 13-6v26l-13 6-14-6-13 6Z" fill="#b63c24"/>
      <path d="M15 5v25m14-20v25M6 26l8-11 13 11 10-13" stroke="#faf7ef" strokeWidth="1.8"/>
      <circle cx="36" cy="14" r="3" fill="#faf7ef"/>
    </svg>旅程编辑部
  </span>;
}

type Props = {
  text:string; busy:boolean; onText:(value:string)=>void; onSubmit:(event:React.FormEvent)=>void;
  examples:readonly (readonly [string,string])[]; photo:string;
};
export function EditorialDesk({text,busy,onText,onSubmit,examples,photo}:Props) {
  const inbox = React.useRef<NoteInbox>(null);
  function insert(request:string) {
    onText([request,text.trim()].filter(Boolean).join("\n"));
    document.getElementById("trip-compiler-input")?.focus();
  }
  return <main className="trip-desk" data-visual-shell="road-movie-v0">
    <header><Imprint/><span>旅行手帖　/　01</span></header>
    <div className="desk-spread">
      <section className="desk-writing">
        <h1>收藏了，就出发。</h1>
        <p>直接粘贴朋友发来的小红书分享，挑出想去的地方。</p>
        <NoteImport ref={inbox} disabled={busy} onInsert={insert} />
        <form onSubmit={onSubmit}>
          <label htmlFor="trip-compiler-input">这一趟，你已经知道些什么？</label>
          <textarea id="trip-compiler-input" onPaste={event => {
            if (inbox.current?.receive(event.clipboardData.getData("text/plain"))) event.preventDefault();
          }} value={text} onChange={e=>onText(e.target.value)} rows={4} disabled={busy} placeholder={examples[0][1]} />
          <div className="desk-bottom"><span>先核对地点，再选路线</span>
            <button type="submit" disabled={busy || !text.trim()}>{busy ? "正在整理" : "开始编排行程"} <span aria-hidden="true">↗</span></button>
          </div>
        </form>
        {!text && <div className="desk-examples" aria-label="旅行灵感示例">试试
          {examples.map(([label,value]) => <button type="button" key={label} disabled={busy} onClick={()=>onText(value)}>{label}</button>)}
        </div>}
      </section>
      <figure>
        <img src={photo} alt="雨后上海街头的咖啡馆与自行车" />
        <figcaption><b>上海 · 雨后</b><span>SHANGHAI　/　01</span></figcaption>
      </figure>
    </div>
    <DeskStyle/>
  </main>;
}

function DeskStyle(){
  return <style>{`
  .trip-desk{--ink:#172f42;--paper:#f1eee5;--paper-light:#fffef9;--line:#c9c7be;--moss:#2c6357;--lake:#486276;--red:#b63c24;background:#faf7ef;color:var(--ink);min-height:100svh;padding:0 clamp(22px,5.5vw,106px) 36px;font-family:"PingFang SC","Microsoft YaHei",sans-serif}
  .trip-desk *{box-sizing:border-box}
  .trip-desk>header,.desk-bottom,.trip-desk figcaption,.desk-imprint,.desk-examples{display:flex;align-items:center;justify-content:space-between}
  .trip-desk>header,.desk-spread{max-width:1400px;margin:auto}
  .trip-desk>header{padding:24px 0 19px;border-bottom:2px solid var(--ink);font-size:13px;letter-spacing:.09em}
  .desk-imprint{display:inline-flex;align-items:center;gap:12px;font:900 24px/1.2 "Songti SC","STSong",serif;letter-spacing:.08em}
  .desk-spread{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,.9fr);gap:6vw;padding-top:32px}
  .desk-writing{align-self:center;min-width:0;padding-block:28px}
  .desk-writing h1{font:900 clamp(40px,4.9vw,82px)/1.25 "Songti SC",STSong,serif;letter-spacing:-.05em;margin:0}
  .desk-writing>p{font-size:16px;line-height:1.8;margin:12px 0 26px;color:#4e5d63}
  .trip-desk figure{margin:0;align-self:start;position:sticky;top:22px}
  .trip-desk figure img{display:block;width:100%;height:clamp(480px,calc(100svh - 210px),860px);object-fit:cover;object-position:48% 55%}
  .trip-desk figcaption{font:12px Georgia,serif;letter-spacing:.12em;padding:14px 0;border-bottom:1px solid var(--ink)}
  .trip-desk figcaption b{font:600 14px "Songti SC",serif}
  .trip-desk button{font:inherit;cursor:pointer}
  .trip-desk button:disabled{cursor:default}
  .trip-desk :focus-visible{outline:3px solid #327581;outline-offset:3px}
  .trip-desk .tc-note>button[aria-expanded]{display:flex;align-items:center;gap:10px;color:var(--red);border:1px solid var(--red);border-radius:0;padding:11px 16px;background:transparent;font-size:15px}
  .trip-desk .tc-note>button[aria-expanded] span{color:inherit}
  .trip-desk .tc-note>button[aria-expanded]:hover{background:#f9e6dc;text-decoration:none}
  .trip-desk form{margin-top:24px;background:var(--paper-light);border:1px solid #b5b8b3;padding:20px}
  .trip-desk form label{font-size:15px;font-weight:700}
  .trip-desk form textarea{display:block;width:100%;resize:vertical;min-height:120px;padding:0;margin:16px 0;background:none;border:0;color:inherit;font-family:inherit;font-size:16px;line-height:1.8}
  .trip-desk textarea::placeholder{color:#72787a}
  .desk-bottom{padding-top:14px;border-top:1px solid var(--line);gap:8px;font-size:12px;color:#52616a}
  .desk-bottom button{display:flex;gap:20px;align-items:center;border:none;padding:12px 16px;background:var(--red);color:white;font-size:15px;font-weight:600;white-space:nowrap}
  .desk-bottom button:disabled{background:#506270}
  .desk-bottom button:hover:enabled{background:#93290f}
  .desk-examples{justify-content:flex-start;flex-wrap:wrap;gap:6px 16px;margin-top:16px;color:#65717a;font-size:13px}
  .desk-examples button{color:var(--ink);padding:7px 0;background:none;border:none;text-decoration:underline;text-underline-offset:4px}
  @media(max-width:820px){
    .trip-desk{padding:0 18px 32px}
    .trip-desk>header{padding:14px 0;font-size:10px}
    .desk-imprint{font-size:20px;gap:8px}.desk-imprint svg{width:34px;height:32px}
    .desk-spread{display:flex;flex-direction:column;padding-top:16px;gap:20px}
    .trip-desk figure{order:-1;position:relative;top:auto;width:100%}
    .trip-desk figure img{height:clamp(115px,19svh,215px);object-position:50% 62%}
    .trip-desk figcaption{position:absolute;bottom:0;right:0;background:#faf7ef;padding:6px 9px;border:0}
    .trip-desk figcaption span{display:none}.trip-desk figcaption b{font-size:12px}
    .desk-writing{width:100%;padding:0}
    .desk-writing h1{font-size:clamp(32px,10vw,48px)}
    .desk-writing>p{font-size:14px;line-height:1.6;margin:7px 0 15px}
    .trip-desk form{margin-top:16px;padding:14px}
    .trip-desk form textarea{margin:10px 0;min-height:100px;line-height:1.6}
    .desk-bottom button{gap:6px;padding:12px;font-size:14px}
    .desk-examples{gap:4px 10px;font-size:12px}
    .trip-desk:has(fieldset) figure{display:none}
  }
  `}</style>
}
