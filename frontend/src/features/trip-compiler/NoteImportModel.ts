import { noteLinks, normalizeShareText, withoutLeadingTime } from "./noteSources";
const placeEnding = /(?:轻轨站|地铁站|步道|二厂|一棵树|马场|博物馆|美术馆|纪念馆|广场|公园|古镇|街区|老街|景区|乐园|长城|寺|宫|塔|湖|山|村|桥|洞|碑|园|岛|湾|峡|城|滩|巷|街|寺院|草原|沙漠|瀑布)$/;
const listLabel = /^(?:(?:day|d)\s*\d+|第[一二三四五六七八九十\d]+天|(?:我)?想去|必去景点|打卡地点|景点|地点|路线|行程|地址|📍)\s*[:：]?\s*/i;
const link = /(?:https?:\/\/|(?:www\.)?(?:xhslink|xiaohongshu)\.com\/)\S+/gi;

function titlePlace(text: string): string[] {
  const name = text.trim().replace(/^[^\p{Script=Han}A-Za-z0-9]+/u, "").replace(/^(?:\d+\s+)?\S{1,20}发布了一篇小红书笔记[，,]\s*/, "")
    .split(/[|｜!！【】\s]/)[0].replace(/(?:野骑|骑马|游玩|旅游|打卡|拍照)?攻略.*$/, "");
  return placeEnding.test(name) ? [name] : [];
}

function linePlaces(raw: string): string[] {
  const [body, ...tags] = raw.split("#");
  const text = withoutLeadingTime(body.trim());
  const listed = listLabel.test(text) || /→|->|➡/.test(text);
  const names = listed
    ? text.replace(listLabel, "").split(/[。！!|｜]/)[0].split(/[-→➡、，,>]+|(?<=[\u4e00-\u9fff]{2})和(?=..)/)
    : text.split("、").flatMap(titlePlace);
  const stops = listed ? names.map(name => withoutLeadingTime(name.trim())
    .replace(/\(\s*(?:野骑|骑马|看日落|看日出|拍照|打卡|停留\d+分钟)\s*\)$/, "")) : names;
  return [...stops, ...tags.flatMap(titlePlace)];
}

export function notePlaces(source: string): string[] {
  const names = normalizeShareText(source).normalize("NFKC").replace(link, " ").replaceAll("[话题]", "")
    .split(/[\r\n；;]+/).flatMap(linePlaces)
    .map((name) => name.replace(/^[\s️📍]+/u, "").trim())
    .filter((name) => /^[\p{Script=Han}A-Za-z0-9·]{2,24}$/u.test(name)
      && !/机票|燃油|机建|避雷|不去|不想|不建议|不推荐|不要|攻略|分享|复制|小红书|预约|不能|酒店入住/.test(name));
  return [...new Set(names)];
}

export function validDuration(days: string): boolean {
  return days === "" || /^[1-9]\d?$/.test(days);
}

export function noteRequest(city: string, days: string, names: string[]): string {
  const places = [...new Set(names.map((name) => name.trim()).filter(Boolean))];
  if (!places.length || !validDuration(days)) return "";
  const duration = days ? ("零一两三四五六七八九十"[Number(days)] ?? days) + "天" : "";
  const heading = city.trim() + duration;
  return (heading ? heading + "，" : "") + "想去" + places.join("、") + "。";
}

// A landscape mentioned in a caption need not be a stop the traveler wants.
export function sharePlaceHints(source: string, stops = notePlaces(source)): string[] {
  const text = normalizeShareText(source);
  if (!noteLinks(text).length) return [];
  const clues = [...text.replace(link, " ").matchAll(
    /(?:^|[\s，。！、]|\p{Extended_Pictographic}\uFE0F?)([\p{Script=Han}]{1,6}(?:山|湖|河|峡谷|草原|沙漠|雪山|古城))的(?:雪|风|日出|日落|春天|夏天|秋天|冬天|夜景|夕阳|星空)/gu
  )].map(match => match[1]).filter(name =>
    !/不|没|来|到|去|在|看|过|避雷|推荐|这座|一座|那座/.test(name) && !stops.includes(name)
  );
  return [...new Set(clues)];
}
