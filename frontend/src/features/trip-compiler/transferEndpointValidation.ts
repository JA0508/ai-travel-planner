/** Client feedback only; the server still owns authoritative validation. */
export function transferEndpointError(query: string, time: string): string | null {
  if (!query.trim()) return "请填写酒店或其他实际接驳地点，不能只输入空格。";
  if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(time)) return "请填写有效的当地时间（00:00–23:59）。";
  return null;
}
