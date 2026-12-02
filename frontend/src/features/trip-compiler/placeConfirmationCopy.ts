export function placeConfirmationHint(role: string): string {
  if (role === "arrival_endpoint") return "到达后接驳终点（非景点）· 请确认酒店或其他实际到达地点";
  if (role === "departure_endpoint") return "离开前接驳起点（非景点）· 请确认酒店或其他实际出发地点";
  if (role === "arrival" || role === "departure") return "到离开接驳地点（非景点）· 请确认具体机场或车站";
  return "你提到的地点 · 尚未作为路线地点保存";
}
