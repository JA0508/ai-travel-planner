const clock = /(?:[01]?\d|2[0-3])[:：][0-5]\d|(?:早上|上午|中午|下午|晚上)\s*[0-9一二三四五六七八九十两]{1,2}\s*点(?:半)?/;
const url = /https?:\/\/[^\s，。！、；【】「」<>“”]+/gi;

export function normalizeShareText(source: string) {
  return source.replace(/(https?)\\:\/\//gi, "$1://");
}

export function noteLinks(source: string) {
  const links = normalizeShareText(source).match(url) ?? [];
  return [...new Set(links.filter(value => /^https?:\/\/(?:www\.)?(?:xhslink|xiaohongshu)\.com\//i.test(value)))];
}

export function timedLines(source: string) {
  return [...new Set(normalizeShareText(source).replace(url, "").split(/[\n；;]/).map(line => line.trim())
    .filter(line => clock.test(line) && /[\u4e00-\u9fff]/.test(line)))];
}

export function withoutLeadingTime(line: string) {
  const match = line.match(clock);
  if (match?.index !== 0) return line;
  const rest = line.slice(match[0].length).trim().replace(/^[-–—~至]\s*/, "");
  const end = rest.match(clock);
  return (end?.index === 0 ? rest.slice(end[0].length) : rest).replace(/^[\s:：]+/, "");
}

export function appendNote(source: string, text: string) {
  return source.includes(text.trim()) ? source : [source.trim(), text.trim()].filter(Boolean).join("\n");
}
