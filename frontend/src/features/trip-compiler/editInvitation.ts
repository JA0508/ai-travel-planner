export function editUrl(origin: string, tripId: string, token: string) {
  return origin + "/trip-compiler?trip=" + encodeURIComponent(tripId) + "#edit=" + token;
}

export function readInvitation(hash: string) {
  return /^#edit=([A-Za-z0-9_-]{43})$/.exec(hash)?.[1] ?? null;
}
