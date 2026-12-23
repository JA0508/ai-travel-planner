import { noteLinks } from "./noteSources";

export function originalNotes(source: string): string[] {
  const links = noteLinks(source).flatMap(value => {
    if (value.length > 4096 || /[\\\x00-\x1f]/.test(value)) return [];
    const link = new URL(value.replace(/^http:/i, "https:"));
    const path = link.hostname.endsWith("xhslink.com")
      ? /^\/(?:[ao]\/)?[\w-]+\/?$/
      : /^\/(?:explore|discovery\/item)\/[\w-]+\/?$/;
    return path.test(link.pathname) ? [link.href] : [];
  });
  return [...new Set(links)];
}

export function mergeCopiedText(source: string, value: string) {
  if (!value.trim()) return { error: "没读到文字，请先复制笔记正文。" };
  if (value.length > 12000) return { error: "文字超过 12000 字，请只复制行程段落。" };
  const body = value.trim().replace(/\r\n?/g, "\n");
  const existing = source.trim().replace(/\r\n?/g, "\n");
  if (noteLinks(source).includes(body) || ("\n" + existing + "\n").includes("\n" + body + "\n")) {
    return { error: "这段文字已在笔记里，请复制其他段落。" };
  }
  const text = [source.trim(), body].filter(Boolean).join("\n");
  if (text.length > 12000) return { error: "合并后超过 12000 字，请精简原文再试。" };
  return { text };
}
