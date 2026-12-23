const maxCharacters = 12000;
// Percent-encoded UTF-8 can take nine bytes per BMP character.
const maxBytes = 128 * 1024;

function page(status: number, message: string, script = "") {
  const nonce = crypto.randomUUID();
  const policy = `default-src 'none'; script-src 'nonce-${nonce}'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'`;
  return new Response(`<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>分享至旅程编辑部</title>
<p id="status" role="status">${message}</p>
<a href="/trip-compiler?notes=1">打开笔记导入</a>
${script ? `<script nonce="${nonce}">${script}</script>` : ""}</html>`, {
    status,
    headers: {
      "Content-Type": "text/html; charset=utf-8",
      "Cache-Control": "no-store",
      "Content-Security-Policy": policy,
      "Referrer-Policy": "no-referrer",
      "X-Content-Type-Options": "nosniff",
    },
  });
}

async function readFields(request: Request) {
  const reader = request.body?.getReader();
  if (!reader) return new URLSearchParams();
  const decoder = new TextDecoder("utf-8", { fatal: true });
  let bytes = 0;
  let body = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) return new URLSearchParams(body + decoder.decode());
    bytes += value.byteLength;
    if (bytes > maxBytes) {
      await reader.cancel();
      return null;
    }
    body += decoder.decode(value, { stream: true });
  }
}

function validLink(value: string) {
  if (!/^https?:\/\//i.test(value) || /\s/.test(value) || !URL.canParse(value)) return false;
  const url = new URL(value);
  return !url.username && !url.password;
}

function handoff(note: string) {
  const literal = JSON.stringify(note).replaceAll("<", "\\u003c");
  return page(200, "正在打开笔记。若页面未跳转，请启用 JavaScript 或手动粘贴。", `
    try {
      sessionStorage.setItem("trip:incoming-note", ${literal});
      location.replace("/trip-compiler?notes=1&incoming=1");
    } catch {
      document.getElementById("status").textContent = "无法传递笔记，请打开笔记导入并手动粘贴。";
    }
  `);
}

export async function POST(request: Request) {
  const site = request.headers.get("sec-fetch-site");
  const origin = request.headers.get("origin");
  // Next may use an internal hostname for request.url.
  const host = request.headers.get("host");
  const sameHost = site === "same-origin" && host &&
    (origin === `https://${host}` || origin === `http://${host}`);
  // Native shares may have an opaque origin and no initiating web page.
  if ((site && site !== "none" && site !== "same-origin") ||
      (origin && !sameHost && origin !== new URL(request.url).origin && !(site === "none" && origin === "null"))) {
    return page(403, "请通过系统分享菜单打开笔记。");
  }
  if (request.headers.get("content-type")?.split(";")[0].trim().toLowerCase() !== "application/x-www-form-urlencoded") {
    return page(415, "仅支持分享文字和链接。");
  }
  const fields = await readFields(request).catch(() => undefined);
  if (!fields) return fields === null ? page(413, "分享内容过大，请分段粘贴。") : page(400, "无法读取分享内容。");
  const keys = ["title", "text", "url"];
  if ([...fields.keys()].some(key => !keys.includes(key)) || keys.some(key => fields.getAll(key).length > 1)) {
    return page(400, "分享格式有误，请手动粘贴。");
  }
  const [title, text, url] = keys.map(key => fields.get(key)?.trim() ?? "");
  if (url && !validLink(url)) return page(400, "请分享有效的网页链接。");
  const note = [...new Set([title, text, url].filter(Boolean))].join("\n");
  if (!note || note.includes("\0")) return page(400, "请分享笔记文字或链接。");
  if (note.length > maxCharacters) return page(413, "分享内容超过 12000 字符，请分段粘贴。");
  return handoff(note);
}
