#!/usr/bin/env python3
# -*- coding: cp949 -*-
"""공공와이파이.csv를 집계해서 대시보드용 data.js를 생성한다."""
import csv
import json
from collections import Counter, defaultdict

SRC = "공공와이파이.csv"
OUT = "data.js"

# 설치장소명 키워드 기반 시설 유형 분류 (순서 = 우선순위)
CATEGORY_RULES = [
    ("CCTV", ["cctv"]),
    ("행정복지센터/주민센터", ["행정복지센터", "주민센터", "면사무소", "동사무소", "읍사무소", "면행정", "동행정"]),
    ("마을회관/경로당", ["마을회관", "경로당", "노인회관", "회관", "쉼터", "정자"]),
    ("공원/광장", ["공원", "광장", "둘레길", "산책", "유원지", "놀이터"]),
    ("도서관", ["도서관", "북카페", "작은도서"]),
    ("전통시장/상가", ["시장", "상가", "상점가", "먹거리"]),
    ("버스/교통시설", ["버스", "정류장", "터미널", "승강장", "정류소", "환승", "역 ", "기차역", "철도"]),
    ("복지/보건시설", ["복지관", "복지센터", "보건소", "보건지소", "보건진료", "요양", "치매", "장애인"]),
    ("체육/문화시설", ["체육", "운동장", "수영장", "문화", "박물관", "미술관", "공연", "예술", "축구장", "야구장", "게이트볼"]),
    ("학교/교육시설", ["학교", "유치원", "어린이집", "교육", "학생", "청소년", "도서실"]),
    ("관공서/공공기관", ["군청", "시청", "구청", "도청", "관공서", "우체국", "세무서", "경찰", "파출소", "치안", "소방"]),
    ("관광/휴양시설", ["관광", "휴양림", "캠핑", "야영장", "해수욕장", "온천", "폭포", "전망대", "휴게소"]),
]


def categorize(name: str) -> str:
    low = name.lower()
    for cat, kws in CATEGORY_RULES:
        for kw in kws:
            if kw in low:
                return cat
    return "기타"


def main():
    sido_count = Counter()
    sigungu_count = Counter()          # (시도, 시군구) -> n
    category_count = Counter()
    indoor = {"옥내": 0, "옥외": 0, "미상": 0}
    grid = defaultdict(int)            # 지도 밀도용 좌표 그리드
    sido_category = defaultdict(Counter)
    bad = 0
    dup = 0
    total = 0
    seen = set()

    with open(SRC, newline="", encoding="cp949", errors="replace") as f:
        for row in csv.reader(f):
            if len(row) < 6:
                bad += 1
                continue
            key = tuple(row)
            if key in seen:
                dup += 1
                continue
            seen.add(key)

            sido, sigungu, _addr, name = row[0].strip(), row[1].strip(), row[2], row[3].strip()
            if not sigungu or sigungu.lower() == "null":
                sigungu = "(시군구 미상)"
            try:
                lat, lon = float(row[4]), float(row[5])
            except ValueError:
                lat = lon = None

            total += 1
            sido_count[sido] += 1
            sigungu_count[(sido, sigungu)] += 1
            cat = categorize(name)
            category_count[cat] += 1
            sido_category[sido][cat] += 1

            if "옥내" in name:
                indoor["옥내"] += 1
            elif "옥외" in name:
                indoor["옥외"] += 1
            else:
                indoor["미상"] += 1

            # 한국 좌표 범위 검증 후 0.05도(약 5km) 그리드로 집계
            if lat is not None and 33 <= lat <= 39 and 124 <= lon <= 132:
                grid[(round(lat / 0.05) * 0.05, round(lon / 0.05) * 0.05)] += 1

    top_sigungu = [
        {"sido": s, "sigungu": g, "count": c}
        for (s, g), c in sigungu_count.most_common(20)
    ]
    grid_points = [
        [round(la, 3), round(lo, 3), c] for (la, lo), c in grid.items()
    ]

    data = {
        "total": total,
        "duplicates": dup,
        "numSido": len(sido_count),
        "numSigungu": len(sigungu_count),
        "sido": [{"name": k, "count": v} for k, v in sido_count.most_common()],
        "topSigungu": top_sigungu,
        "category": [{"name": k, "count": v} for k, v in category_count.most_common()],
        "indoor": indoor,
        "grid": grid_points,
        "sidoCategory": {s: dict(c.most_common(5)) for s, c in sido_category.items()},
    }

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("const DATA = ")
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.write(";\n")

    print(f"total={total} dup_removed={dup} bad={bad} grid_cells={len(grid_points)}")
    print("sido:", dict(sido_count.most_common(5)))
    print("category:", dict(category_count.most_common(5)))


if __name__ == "__main__":
    main()
