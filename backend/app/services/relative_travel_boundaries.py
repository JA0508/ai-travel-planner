"""Extract explicit relative-day boundaries without resolving place identity."""
import re


def extract_relative_travel_boundaries(text: str) -> dict[str, dict]:
    result: dict[str, dict] = {}
    days = {"一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7}
    marker = re.compile(r"(?:Day\s*(\d+)|第([一二三四五六七]|\d+)天)", re.I)
    matches = list(marker.finditer(text))
    for index, match in enumerate(matches):
        raw_day = match.group(1) or match.group(2)
        day = int(raw_day) if raw_day.isdigit() else days[raw_day]
        if not 1 <= day <= 60:
            continue
        section = text[match.end():matches[index + 1].start() if index + 1 < len(matches) else len(text)]
        clock = r"(?<![\d:])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])"
        arrival = re.search(clock + r"\s*(?:到|抵达)([^，,。；;、且\s]{1,40})", section)
        if arrival and not re.search(r"(?:机场|车站|站)(?:T\d+|\d+号航站楼)?$", arrival.group(3)):
            arrival = None
        location_pattern = r"(?:(?!到|不|未|别|点|前|后|上午|下午|晚上|早上)[\u4e00-\u9fffA-Za-z]){1,20}(?:机场|车站|站)(?:T\d+|\d+号航站楼)?"
        departure = re.search(clock + rf"\s*(?:从)?({location_pattern})?\s*离开", section)
        for kind, found in (("arrival_boundary", arrival), ("departure_boundary", departure)):
            if found is None or kind in result:
                continue
            location = found.group(3)
            value = {"day": day, "local_time": f"{int(found.group(1)):02d}:{found.group(2)}", "timezone": "Asia/Shanghai", "location_text": location}
            if kind == "departure_boundary":
                cutoff = re.search(clock + r"\s*前(?:要|需)?到([^，,。；;\s]{1,40})", section)
                if cutoff:
                    value["arrive_by_time"] = f"{int(cutoff.group(1)):02d}:{cutoff.group(2)}"
                    if location is None:
                        value["location_text"] = cutoff.group(3)
            result[kind] = value
    return result
