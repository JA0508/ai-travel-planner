export type RoutePreviewBlock = "morning" | "afternoon" | "evening";

export type VerifiedPlaceReference = {
  stable_id: string;
  original_name: string;
  canonical_name: string;
  provider: "amap";
  provider_place_id: string;
  latitude: number;
  longitude: number;
  category?: string | null;
  source_fragment_ids?: string[];
};

export type MealAdjacentRouteEvidence = {
  from_name: string;
  to_name: string;
  from_place_id?: string | null;
  to_place_id?: string | null;
  distance_m: number;
  duration_s: number;
};

export type RoutePreviewItem = {
  stable_id?: string | null;
  name: string;
  type: "scenic" | "restaurant" | "hotel";
  city?: string | null;
  latitude?: number | null;
  longitude?: number | null;
  day?: number;
  start_time: string;
  end_time: string;
  duration_minutes?: number;
  is_fixed: boolean;
  source_type?: "user_seed" | "user_fixed" | "auto_seeded_poi" | "auto_seeded_meal" | "auto_filled";
  source_label?: string | null;
  source_reason?: string | null;
  candidate_id?: string | null;
  canonical_place_id?: string | null;
  verified_place?: VerifiedPlaceReference | null;
  placement_reason?: string | null;
  travel_from_name?: string | null;
  travel_distance_m?: number | null;
  travel_duration_s?: number | null;
  travel_data_status?: "confirmed" | "unavailable" | "estimated" | null;
  travel_provider?: string | null;
  poi_research?: {
    overview: string;
    access_tip: string;
    practical_tip: string;
    best_for: string;
    source: string;
  } | null;
  meal_role?: "lunch" | "dinner" | null;
  meal_route_evidence?: {
    inbound: MealAdjacentRouteEvidence;
    outbound: MealAdjacentRouteEvidence;
  } | null;
};

export type RoutePreviewDay = {
  day: number;
  blocks: Array<{
    block_type: RoutePreviewBlock;
    start_time: string;
    end_time: string;
    items: RoutePreviewItem[];
  }>;
};

export type RoutePreviewItinerary = {
  transfer_checks?: SavedTransferCheck[];
  trip_days: number;
  planning_anchor_source?: {
    source_type: string;
    source_name: string;
    latitude?: number | null;
    longitude?: number | null;
  };
  days: RoutePreviewDay[];
  planner_realism?: {
    status?: string | null;
    headline?: string | null;
    issues?: Array<{ title?: string | null; detail?: string | null; description?: string | null }> | null;
    daily_loads?: Array<{
      day: number;
      classification: DayLoad["pace"];
      activity_count: number;
      fixed_count: number;
      activity_minutes: number;
      travel_minutes: number;
      route_distance_m: number | null;
      reason_codes: string[];
      explanation: string;
    }> | null;
  } | null;
  meal_rhythm?: {
    policy_version: string;
    days: Array<{
      day: number;
      slots: Array<{
        role: "lunch" | "dinner";
        status: "covered" | "auto_completed" | "unresolved" | "not_applicable";
        window_start: string;
        window_end: string;
        scheduled_item_stable_id?: string | null;
        scheduled_item_name?: string | null;
        explanation: string;
      }>;
      field_notes: string[];
    }>;
  } | null;
};

export type DayLoad = {
  day: number;
  activityCount: number;
  fixedCount: number;
  activityMinutes: number;
  travelMinutes: number;
  routeDistanceMeters: number | null;
  pace: "relaxed" | "balanced" | "rushed" | "infeasible";
  paceLabel: "轻松" | "适中" | "偏赶" | "不可执行";
  explanation: string;
};

export function buildDayLoads(itinerary: RoutePreviewItinerary): DayLoad[] {
  return (itinerary.planner_realism?.daily_loads ?? []).map((load) => {
    const pace = load.classification;
    const paceLabels: Record<DayLoad["pace"], DayLoad["paceLabel"]> = {
      relaxed: "轻松",
      balanced: "适中",
      rushed: "偏赶",
      infeasible: "不可执行",
    };
    return {
      day: load.day,
      activityCount: load.activity_count,
      fixedCount: load.fixed_count,
      activityMinutes: load.activity_minutes,
      travelMinutes: load.travel_minutes,
      routeDistanceMeters: load.route_distance_m,
      pace,
      paceLabel: paceLabels[pace],
      explanation: load.explanation,
    };
  });
}

export function hasCompleteDayTravelEvidence(itinerary: RoutePreviewItinerary, day: number): boolean {
  const items = itinerary.days.find((entry) => entry.day === day)?.blocks.flatMap((block) => block.items) ?? [];
  return items.length > 0 && items.every((item) =>
    shouldDisplayTravelLeg(itinerary, item)
    && item.travel_data_status === "confirmed"
    && item.travel_duration_s != null
    && Number.isFinite(item.travel_duration_s)
    && item.travel_duration_s >= 0,
  );
}

export function buildUserFacingRisks(itinerary: RoutePreviewItinerary, loads: DayLoad[]): string[] {
  const risks = loads
    .filter((load) => load.pace === "rushed" || load.pace === "infeasible")
    .map((load) => `第 ${load.day} 天${load.paceLabel}：${load.explanation}`);
  if (itinerary.days.some((day) => day.blocks.some((block) => block.items.some(
    (item) => Boolean(item.travel_from_name) && !shouldDisplayTravelLeg(itinerary, item),
  )))) {
    risks.push("实际出发地点尚未确认：排程已预留移动时间，但不代表实际接驳已核验；请确认出发地点后再核验路程。");
  }
  for (const issue of itinerary.planner_realism?.issues ?? []) {
    const text = issue.detail ?? issue.description ?? issue.title;
    if (text && !risks.includes(text)) risks.push(text);
  }
  return risks;
}

export function shouldDisplayTravelLeg(
  itinerary: Pick<RoutePreviewItinerary, "planning_anchor_source">,
  item: Pick<RoutePreviewItem, "travel_from_name">,
): boolean {
  const fromName = item.travel_from_name;
  const anchor = itinerary.planning_anchor_source;
  if (!fromName || !anchor) return Boolean(fromName);
  const isInternalRouteCenter = anchor.source_name === fromName
    && anchor.source_type !== "arrival_anchor"
    && anchor.source_type !== "provided_hotel"
    && (["route_centroid", "route_soft_anchor", "fallback_poi"].includes(anchor.source_type)
      || anchor.source_name.includes("路线中心"));
  return !isInternalRouteCenter;
}

export function formatMinutes(value: number): string {
  if (value < 60) return `${value} 分钟`;
  const hours = Math.floor(value / 60);
  const minutes = value % 60;
  return minutes ? `${hours} 小时 ${minutes} 分钟` : `${hours} 小时`;
}

export function formatDistance(value: number | null): string {
  if (value === null) return "路线距离待确认";
  return value >= 1000 ? `${(value / 1000).toFixed(1)} 公里` : `${value} 米`;
}

export type SavedTransferCheck = {
  role: "arrival" | "departure";
  boundary: {
    day: number;
    local_time: string;
    arrive_by_time?: string | null;
    place: { canonical_name: string };
  };
  duration_seconds: number;
  source: "amap_driving";
  observed_at: string;
};
