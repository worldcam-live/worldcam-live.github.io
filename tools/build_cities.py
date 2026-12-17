#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""월드캠 웨더 — 인기 여행지 20곳 개별 SEO 페이지 생성기

- assets/cameras.js 를 읽어 도시별 카메라 카드를 만든다.
- climate.json (2025년 Open-Meteo 재분석 일별 → 월평균, tools/fetch_climate.py 로 생성) 로
  월별 평균 기온·강수 표를 만든다.
- 출력: city/{slug}.html ×20, city/index.html, sitemap.xml, robots.txt
- 디자인·합법성 문구(공식 임베드만 / 막힌 곳은 공식 링크 / 삭제 요청)는 기존 index.html 기준을 따른다.
"""
import json
import os
import re
import html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://worldcam-live.github.io"
TODAY = "2026-12-17"
ASSET_V = "20261217a"
asset_v = ASSET_V
BUILD_MONTH = 12

# 세시간전(3hoursahead.com) 여행 제휴 링크 — 2026-12-10 발급 (AID 167982)
# slug: (아고다 숙소 링크 ID, 클룩 액티비티 링크 ID, 액티비티 이름, 액티비티 설명)
BOOK = {
    "tokyo": ("1049148", "1049265", "도쿄에서 꼭 가봐야 할 곳", "클룩 도쿄 여행 가이드와 인기 액티비티"),
    "osaka": ("1049143", "1049267", "오사카 주유패스", "관광지 무료입장과 교통이 묶인 패스"),
    "fukuoka": ("1049159", "1049271", "후쿠오카 투어리스트 시티 패스", "후쿠오카 관광지·교통 할인 패스"),
    "sapporo": ("1049172", "1049273", "삿포로 투어 모음", "삿포로 출발 당일 투어와 버스 투어"),
    "kyoto": ("1049184", "1049276", "교토 타워 입장권", "교토 시내를 한눈에 보는 전망대"),
    "okinawa": ("1049189", "1049281", "츄라우미 수족관 입장권", "오키나와 대표 수족관 입장권"),
    "kanazawa": ("1042798", "1049284", "가나자와 출발 시라카와고·다카야마 투어", "가나자와에서 출발하는 버스 당일 투어"),
    "taipei": ("1049203", "1049289", "타이베이 101 전망대 티켓", "타이베이 101 전망대 입장권"),
    "hongkong": ("1049209", "1049290", "홍콩 피크트램 & 스카이 테라스 428", "빅토리아피크 전망대 왕복 티켓"),
    "danang": ("1049215", "1049294", "다낭 바나힐 입장권", "케이블카와 테마파크가 포함된 입장권"),
    "nhatrang": ("1049225", "1049297", "빈원더스 나트랑 입장권", "나트랑 빈원더스 테마파크 입장권"),
    "bangkok": ("1049231", "1049303", "방콕 왕궁 & 왓 프라깨우 투어", "왕궁과 새벽 사원을 도는 가이드 투어"),
    "singapore": ("1049235", "1049307", "가든스 바이 더 베이 입장권", "플라워돔·클라우드포레스트 입장권"),
    "cebu": ("1049237", "1049311", "세부 오슬롭 고래상어 스노클링", "오슬롭 고래상어 체험 투어"),
    "bali": ("1049241", "1049315", "클룩 발리 패스", "발리 주요 명소를 묶은 패스"),
    "paris": ("1049244", "1049317", "파리 에펠탑 입장권", "에펠탑 전망대 입장권"),
    "london": ("1049249", "1049322", "런던 패스", "런던 명소 90여 곳을 묶은 패스"),
    "rome": ("1049251", "1049324", "로마 콜로세움 가이드 투어", "콜로세움·포로 로마노 가이드 투어"),
    "newyork": ("1049254", "1049327", "뉴욕시티패스", "뉴욕 명소 100여 곳을 묶은 패스"),
    "losangeles": ("1049261", "1049331", "LA GO 올인클루시브 패스", "LA 명소 30여 곳을 묶은 패스"),
}

# 마이리얼트립 마케팅 파트너 직접 제휴 링크 — 2026-12-16 발급 (파트너 링크 ID 10156632~)
# slug: (myrealt.rip 단축 링크 코드, 카드 제목, 카드 설명)  도시별 투어·티켓 허브로 연결
MRT = {
    "tokyo": ("1G1OX94", "도쿄 투어·티켓 모아보기", "후지산·하코네 당일투어부터 스카이트리·지하철 패스까지 한 번에 비교"),
    "osaka": ("1G1SPc4", "오사카 투어·티켓 모아보기", "유니버설 스튜디오 재팬 입장권, 주유패스, 교토·나라 버스투어를 한 화면에서"),
    "fukuoka": ("1G1UV7b", "후쿠오카 투어·티켓 모아보기", "규슈 산큐패스와 아프리칸 사파리, 버스투어를 날짜별로 비교"),
    "sapporo": ("1G1Vz4b", "삿포로 투어·티켓 모아보기", "비에이·후라노 투어, 공항 픽업, 노보리베츠 온천투어까지"),
    "kyoto": ("1G1XOc9", "교토 투어·티켓 모아보기", "아라시야마·금각사 버스투어와 스냅촬영, 교토 입장권을 모아 봤습니다"),
    "okinawa": ("1G1Yh39", "오키나와 투어·티켓 모아보기", "푸른동굴 스노쿨링, 츄라우미 수족관, 미야코지마 투어를 비교"),
    "kanazawa": ("1G1Zo31", "가나자와 투어·티켓 모아보기", "시라카와고·다카야마 당일투어와 JR 호쿠리쿠 패스까지"),
    "taipei": ("1G1b7b0", "타이베이 투어·티켓 모아보기", "타이베이 101 전망대, 예스진지 투어, 고궁박물관 입장권을 한 번에"),
    "hongkong": ("1G1cVd8", "홍콩 투어·티켓 모아보기", "디즈니랜드 입장권, 피크트램, 빅토리아 야경투어를 옵션별로 비교"),
    "danang": ("1G1eDc7", "다낭 투어·티켓 모아보기", "바나힐 입장권, 호이안 투어, 공항 패스트트랙과 마사지를 함께"),
    "nhatrang": ("1G1fQ80", "나트랑 투어·티켓 모아보기", "빈원더스 입장권, 호핑투어, 사막투어와 공항 픽업을 비교"),
    "bangkok": ("1G1gmc7", "방콕 투어·티켓 모아보기", "왕궁 투어, 아유타야 당일투어, 디너크루즈와 마사지까지"),
    "singapore": ("1G1hz9d", "싱가포르 투어·티켓 모아보기", "유니버설 스튜디오, 가든스 바이 더 베이, 크루즈 티켓을 한 화면에서"),
    "cebu": ("1G1j7a1", "세부 투어·티켓 모아보기", "오슬롭 고래상어, 호핑투어, 공항픽업과 골프까지 한 번에"),
    "bali": ("1G1l2f8", "발리 투어·티켓 모아보기", "우붓·남부 단독투어, 바투르산 일출, 래프팅과 인기 입장권을 비교"),
    "paris": ("1G1m134", "파리 투어·티켓 모아보기", "뮤지엄패스, 디즈니랜드, 베르사유·몽생미셸 당일투어를 모아 봤습니다"),
    "london": ("1G1n804", "런던 투어·티켓 모아보기", "해리포터 스튜디오, 코츠월드·세븐시스터즈, 뮤지컬과 시티패스까지"),
    "rome": ("1G1oGb7", "로마 투어·티켓 모아보기", "바티칸·콜로세움 가이드 투어와 토스카나 당일투어를 비교"),
    "losangeles": ("1G1po5b", "LA 투어·티켓 모아보기", "조슈아트리·그랜드캐년 투어와 테마파크 입장권을 한 번에"),
    "newyork": ("1G1rdaf", "뉴욕 투어·티켓 모아보기", "자유의여신상 크루즈, 탑오브더락·써밋 전망대, 나이아가라 투어까지"),
}

# ─────────────────────────── 카메라 데이터 로드 ───────────────────────────
def load_cams():
    src = open(os.path.join(ROOT, "assets", "cameras.js"), encoding="utf-8").read()
    body = src[src.index("["):src.rindex("]") + 1]
    body = re.sub(r"/\*[\s\S]*?\*/", "", body)
    body = re.sub(r"^\s*//.*$", "", body, flags=re.M)
    body = re.sub(r"([{,]\s*)([A-Za-z_][A-Za-z0-9_]*)\s*:", r'\1"\2":', body)
    body = body.replace("'", '"')
    return {c["id"]: c for c in json.loads(body)}


CAMS = load_cams()
CLIM = json.load(open(os.path.join(ROOT, "climate.json"), encoding="utf-8"))

# ─────────────────────────── 기온대별 옷차림 (기상청 기준표) ───────────────────────────
BANDS = [
    {"min": 28, "label": "한여름", "emoji": "🥵", "items": "민소매 · 반팔 · 반바지 · 린넨 소재",
     "keyword": "반팔티셔츠", "short": "민소매나 반팔, 통풍 잘 되는 소재"},
    {"min": 23, "label": "여름", "emoji": "☀️", "items": "반팔 · 얇은 셔츠 · 반바지 · 면바지",
     "keyword": "반팔셔츠", "short": "반팔에 얇은 셔츠 한 장"},
    {"min": 20, "label": "초가을·늦봄", "emoji": "🌤️", "items": "얇은 가디건 · 긴팔 · 면바지 · 청바지",
     "keyword": "얇은가디건", "short": "긴팔에 얇은 가디건"},
    {"min": 17, "label": "선선함", "emoji": "🍃", "items": "얇은 니트 · 맨투맨 · 가디건 · 청바지",
     "keyword": "맨투맨", "short": "얇은 니트나 맨투맨"},
    {"min": 12, "label": "쌀쌀함", "emoji": "🧥", "items": "자켓 · 가디건 · 야상 · 스타킹 · 기모 바지",
     "keyword": "자켓", "short": "자켓이나 두꺼운 가디건"},
    {"min": 9, "label": "늦가을·초봄", "emoji": "🧣", "items": "트렌치코트 · 야상 · 점퍼 · 기모 바지",
     "keyword": "트렌치코트", "short": "트렌치코트나 점퍼"},
    {"min": 5, "label": "겨울", "emoji": "❄️", "items": "울 코트 · 히트텍 · 가죽자켓 · 기모 바지",
     "keyword": "울코트", "short": "울 코트에 히트텍 안감"},
    {"min": -99, "label": "한파", "emoji": "🥶", "items": "패딩 · 두꺼운 코트 · 목도리 · 장갑 · 핫팩",
     "keyword": "패딩", "short": "패딩에 목도리·장갑까지"},
]

WMO = {
    0: ("맑음", "☀️"), 1: ("대체로 맑음", "🌤️"), 2: ("구름 조금", "⛅"), 3: ("흐림", "☁️"),
    45: ("안개", "🌫️"), 48: ("짙은 안개", "🌫️"), 51: ("약한 이슬비", "🌦️"), 53: ("이슬비", "🌦️"),
    55: ("강한 이슬비", "🌧️"), 56: ("어는 이슬비", "🌧️"), 57: ("어는 이슬비", "🌧️"),
    61: ("약한 비", "🌦️"), 63: ("비", "🌧️"), 65: ("강한 비", "🌧️"), 66: ("어는 비", "🌧️"),
    67: ("어는 비", "🌧️"), 71: ("약한 눈", "🌨️"), 73: ("눈", "🌨️"), 75: ("많은 눈", "❄️"),
    77: ("눈알갱이", "🌨️"), 80: ("소나기", "🌦️"), 81: ("소나기", "🌧️"), 82: ("강한 소나기", "⛈️"),
    85: ("눈 소나기", "🌨️"), 86: ("많은 눈 소나기", "❄️"), 95: ("뇌우", "⛈️"), 96: ("뇌우·우박", "⛈️"),
    99: ("뇌우·우박", "⛈️"),
}


def band_for(temp):
    for b in BANDS:
        if temp >= b["min"]:
            return b
    return BANDS[-1]


# ─────────────────────────── 도시 데이터 ───────────────────────────
CITIES = [
    dict(
        slug="tokyo", name="도쿄", spot="시부야", full="도쿄 시부야", en="Shibuya, Tokyo",
        country="일본", flag="🇯🇵", area="간토", lat=35.6595, lon=139.7005, tz="Asia/Tokyo",
        title="도쿄 시부야 실시간 라이브 캠 · 현재 날씨와 옷차림",
        desc="도쿄 시부야 스크램블 교차로와 신주쿠·오다이바 라이브 캠 6곳을 한 화면에. 지금 도쿄 기온·체감온도·풍속과 기온대별 옷차림, 2025년 월별 평균 기온표까지 확인하세요.",
        lead="시부야 스크램블 교차로는 신호가 바뀔 때마다 수백 명이 서로 다른 방향으로 건너가는 곳입니다. 영상으로 지금 도쿄의 밝기와 사람들 옷차림을 먼저 보고, 아래 카드에서 기온·체감·풍속을 확인하세요. 여행 전날이라면 이 두 화면만 봐도 가방에 넣을 옷이 정리됩니다.",
        scene="카메라는 시부야 센터가이와 스크램블 교차로, 신주쿠 가부키초를 오갑니다. 비가 오면 우산 색이 먼저 눈에 들어오고, 12월 저녁에는 코트 차림 사람들 사이로 상점 조명이 켜집니다.",
        climate="도쿄는 6월 중순~7월 중순이 장마, 8~9월이 태풍 시기입니다. 12~2월은 맑고 건조하지만 아침저녁으로 10도 가까이 떨어지고, 7~8월은 밤에도 25도를 넘는 열대야가 이어집니다.",
        wear_note="도쿄는 실내 난방이 강합니다. 두꺼운 겉옷 하나보다 얇은 니트에 벗기 쉬운 코트를 겹치는 쪽이 편합니다.",
        tips=[
            ("시부야에서 먼저 볼 것", "스크램블 교차로, 하치코 동상, 시부야 스카이 전망대가 한 블록 안에 모여 있습니다. 주말 오후와 해질 무렵이 가장 붐빕니다."),
            ("도쿄 안에서 이동", "JR과 지하철이 촘촘해 시내 주요 지점은 대부분 30분 안쪽입니다. 하루에 여러 번 타면 교통카드 한 장이 편합니다."),
            ("비 오는 날", "비는 6월 장마와 9월 태풍에 몰립니다. 이 화면에 우산 쓴 사람이 보이면 지하 통로가 이어진 시부야·신주쿠 역을 경유하세요."),
        ],
        cams=["jp-shibuya", "jp-shibuya-center", "jp-kabukicho", "jp-ohguard", "jp-odaiba", "jp-wangan"],
        related=["osaka", "kyoto", "sapporo", "fukuoka"],
    ),
    dict(
        slug="osaka", name="오사카", spot="도톤보리", full="오사카 도톤보리", en="Dotonbori, Osaka",
        country="일본", flag="🇯🇵", area="간사이", lat=34.6687, lon=135.5013, tz="Asia/Tokyo",
        title="오사카 도톤보리 실시간 라이브 캠 · 현재 날씨와 옷차림",
        desc="오사카 도톤보리 에비스바시와 신사이바시 상점가 라이브 캠. 지금 오사카 기온·풍속·현지 시각과 기온별 옷차림, 2025년 월별 평균 기온표를 한 화면에서 확인하세요.",
        lead="도톤보리 에비스바시에서 글리코 간판 쪽을 바라보는 화면입니다. 관광객이 가장 많이 모이는 지점이라, 지금 거리의 혼잡도와 사람들 옷차림을 같이 볼 수 있습니다. 오사카는 도쿄보다 여름이 더 덥고 겨울 바람은 덜합니다.",
        scene="카메라는 도톤보리 운하와 신사이바시 상점가를 비춥니다. 저녁에는 간판 불빛이 물에 비치고, 주말에는 다리 위가 사람으로 가득 찹니다.",
        climate="오사카는 7~8월 최고기온이 35도까지 오르고 습도가 높습니다. 12~2월은 서울보다 덜 춥지만 해안 바람이 차게 느껴지고, 장마와 태풍 시기는 도쿄와 비슷합니다.",
        wear_note="오사카 여름은 습합니다. 반팔만 챙기면 식당 냉방이 강한 날 대비가 안 되니 얇은 긴팔을 하나 더 넣으세요.",
        tips=[
            ("도톤보리 둘러보기", "글리코 간판은 에비스바시 남쪽, 구로몬 시장은 도보 15분 거리입니다. 저녁 6시 이후가 가장 붐비니 사진은 낮에 찍는 편이 낫습니다."),
            ("오사카를 거점으로", "교토·고베·나라가 전철로 1시간 안쪽입니다. 공항에서 난바까지는 난카이선이 가장 빠릅니다."),
            ("여름 대비", "7~8월 오사카는 그늘 없는 관광지가 많습니다. 모자와 물병을 챙기고 오후 2~4시는 실내 일정으로 돌리세요."),
        ],
        cams=["jp-dotonbori", "jp-shinsaibashi"],
        related=["kyoto", "tokyo", "fukuoka", "sapporo"],
    ),
    dict(
        slug="fukuoka", name="후쿠오카", spot="텐진·하카타", full="후쿠오카 텐진", en="Tenjin, Fukuoka",
        country="일본", flag="🇯🇵", area="규슈", lat=33.5912, lon=130.3986, tz="Asia/Tokyo",
        title="후쿠오카 텐진 실시간 라이브 캠 · 현재 날씨와 옷차림",
        desc="후쿠오카 텐진 1초메 교차로와 하카타역·하카타항 라이브 캠 3곳. 지금 후쿠오카 기온과 바람, 기온별 옷차림, 2025년 월별 평균 기온표를 확인하세요.",
        lead="후쿠오카 텐진 1초메 교차로와 하카타역 앞을 실시간으로 봅니다. 하카타는 한국에서 비행기로 가장 가까운 일본 대도시라 주말 여행지로 많이 갑니다. 지금 기온과 바람을 보고 겉옷 두께를 정하세요.",
        scene="카메라는 텐진 상점가 교차로와 하카타항, 하카타역 앞을 비춥니다. 텐진은 아케이드 지붕이 이어져 비 오는 날에도 우산 없이 걷는 사람이 많습니다.",
        climate="후쿠오카는 여름이 도쿄보다 덥고 습하며 8~9월에 태풍이 자주 지나갑니다. 겨울은 12~2월 평균 5~9도로 서울보다 온화하지만 바닷바람이 차게 느껴집니다.",
        wear_note="하카타는 걸어서 이동하는 구간이 많습니다. 신발은 미끄러지지 않는 것을, 겨울엔 목도리를 하나 챙기세요.",
        tips=[
            ("텐진과 하카타", "텐진은 쇼핑, 하카타는 기차역과 야타이(포장마차) 쪽입니다. 두 곳은 지하철로 5분, 걸어서 30분 거리입니다."),
            ("야타이", "나카스 강변과 텐진 쪽에 포장마차가 모여 있습니다. 비 오는 날은 자리가 줄어드니 일찍 나가는 편이 좋습니다."),
            ("반나절 일정", "공항에서 하카타역까지 지하철로 10분 안쪽입니다. 짐을 맡기고 텐진으로 이동하면 반나절에 시내를 다 볼 수 있습니다."),
        ],
        cams=["jp-fukuoka-tenjin", "jp-fukuoka-tenjin-north", "jp-fukuoka-hakata-station"],
        related=["osaka", "tokyo", "sapporo", "kyoto"],
    ),
    dict(
        slug="sapporo", name="삿포로", spot="다누키코지·스스키노", full="삿포로 다누키코지", en="Tanukikoji, Sapporo",
        country="일본", flag="🇯🇵", area="홋카이도", lat=43.0553, lon=141.353, tz="Asia/Tokyo",
        title="삿포로 실시간 라이브 캠 · 현재 날씨와 옷차림(눈·기온)",
        desc="삿포로 다누키코지 상점가·스스키노 교차로·모이와산 라이브 캠 5곳. 지금 삿포로 기온과 눈 상태, 한파 대비 옷차림, 2025년 월별 평균 기온표를 확인하세요.",
        lead="삿포로 다누키코지 상점가와 스스키노 교차로, 모이와산 산정을 함께 봅니다. 눈이 오는 날에는 이 화면으로 도로 상태와 사람 옷차림을 먼저 확인할 수 있습니다. 2월 눈 축제 기간에는 밤에도 사람이 많습니다.",
        scene="카메라는 지붕이 이어진 다누키코지 상점가와 스스키노 교차로, 시덴(노면전차) 정류장을 비춥니다. 눈이 쌓인 날에는 보행자가 눈길을 피해 상점가 안으로 몰립니다.",
        climate="삿포로는 12~3월이 겨울이고 1~2월 최저기온이 영하 10도까지 내려갑니다. 눈은 11월 말부터 4월 초까지 이어지고, 7~8월에는 30도 가까이 오르는 날도 있습니다.",
        wear_note="삿포로 겨울은 바닥이 얼어 있습니다. 발목까지 오는 방수 부츠와 미끄럼 방지 용품이 코트보다 중요합니다.",
        tips=[
            ("눈 축제", "2월 초 오도리 공원에서 열리는 삿포로 눈 축제 기간에는 숙소가 빨리 찹니다. 3~4개월 전에 잡는 편이 안전합니다."),
            ("모이와산", "시내에서 로프웨이로 올라가면 삿포로 시내와 이시카리만이 한눈에 보입니다. 맑은 날 오후가 가장 좋습니다."),
            ("실내외 온도차", "실내 난방이 강해 실내복은 얇게, 겉옷은 두껍게 나누는 게 편합니다. 상점가가 지붕으로 이어져 겨울에도 걷기 수월합니다."),
        ],
        cams=["jp-sapporo-tanukikoji", "jp-sapporo-susukino", "jp-sapporo-tanukikoji4", "jp-sapporo-moiwa", "jp-sapporo-tram"],
        related=["tokyo", "kanazawa", "osaka", "kyoto"],
    ),
    dict(
        slug="kyoto", name="교토", spot="기온·아라시야마", full="교토 기온", en="Gion, Kyoto",
        country="일본", flag="🇯🇵", area="간사이", lat=35.0037, lon=135.7752, tz="Asia/Tokyo",
        title="교토 기온·아라시야마 실시간 라이브 캠 · 현재 날씨",
        desc="교토 기온 하나미코지·아라시야마 대나무숲·기요미즈자카·후시미이나리 라이브 캠 5곳. 지금 교토 날씨와 혼잡도, 기온별 옷차림, 월별 평균 기온표를 확인하세요.",
        lead="교토 기온 하나미코지와 아라시야마 대나무숲, 기요미즈자카를 실시간으로 봅니다. 교토는 같은 장소도 계절에 따라 표정이 완전히 달라서, 여행 전에 지금 풍경을 보는 값이 큽니다.",
        scene="카메라는 기온의 목조 찻집 골목과 아라시야마 대나무숲, 기요미즈자카 언덕을 비춥니다. 단풍철 오후에는 사람이 골목을 가득 채웁니다.",
        climate="교토는 분지라 여름에 35도 이상 오르는 날이 많고 겨울 아침은 영하로 떨어집니다. 벚꽃은 3월 말~4월 초, 단풍은 11월 중순~12월 초가 절정입니다.",
        wear_note="교토는 하루에 사찰 여러 곳을 걷습니다. 굽이 낮고 편한 신발이 가장 중요한 준비물입니다.",
        tips=[
            ("혼잡 시간", "기요미즈자카와 아라시야마는 오전 9시 이전이 한산합니다. 11월 단풍철 주말 오후는 걷기 어려울 정도로 붐빕니다."),
            ("기온마쓰리", "7월 한 달 열리는 기온마쓰리는 7월 17일 행렬이 가장 큽니다. 이 기간에는 숙박비가 크게 오릅니다."),
            ("비 오는 날", "비 오는 날 아라시야마 대나무숲은 사람이 줄어 오히려 조용합니다. 이 화면으로 지금 인파를 확인하세요."),
        ],
        cams=["jp-kyoto-gion", "jp-kyoto-arashiyama", "jp-kyoto-kiyomizu", "jp-kyoto-fushimi", "jp-kyoto-philosophers"],
        related=["osaka", "kanazawa", "tokyo", "fukuoka"],
    ),
    dict(
        slug="okinawa", name="오키나와", spot="나하·온나손", full="오키나와 나하", en="Naha, Okinawa",
        country="일본", flag="🇯🇵", area="오키나와", lat=26.2125, lon=127.6797, tz="Asia/Tokyo",
        title="오키나와 실시간 라이브 캠 · 나하 국제거리 날씨와 옷차림",
        desc="오키나와 나하 국제거리·부세나 테라스·온나손 해변 라이브 캠 6곳. 지금 오키나와 기온과 바람, 해변 날씨, 월별 평균 기온표를 한 화면에서 확인하세요.",
        lead="나하 국제거리와 부세나 테라스, 온나손 해변을 실시간으로 봅니다. 오키나와는 같은 일본이라도 기온이 도쿄와 10도 이상 차이 나는 날이 많습니다. 출발 전에 이 화면으로 확인하는 게 예보보다 정확합니다.",
        scene="카메라는 국제거리 보행자 거리와 마키시 시장, 부세나 테라스 앞 바다를 비춥니다. 해변 화면에서는 파도 높이와 사람들이 물에 들어가는지까지 보입니다.",
        climate="오키나와는 5~6월 장마, 8~9월 태풍이 몰립니다. 12~2월에도 낮 기온이 18~20도라 겨울 바다 여행지로 많이 갑니다.",
        wear_note="오키나와는 해가 강합니다. 반팔과 함께 자외선 차단 겉옷, 모자를 챙기고 실내 냉방용 얇은 긴팔도 넣으세요.",
        tips=[
            ("해변까지 거리", "부세나 테라스와 온나손 마리부 비치는 나하에서 차로 1시간 거리입니다. 렌터카가 없으면 리조트 셔틀 운행을 확인하세요."),
            ("태풍 시즌", "8~9월 태풍이 오면 항공편이 결항됩니다. 이 시기 여행은 일정에 하루 여유를 두는 편이 안전합니다."),
            ("국제거리", "국제거리는 저녁에 가장 붐빕니다. 낮에는 마키시 시장과 세나가 섬 쪽을 보는 것이 좋습니다."),
        ],
        cams=["jp-naha-kokusai-kencho", "jp-naha-kokusai-asato", "jp-naha-makishi", "jp-okinawa-busena", "jp-okinawa-onna", "jp-okinawa-senaga"],
        related=["tokyo", "taipei", "hongkong", "osaka"],
    ),
    dict(
        slug="kanazawa", name="가나자와", spot="겐로쿠엔", full="가나자와 겐로쿠엔", en="Kenrokuen, Kanazawa",
        country="일본", flag="🇯🇵", area="호쿠리쿠", lat=36.5622, lon=136.6626, tz="Asia/Tokyo",
        title="가나자와 겐로쿠엔 실시간 라이브 캠 · 현재 날씨와 눈",
        desc="가나자와 겐로쿠엔 정원을 지역 방송국 공식 라이브로. 지금 가나자와 기온과 눈·비 상태, 한파 대비 옷차림, 2025년 월별 평균 기온표를 확인하세요.",
        lead="가나자와 겐로쿠엔 정원을 지역 방송국(テレビ金沢) 공식 라이브로 봅니다. 가나자와는 겨울에 눈이 많고, 눈이 덮인 겐로쿠엔은 여름과 전혀 다른 풍경입니다. 여행 전에 지금 정원 상태를 확인하세요.",
        scene="카메라는 겐로쿠엔의 연못과 다리, 정원수 너머 가나자와성 방향을 비춥니다. 눈이 온 날에는 소나무에 친 유카미(설해 대책)와 눈 쌓인 정원이 그대로 보입니다.",
        climate="가나자와는 호쿠리쿠 지방이라 겨울에 눈과 비가 많습니다. 1~2월 최고기온이 5~7도까지 내려가고, 7~8월에는 33도를 넘는 날이 있습니다.",
        wear_note="가나자와 겨울은 습설입니다. 우산보다 방수 되는 코트와 발이 젖지 않는 신발이 필요합니다.",
        tips=[
            ("겐로쿠엔", "일본 3대 정원 중 하나로 입장료가 있습니다. 정원 옆으로 가나자와성 공원이 이어져 한 번에 둘 다 볼 수 있습니다."),
            ("히가시차야", "전통 찻집 거리로 겐로쿠엔에서 버스로 10분 거리입니다. 금박 공예 가게가 모여 있습니다."),
            ("오미초 시장", "가나자와역 근처 시장으로 아침부터 문을 엽니다. 해산물 덮밥은 점심 전에 가는 편이 좋습니다."),
        ],
        cams=["jp-kanazawa-kenrokuen"],
        related=["kyoto", "sapporo", "tokyo", "osaka"],
    ),
    dict(
        slug="taipei", name="타이베이", spot="샹산·다다오청", full="타이베이 샹산", en="Xiangshan, Taipei",
        country="대만", flag="🇹🇼", area="타이베이", lat=25.0275, lon=121.5866, tz="Asia/Taipei",
        title="타이베이 실시간 라이브 캠 · 샹산 전망대 날씨와 옷차림",
        desc="타이베이 샹산 전망대와 다다오청 부두 라이브 캠. 지금 타이베이 기온·습도·강수, 더위 대비 옷차림, 2025년 월별 평균 기온표를 한 화면에서 확인하세요.",
        lead="타이베이 샹산 전망대와 다다오청 부두를 실시간으로 봅니다. 타이베이는 101 빌딩과 샹산이 가까워 도심 어디서든 산이 보입니다. 지금 기온과 습도를 보고 반팔·긴팔을 정하세요.",
        scene="카메라는 샹산 전망대에서 본 101 빌딩과 시내, 다다오청 부두의 강변을 비춥니다. 비가 오기 전날에는 하늘이 뿌옇게 보입니다.",
        climate="타이베이는 6~9월이 덥고 습하며 35도를 넘는 날이 많습니다. 7~9월이 태풍 시기이고, 12~2월은 비가 많고 15도 안팎까지 내려갑니다.",
        wear_note="타이베이는 습도가 높아 땀이 잘 마르지 않습니다. 통풍 잘 되는 옷과 여분 양말을 챙기세요.",
        tips=[
            ("야시장", "스린·닝샤·라오허 야시장은 저녁 6시 이후 가장 활발합니다. 비 오는 날에는 지붕이 있는 닝샤가 편합니다."),
            ("지하철", "MRT와 이지카드로 대부분 이동합니다. 101 빌딩과 샹산은 같은 신이선에서 내릴 수 있습니다."),
            ("온천", "베이터우는 MRT로 30분 거리 온천 지구입니다. 겨울 여행이면 반나절 일정으로 넣기 좋습니다."),
        ],
        cams=["tw-xiangshan", "tw-dadaocheng"],
        related=["hongkong", "okinawa", "singapore", "bangkok"],
    ),
    dict(
        slug="hongkong", name="홍콩", spot="침사추이", full="홍콩 침사추이", en="Tsim Sha Tsui, Hong Kong",
        country="홍콩", flag="🇭🇰", area="홍콩", lat=22.2936, lon=114.1722, tz="Asia/Hong_Kong",
        title="홍콩 빅토리아 하버 실시간 라이브 캠 · 현재 날씨",
        desc="홍콩 침사추이 빅토리아 하버와 쿤통·퉁충 항구 라이브 캠 4곳. 지금 홍콩 기온·습도·시야, 더위 대비 옷차림, 월별 평균 기온표를 확인하세요.",
        lead="홍콩 침사추이 빅토리아 하버와 쿤통 항구를 실시간으로 봅니다. 홍콩은 같은 날에도 안개와 습도에 따라 하버 풍경이 크게 달라집니다. 지금 시야가 어떤지 영상으로 먼저 확인하세요.",
        scene="카메라는 침사추이 해변에서 홍콩섬 스카이라인을, 쿤통에서는 동구룡 항구를 비춥니다. 습한 날에는 고층 빌딩 위쪽이 구름에 잠깁니다.",
        climate="홍콩은 5~9월이 덥고 습하며 태풍이 지나갑니다. 10~12월이 가장 맑고 선선하고, 1~2월은 15도 안팎으로 바람이 찹니다.",
        wear_note="홍콩 여름은 34도에 습도가 90%까지 올라갑니다. 얇은 반팔과 손수건, 실내 냉방용 긴팔을 챙기세요.",
        tips=[
            ("심포니 오브 라이트", "빅토리아 하버 야경 쇼는 매일 저녁 8시에 시작합니다. 침사추이 해변 쪽에서 보는 것이 가장 가깝습니다."),
            ("스타페리", "침사추이와 센트럴을 잇는 배가 가장 저렴한 이동 수단입니다. 10분 남짓 걸립니다."),
            ("태풍 신호", "태풍 신호 8호가 걸리면 상점과 교통이 멈춥니다. 여름 여행이면 항공 일정에 하루 여유를 두세요."),
        ],
        cams=["hk-tst-harbour", "hk-harbour-4k", "hk-kwuntong", "hk-tungchung"],
        related=["taipei", "singapore", "bangkok", "okinawa"],
    ),
    dict(
        slug="danang", name="다낭", spot="한강·미케", full="다낭 한강", en="Da Nang",
        country="베트남", flag="🇻🇳", area="중부 베트남", lat=16.0544, lon=108.2478, tz="Asia/Ho_Chi_Minh",
        title="다낭 실시간 라이브 캠 · 한강 날씨와 옷차림",
        desc="다낭 한강 동쪽 시내와 국제공항 라이브 캠. 지금 다낭 기온·바람·강수, 우기 대비 옷차림, 2025년 월별 평균 기온표를 한 화면에서 확인하세요.",
        lead="다낭 한강 동쪽 시내와 다낭 국제공항을 실시간으로 봅니다. 다낭은 미케 비치와 시내가 차로 10분 거리라, 숙소를 어디에 두든 동선이 짧습니다. 지금 기온과 바람을 확인하세요.",
        scene="카메라는 한강 동쪽 시내와 다리, 공항 앞 도로를 비춥니다. 저녁에는 한강변 건물 조명이 켜지고, 주말 밤에는 용다리 쪽으로 사람이 모입니다.",
        climate="다낭은 5~8월이 덥고 9~11월에 비가 몰립니다. 12~2월은 20~25도로 선선해 한국인이 가장 많이 가는 시기입니다.",
        wear_note="다낭은 겨울에도 반팔이 기본입니다. 우기에는 비를 막는 얇은 우비가 우산보다 유용합니다.",
        tips=[
            ("용다리 불쇼", "주말 저녁 9시에 한강 용다리에서 불과 물을 뿜습니다. 30분 전에 강변에 자리를 잡으세요."),
            ("미케 비치", "시내에서 차로 10분 거리 해변입니다. 오전 6~9시가 사람이 적고 그늘이 시원합니다."),
            ("우기", "9~11월은 오후에 소나기가 집중됩니다. 오전에 야외 일정을 몰아 넣는 편이 좋습니다."),
        ],
        cams=["vn-danang-city", "vn-danang-airport"],
        related=["nhatrang", "bangkok", "singapore", "taipei"],
    ),
    dict(
        slug="nhatrang", name="나트랑", spot="나트랑 해변", full="나트랑 해변", en="Nha Trang Beach",
        country="베트남", flag="🇻🇳", area="중부 베트남", lat=12.2388, lon=109.1967, tz="Asia/Ho_Chi_Minh",
        title="나트랑 해변 실시간 라이브 캠 · 현재 날씨와 옷차림",
        desc="나트랑 해변과 오세아누스 앞 바다 라이브 캠 2곳. 지금 나트랑 기온·풍속·파도, 해수욕 시기 판단, 월별 평균 기온표를 한 화면에서 확인하세요.",
        lead="나트랑 해변과 오세아누스 쪽 바다를 실시간으로 봅니다. 나트랑은 6km 해변이 시내 바로 앞에 붙어 있어 호텔에서 걸어서 바다로 나갈 수 있습니다.",
        scene="카메라는 백사장과 파도, 해변 산책로를 비춥니다. 파도가 높은 날에는 해수욕 금지 깃발이 서고 사람이 물에 들어가지 않습니다.",
        climate="나트랑은 1~8월이 건기로 맑고 9~12월에 비가 많습니다. 연중 25~33도라 수영하기 좋은 시기가 깁니다.",
        wear_note="나트랑은 해변 일정이 중심입니다. 수영복 위에 걸칠 얇은 셔츠와 슬리퍼를 챙기세요.",
        tips=[
            ("빈펄 케이블카", "혼째섬까지 이어지는 케이블카로 바다 위를 가로지릅니다. 오후보다 오전이 덜 붐빕니다."),
            ("해변 산책", "산책로는 아침 5시부터 조깅하는 사람으로 채워집니다. 낮 12~3시는 햇빛이 가장 강합니다."),
            ("우기 대비", "9~12월은 파도가 높아 해수욕이 제한될 수 있습니다. 이 시기엔 시내 일정과 마사지를 함께 보세요."),
        ],
        cams=["vn-nhatrang-oceanus", "vn-nhatrang-beach"],
        related=["danang", "bangkok", "singapore", "hongkong"],
    ),
    dict(
        slug="bangkok", name="방콕", spot="수쿰빗", full="방콕 수쿰빗", en="Sukhumvit, Bangkok",
        country="태국", flag="🇹🇭", area="방콕", lat=13.744, lon=100.551, tz="Asia/Bangkok",
        title="방콕 실시간 라이브 캠 · 현재 날씨와 옷차림(우기·건기)",
        desc="방콕 수쿰빗 거리 라이브 캠. 지금 방콕 기온·습도·강수, 사원 복장까지 고려한 옷차림, 2025년 월별 평균 기온과 강수량을 확인하세요.",
        lead="방콕 수쿰빗 거리를 실시간으로 봅니다. 방콕은 3~5월에 40도 가까이 오르는 날이 있어, 여행 시기에 따라 준비물이 완전히 달라집니다. 지금 기온을 먼저 확인하세요.",
        scene="카메라는 수쿰빗 대로변과 보행자 거리를 비춥니다. 우기 오후에는 갑자기 물이 쏟아져 보행자가 건물 처마 아래로 몰립니다.",
        climate="방콕은 3~5월이 가장 덥고 5~10월이 우기, 11~2월이 건기로 선선합니다. 우기라도 비는 대개 오후에 1~2시간 몰려 내립니다.",
        wear_note="방콕은 사원 방문 시 어깨와 무릎을 가려야 합니다. 반팔 위에 걸칠 얇은 긴팔 셔츠가 사실상 필수입니다.",
        tips=[
            ("사원 복장", "왓아룬·왓포 같은 사원은 어깨와 무릎 노출을 금지합니다. 반바지나 민소매면 입장이 막힙니다."),
            ("짜뚜짝 시장", "주말에만 열리는 시장으로 오전 9시~오후 6시에 운영합니다. 더위를 피하려면 문 열 때 들어가세요."),
            ("이동", "BTS와 MRT가 냉방이 잘 되어 더운 날엔 차보다 편합니다. 툭툭은 짧은 구간만 이용하세요."),
        ],
        cams=["ap-bangkok"],
        related=["singapore", "danang", "nhatrang", "hongkong"],
    ),
    dict(
        slug="singapore", name="싱가포르", spot="마리나베이", full="싱가포르 마리나베이", en="Marina Bay, Singapore",
        country="싱가포르", flag="🇸🇬", area="싱가포르", lat=1.283, lon=103.851, tz="Asia/Singapore",
        title="싱가포르 마리나베이 실시간 라이브 캠 · 현재 날씨",
        desc="싱가포르 다운타운과 마리나베이 라이브 캠. 지금 싱가포르 기온·습도·강수와 오후 소나기 여부, 옷차림, 2025년 월별 평균 기온표를 확인하세요.",
        lead="싱가포르 다운타운과 마리나베이 방향을 실시간으로 봅니다. 싱가포르는 1년 내내 25~32도라, 계절보다 지금 비가 오는지가 중요합니다. 이 화면으로 하늘 상태를 먼저 보세요.",
        scene="카메라는 다운타운 고층 빌딩과 마리나베이 방향을 비춥니다. 오후 스콜이 오기 전에는 하늘이 낮게 깔리고, 비가 그치면 금방 맑아집니다.",
        climate="싱가포르는 연중 25~32도로 같고 11~1월 북동 몬순에 비가 많습니다. 오후 스콜이 잦아 우산은 계절과 무관하게 필요합니다.",
        wear_note="싱가포르는 습도가 높고 실내 냉방이 강합니다. 반팔·반바지에 얇은 겉옷 하나를 더 챙기세요.",
        tips=[
            ("마리나베이 쇼", "스펙트라 라이트 쇼는 매일 저녁 8시와 9시에 열립니다. 무료이고 15분 정도입니다."),
            ("MRT", "공항에서 시내까지 MRT로 40분 안쪽입니다. 교통카드는 편의점에서 충전합니다."),
            ("오후 소나기", "비는 대개 30분~1시간이면 그칩니다. 일정을 바꾸지 말고 근처 건물에서 기다리세요."),
        ],
        cams=["sg-downtown"],
        related=["bangkok", "hongkong", "taipei", "bali"],
    ),
    dict(
        slug="cebu", name="세부", spot="모알보알", full="세부 모알보알", en="Moalboal, Cebu",
        country="필리핀", flag="🇵🇭", area="세부", lat=10.3157, lon=123.8854, tz="Asia/Manila",
        title="세부 모알보알 실시간 라이브 캠 · 현재 날씨와 옷차림",
        desc="세부 모알보알 해변 라이브 캠. 지금 세부 기온·바람·강수, 스노클링 준비물과 옷차림, 2025년 월별 평균 기온표를 한 화면에서 확인하세요.",
        lead="세부 모알보알 해변을 실시간으로 봅니다. 모알보알은 세부 시내에서 남서쪽으로 70km 떨어진 해변 마을로, 정어리 떼와 바다거북을 보러 오는 곳입니다.",
        scene="카메라는 모알보알 해변과 앞바다를 비춥니다. 파도가 잔잔한 날에는 배를 타고 나가는 사람이 많고, 비가 오면 바다색이 탁해집니다.",
        climate="세부는 12~5월이 건기로 맑고 6~11월에 비와 태풍이 몰립니다. 연중 25~33도입니다.",
        wear_note="세부는 해변과 배 위 일정이 많습니다. 방수 가방과 래시가드, 아쿠아슈즈가 유용합니다.",
        tips=[
            ("모알보알", "해안에서 바로 스노클링이 가능한 지점이 있습니다. 정어리 떼는 오전에 더 가까이 옵니다."),
            ("이동 시간", "세부 공항에서 시내까지 차로 30분~1시간, 모알보알까지는 다시 2~3시간 걸립니다."),
            ("태풍", "6~11월 태풍 시즌에는 배편이 취소되기 쉽습니다. 섬 일정은 앞뒤로 여유를 두세요."),
        ],
        cams=["ph-moalboal"],
        related=["bali", "singapore", "hongkong", "danang"],
    ),
    dict(
        slug="bali", name="발리", spot="짐바란·바투르", full="발리 짐바란", en="Jimbaran, Bali",
        country="인도네시아", flag="🇮🇩", area="발리", lat=-8.7963, lon=115.176, tz="Asia/Makassar",
        title="발리 짐바란·바투르 실시간 라이브 캠 · 현재 날씨",
        desc="발리 짐바란 해변과 바투르 화산 라이브 캠 2곳. 지진·화산이 아닌 지금 발리 날씨와 일몰, 우기 대비 옷차림, 월별 평균 기온표를 확인하세요.",
        lead="발리 짐바란 해변과 바투르 화산을 실시간으로 봅니다. 발리는 같은 섬에서도 남부 해변과 우붓 산간의 날씨가 다릅니다. 두 화면을 같이 보면 일정을 어디에 둘지 정하기 쉽습니다.",
        scene="카메라는 짐바란 앞바다와 부킷 언덕, 바투르 화산과 호수를 비춥니다. 해질 무렵에는 해변 카페 불빛이 켜집니다.",
        climate="발리는 4~10월이 건기로 맑고 11~3월이 우기입니다. 낮은 30도 안팎이지만 우붓 산간은 밤에 20도 아래로 떨어집니다.",
        wear_note="발리는 해변과 사원이 함께 있습니다. 사원용 사롱은 대개 빌려주지만 얇은 긴바지를 챙기면 편합니다.",
        tips=[
            ("짐바란", "석양이 유명한 해변입니다. 일몰 30분 전에 도착하면 자리를 잡기 좋습니다."),
            ("바투르 화산", "킨타마니에서 화산과 호수를 봅니다. 새벽 트레킹은 별도 가이드가 필요합니다."),
            ("우기", "11~3월은 오후 소나기가 잦습니다. 오전에 해변, 오후에 우붓 실내 일정으로 짜세요."),
        ],
        cams=["id-bali-jimbaran", "id-bali-batur"],
        related=["singapore", "cebu", "hongkong", "bangkok"],
    ),
    dict(
        slug="paris", name="파리", spot="에펠탑", full="파리 에펠탑", en="Eiffel Tower, Paris",
        country="프랑스", flag="🇫🇷", area="파리", lat=48.8584, lon=2.2945, tz="Europe/Paris",
        title="파리 에펠탑 실시간 라이브 캠 · 현재 날씨와 옷차림",
        desc="파리 에펠탑과 사크레쾨르 라이브 캠 2곳. 지금 파리 기온·바람·하늘 상태, 초겨울 옷차림, 2025년 월별 평균 기온표를 한 화면에서 확인하세요.",
        lead="파리 에펠탑과 사크레쾨르를 실시간으로 봅니다. 파리는 흐린 날이 많아 영상으로 지금 하늘을 보는 것이 예보보다 직관적입니다. 아래 기온으로 겉옷을 정하세요.",
        scene="카메라는 에펠탑 아래 샹드마르스와 센강, 사크레쾨르 언덕을 비춥니다. 해가 진 뒤 정각에는 탑에 반짝이는 조명이 5분간 켜집니다.",
        climate="파리는 6~8월이 가장 따뜻하고 1~2월은 1~8도입니다. 비는 계절을 가리지 않고 짧게 자주 내립니다.",
        wear_note="파리는 아침과 낮 기온차가 큽니다. 얇은 니트에 코트나 재킷을 겹치는 쪽이 편합니다.",
        tips=[
            ("에펠탑 야경", "해가 진 뒤 매시 정각에 5분간 반짝이는 조명이 켜집니다. 샤요궁 쪽에서 보는 각도가 가장 좋습니다."),
            ("미술관", "루브르와 오르세는 온라인 예약이 필수에 가깝습니다. 휴관일을 미리 확인하세요."),
            ("소매치기", "지하철과 관광지에서 소매치기가 많습니다. 가방은 몸 앞으로, 휴대폰은 손에 들고 다니지 마세요."),
        ],
        cams=["eu-eiffel", "eu-sacrecoeur"],
        related=["london", "rome", "newyork", "losangeles"],
    ),
    dict(
        slug="london", name="런던", spot="런던 브리지", full="런던 브리지", en="London Bridge",
        country="영국", flag="🇬🇧", area="런던", lat=51.5055, lon=-0.09, tz="Europe/London",
        title="런던 브리지 실시간 라이브 캠 · 현재 날씨와 옷차림",
        desc="런던 브리지·템스강과 애비 로드 라이브 캠 2곳. 지금 런던 기온·바람·비 여부, 겨울 옷차림, 2025년 월별 평균 기온표를 한 화면에서 확인하세요.",
        lead="런던 브리지와 템스강, 애비 로드를 실시간으로 봅니다. 런던은 하루에 비와 햇빛이 여러 번 바뀌어서, 지금 하늘을 보는 것이 옷 준비에 가장 정확합니다.",
        scene="카메라는 런던 브리지와 템스강, 타워 브리지 방향과 애비 로드 횡단보도를 비춥니다. 비가 오면 우산보다 후드를 쓴 사람이 눈에 띕니다.",
        climate="런던은 7~8월이 20~25도로 가장 따뜻하고 1~2월은 2~8도입니다. 비는 강하지 않지만 자주 오고, 겨울에는 오후 4시면 어두워집니다.",
        wear_note="런던은 우산보다 후드나 방수 재킷이 실용적입니다. 바람이 있어 체감이 낮습니다.",
        tips=[
            ("이동", "지하철과 버스는 컨택리스 카드로 바로 탑니다. 출퇴근 시간대는 붐비니 피하는 편이 좋습니다."),
            ("무료 박물관", "대영박물관·테이트모던·내셔널갤러리는 상설전이 무료입니다. 비 오는 날 일정으로 넣기 좋습니다."),
            ("겨울 해", "12월 런던은 오후 4시 전에 해가 집니다. 야외 일정은 오전에 몰아 넣으세요."),
        ],
        cams=["eu-londonbridge", "eu-abbeyroad"],
        related=["paris", "rome", "newyork", "losangeles"],
    ),
    dict(
        slug="rome", name="로마", spot="피아자 베네치아", full="로마 피아자 베네치아", en="Piazza Venezia, Rome",
        country="이탈리아", flag="🇮🇹", area="로마", lat=41.896, lon=12.4824, tz="Europe/Rome",
        title="로마 실시간 라이브 캠 · 현재 날씨와 옷차림(성 베드로·바티칸)",
        desc="로마 피아자 베네치아·성 베드로 대성당·몬테 마리오 전망 라이브 캠 4곳. 지금 로마 기온과 더위, 옷차림, 2025년 월별 평균 기온표를 확인하세요.",
        lead="로마 피아자 베네치아와 성 베드로 대성당, 몬테 마리오 전망을 실시간으로 봅니다. 로마는 7~8월 낮에 35도를 넘고 그늘이 적어, 방문 시간대를 정하는 게 중요합니다.",
        scene="카메라는 피아자 베네치아 광장과 성 베드로 대성당, 도시 지붕 위 전망을 비춥니다. 여름 오후에는 광장이 뜨겁게 달아올라 그늘로 사람이 몰립니다.",
        climate="로마는 6~8월이 덥고 건조하며 12~2월은 5~13도입니다. 비는 주로 겨울과 봄에 몰립니다.",
        wear_note="로마는 돌바닥이 많습니다. 쿠션이 있는 신발과 모자, 물병을 챙기세요.",
        tips=[
            ("바티칸", "성 베드로 대성당과 바티칸 박물관은 줄이 깁니다. 박물관은 오전 일찍 예약하는 편이 좋습니다."),
            ("여름 더위", "7~8월 오후 1~4시는 광장에 그늘이 거의 없습니다. 이 시간엔 교회나 박물관 안으로 피하세요."),
            ("무료 급수", "로마 시내에는 무료 음수대(나소니)가 많습니다. 물병을 들고 다니면 물값을 아낄 수 있습니다."),
        ],
        cams=["it-rome-venezia", "it-rome-stpeter", "it-rome-monte-mario", "it-rome-vatican360"],
        related=["paris", "london", "newyork", "losangeles"],
    ),
    dict(
        slug="newyork", name="뉴욕", spot="타임스퀘어", full="뉴욕 타임스퀘어", en="Times Square, New York",
        country="미국", flag="🇺🇸", area="뉴욕", lat=40.758, lon=-73.9855, tz="America/New_York",
        title="뉴욕 타임스퀘어 실시간 라이브 캠 · 현재 날씨와 옷차림",
        desc="뉴욕 타임스퀘어 라이브 캠. 지금 뉴욕 기온·체감온도·풍속, 한파 대비 옷차림, 2025년 월별 평균 기온표를 한 화면에서 확인하세요.",
        lead="뉴욕 타임스퀘어를 실시간으로 봅니다. 타임스퀘어 화면은 낮과 밤, 비 오는 날의 차이가 뚜렷해 지금 뉴욕의 분위기를 그대로 보여줍니다. 아래 기온으로 겨울 코트 두께를 정하세요.",
        scene="카메라는 타임스퀘어 전광판과 브로드웨이 보행자 구역을 비춥니다. 비나 눈이 오면 우산과 방수 점퍼를 쓴 사람이 늘고, 밤에는 전광판 불빛이 거리 전체를 밝힙니다.",
        climate="뉴욕은 7~8월이 덥고 습하며 1~2월은 영하로 떨어집니다. 눈은 12~3월에 몇 차례 크게 내립니다.",
        wear_note="뉴욕 겨울은 바람이 강해 체감이 더 낮습니다. 패딩과 목도리, 장갑을 준비하세요.",
        tips=[
            ("이동", "지하철이 24시간 운행합니다. 거리 블록이 길어 편한 신발이 중요합니다."),
            ("공연", "브로드웨이 뮤지컬은 당일 할인 부스(TKTS)를 이용하면 표를 싸게 살 수 있습니다."),
            ("눈", "폭설이 오면 항공편이 지연됩니다. 겨울 여행은 출발 전 항공사 알림을 켜 두세요."),
        ],
        cams=["us-timessquare"],
        related=["losangeles", "london", "paris", "rome"],
    ),
    dict(
        slug="losangeles", name="LA", spot="할리우드·해변", full="LA 할리우드·샌타모니카", en="Los Angeles",
        country="미국", flag="🇺🇸", area="캘리포니아", lat=34.1016, lon=-118.3267, tz="America/Los_Angeles",
        title="LA 실시간 라이브 캠 · 할리우드·샌타모니카 날씨와 옷차림",
        desc="LA 할리우드와 샌타모니카 해변·베니스 비치 라이브 캠 3곳. 지금 LA 기온과 해변 바람, 옷차림, 2025년 월별 평균 기온표를 한 화면에서 확인하세요.",
        lead="LA 할리우드 거리와 샌타모니카 해변, 베니스 비치 보드워크를 실시간으로 봅니다. LA는 해변과 시내 기온이 10도 이상 차이 날 수 있어, 어디로 가는지에 따라 옷이 달라집니다.",
        scene="카메라는 할리우드 대로와 샌타모니카 부두, 베니스 비치 보드워크를 비춥니다. 저녁에는 해변에 안개가 끼고 부두 조명이 켜집니다.",
        climate="LA는 5~10월이 건조하고 맑으며 11~3월에 비가 몰립니다. 여름 낮은 28~32도지만 아침저녁은 선선합니다.",
        wear_note="샌타모니카는 저녁에 바람이 차갑습니다. 반팔 위에 겉옷을 하나 두세요.",
        tips=[
            ("해변", "샌타모니카 부두에서 베니스 비치까지 해변 길로 40분 걸립니다. 자전거 대여가 더 빠릅니다."),
            ("이동", "LA는 대중교통보다 차가 기본입니다. 렌터카가 없다면 이동 시간을 넉넉히 잡으세요."),
            ("산불 연기", "여름~가을 산불 연기로 하늘이 뿌옇게 되는 날이 있습니다. 이 화면의 하늘색을 보면 바로 알 수 있습니다."),
        ],
        cams=["us-la-hollywood", "us-santa-monica", "us-venice-beach"],
        related=["newyork", "paris", "london", "rome"],
    ),
]

CITY_BY_SLUG = {c["slug"]: c for c in CITIES}

# ─────────────────────────── 공통 조각 ───────────────────────────
CAT_LABEL = {"street": "관광지·거리", "traffic": "도로·교통", "nature": "해변·스키장·산"}
SRC_LABEL = {"broadcaster": "방송사", "public": "공공·지자체", "webcam": "웹캠 운영사",
             "local": "현지 운영", "creator": "현지 크리에이터"}

HEAD = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, viewport-fit=cover">
<title>{title} | 날씨노트</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{base}{path}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:type" content="website">
<meta property="og:site_name" content="날씨노트">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{base}{path}">
<meta property="og:image" content="{ogimg}">
<meta property="og:locale" content="ko_KR">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{ogimg}">
<meta name="theme-color" content="#ece6d8">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Ctext y='.9em' font-size='90'%3E%F0%9F%8C%8D%3C/text%3E%3C/svg%3E">
<link rel="preconnect" href="https://i.ytimg.com">
<link rel="preconnect" href="https://api.open-meteo.com">
<link rel="stylesheet" href="../assets/style.css?v={asset_v}">
<link rel="stylesheet" href="../assets/city.css?v={asset_v}">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<link rel="stylesheet" href="../assets/notebook-city.css?v={asset_v}">
<script type="application/ld+json">{jsonld}</script>
</head>
<body>
<header class="top">
  <div class="wrap top-inner">
    <a class="brand" href="/">
      <span class="brand-mark" aria-hidden="true">🌍</span>
      <span class="brand-text"><strong>날씨노트</strong><small>도시 라이브 캠 × 현지 날씨</small></span>
    </a>
    <nav class="head-links">
      <a href="/city/">도시 20곳</a>
      <a href="/">전체 캠 지도</a>
    </nav>
  </div>
</header>
"""

FOOT = """<footer class="foot">
  <div class="wrap">
    <p class="foot-top"><strong>날씨노트</strong> · 20개 도시 라이브 캠과 현지 날씨·옷차림</p>
    <p>날씨 데이터 <a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo</a> (CC BY 4.0) · 영상은 각 제공 채널의 YouTube 공식 임베드 · 임베드가 막힌 공공 CCTV는 공식 페이지로 연결합니다.</p>
    <p class="foot-links">
      <a href="/">전체 캠</a> <span aria-hidden="true">·</span>
      <a href="/city/">도시 20곳</a> <span aria-hidden="true">·</span>
      <a href="/about/">소개</a> <span aria-hidden="true">·</span>
      <a href="/privacy/">개인정보처리방침</a> <span aria-hidden="true">·</span>
      <a href="/terms/">이용약관 · 영상 권리</a> <span aria-hidden="true">·</span>
      <a href="/contact/">문의 · 제보</a>
    </p>
    <p class="foot-note">영상의 저작권은 각 제공기관·채널에 있습니다. 본 사이트는 영상을 저장하거나 재배포하지 않습니다. 권리자 요청 시 즉시 목록에서 내립니다.</p>
  </div>
</footer>
"""


def esc(s):
    return html.escape(str(s), quote=True)


def climate_table(city):
    rows = CLIM[city["slug"]]
    out = []
    for r in rows:
        mean = (r["tmax"] + r["tmin"]) / 2
        out.append(
            f'<tr data-m="{r["m"]}"><th scope="row">{r["m"]}월</th>'
            f'<td>{r["tmax"]:g}°</td><td>{r["tmin"]:g}°</td><td>{mean:.1f}°</td>'
            f'<td>{r["pr"]:g}mm</td></tr>'
        )
    return "\n".join(out)


def month_band(city):
    rows = CLIM[city["slug"]]
    r = rows[BUILD_MONTH - 1]
    return band_for((r["tmax"] + r["tmin"]) / 2)


def cam_card(cam, city, first=False):
    if cam.get("mode") == "external":
        return f"""      <article class="cam-card">
        <div class="cam-thumb is-ext"><span>🔗 공식 페이지에서 직접 확인하는 항목입니다</span></div>
        <div class="cam-body">
          <h3>{esc(cam['name'])}</h3>
          <p class="cam-sub">{city['flag']} {esc(cam['country'])} · {esc(cam['provider'])}</p>
          <p class="cam-note">{esc(cam.get('note', ''))}</p>
          <a class="btn btn-primary" href="{esc(cam['url'])}" target="_blank" rel="noopener">공식 라이브 바로가기 ↗</a>
        </div>
      </article>"""
    yt = cam["yt"]
    return f"""      <article class="cam-card" data-yt="{yt}">
        <button type="button" class="cam-thumb" data-play="{yt}" aria-label="{esc(cam['name'])} 라이브 재생">
          <img src="https://i.ytimg.com/vi/{yt}/hqdefault.jpg" alt="{esc(cam['name'])} 라이브 화면 미리보기" loading="lazy" decoding="async" width="480" height="360">
          <span class="play" aria-hidden="true"><span>▶</span></span>
          <span class="cat-tag">{CAT_LABEL.get(cam.get('cat'), '')}</span>
          <span class="src-tag">{SRC_LABEL.get(cam.get('src'), '제공기관')}</span>
        </button>
        <div class="cam-body">
          <h3>{esc(cam['name'])}</h3>
          <p class="cam-sub">{city['flag']} {esc(cam['country'])} · {esc(cam['provider'])}</p>
          <p class="cam-note">{esc(cam.get('note', ''))}</p>
          <p class="cam-actions">
            <button type="button" class="btn btn-primary" data-play="{yt}">영상 재생</button>
            <a class="btn btn-ghost" href="https://www.youtube.com/watch?v={yt}" target="_blank" rel="noopener">원본 ↗</a>
          </p>
        </div>
      </article>"""


def aff_block(city):
    b = month_band(city)
    kw = b["keyword"]
    url = "https://www.coupang.com/np/search?q=" + quote_kr(kw)
    r = CLIM[city["slug"]][BUILD_MONTH - 1]
    return f"""    <aside class="aff-card" aria-label="기온별 준비물">
      <p class="aff-eyebrow">기온에 맞춘 준비물</p>
      <p class="aff-rec" id="aff-rec">{BUILD_MONTH}월 {city['name']}{josa_neun(city['name'])} 낮 최고 <b>{r['tmax']:g}°</b>, 아침 <b>{r['tmin']:g}°</b> 안팍입니다. <b>{b['short']}</b>이 어울리는 구간입니다.</p>
      <a class="aff-btn" id="aff-link" href="{url}" target="_blank" rel="sponsored nofollow noopener">{kw} 검색 ↗</a>
      <p class="aff-note">이 포스팅은 쿠팡 파트너스 활동의 일환으로, 이에 따른 일정액의 수수료를 제공받습니다.</p>
    </aside>"""


def josa_neun(word):
    """받침 유무에 따라 '은'/'는' 선택"""
    w = (word or "").strip()
    if not w:
        return "은"
    last = w[-1]
    o = ord(last)
    if 0xAC00 <= o <= 0xD7A3:
        return "은" if (o - 0xAC00) % 28 else "는"
    return "은"


def book_block(city):
    """세시간전(아고다·클룩) + 마이리얼트립 직접 제휴 — 도시별 예약 카드 3칸"""
    hotel_cid, act_cid, act_name, act_desc = BOOK[city["slug"]]
    mrt_code, mrt_name, mrt_desc = MRT[city["slug"]]
    name = city["name"]
    return f"""    <h2>{esc(name)} 숙소·투어·티켓 예약</h2>
    <p class="body-copy">지금 확인한 날씨와 인파를 기준으로 숙소를 정하거나, 현지 투어·입장권을 미리 잡아 둘 수 있습니다. 아래 링크는 모두 제휴 링크이고, 예약이 이뤄지면 이 사이트가 일정 수수료를 받습니다. 결제 금액은 달라지지 않습니다.</p>
    <div class="book-grid">
      <a class="book-card" href="https://3ha.in/r/{hotel_cid}" target="_blank" rel="sponsored noopener">
        <span class="book-tag">숙소</span>
        <b>{esc(name)} 호텔 최저가 비교</b>
        <span>아고다에서 날짜별 요금과 후기를 함께 봅니다.</span>
      </a>
      <a class="book-card" href="https://3ha.in/r/{act_cid}" target="_blank" rel="sponsored noopener">
        <span class="book-tag">액티비티</span>
        <b>{esc(act_name)}</b>
        <span>{esc(act_desc)}</span>
      </a>
      <a class="book-card" href="https://myrealt.rip/{mrt_code}" target="_blank" rel="sponsored noopener">
        <span class="book-tag">투어·티켓</span>
        <b>{esc(mrt_name)}</b>
        <span>{esc(mrt_desc)}</span>
      </a>
    </div>
    <p class="aff-note">이 페이지에는 제휴 마케팅 활동의 일환으로 수수료를 제공받는 링크가 포함되어 있습니다. 숙소·투어 예약과 결제는 아고다·클룩·마이리얼트립에서 이뤄집니다.</p>"""


def quote_kr(s):
    from urllib.parse import quote
    return quote(s, safe="")


def build_city(city):
    slug = city["slug"]
    path = f"/city/{slug}.html"
    cams = [CAMS[i] for i in city["cams"]]
    first_yt = next((c["yt"] for c in cams if c.get("yt")), None)
    ogimg = f"https://i.ytimg.com/vi/{first_yt}/hqdefault.jpg" if first_yt else "https://i.ytimg.com/vi/L6wO1-U2RTY/hqdefault.jpg"

    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": BASE + path + "#page",
                "url": BASE + path,
                "name": city["title"],
                "description": city["desc"],
                "inLanguage": "ko",
                "isPartOf": {"@type": "WebSite", "name": "날씨노트", "url": BASE + "/"},
                "about": {"@type": "Place", "name": city["full"],
                          "address": {"@type": "PostalAddress", "addressCountry": city["country"]}},
                "dateModified": TODAY,
                "primaryImageOfPage": {"@type": "ImageObject", "url": ogimg},
            },
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "날씨노트", "item": BASE + "/"},
                    {"@type": "ListItem", "position": 2, "name": "도시별 라이브 캠", "item": BASE + "/city/"},
                    {"@type": "ListItem", "position": 3, "name": city["full"], "item": BASE + path},
                ],
            },
        ],
    }, ensure_ascii=False)

    related = "".join(
        f'<a class="rel-card" href="/city/{r}.html">{CITY_BY_SLUG[r]["flag"]} '
        f'<b>{CITY_BY_SLUG[r]["full"]}</b><span>{CITY_BY_SLUG[r]["en"]}</span></a>'
        for r in city["related"]
    )
    tips = "".join(
        f'        <article class="tip"><h3>{esc(h)}</h3><p>{esc(p)}</p></article>\n'
        for h, p in city["tips"]
    )
    cam_html = "\n".join(cam_card(c, city, i == 0) for i, c in enumerate(cams))

    body = f"""{HEAD.format(title=city['title'], desc=city['desc'], base=BASE, path=path, ogimg=ogimg, jsonld=jsonld, asset_v=ASSET_V)}
<main class="wrap city-main">
  <nav class="crumbs" aria-label="위치">
    <a href="/">날씨노트</a> <span aria-hidden="true">›</span>
    <a href="/city/">도시 20곳</a> <span aria-hidden="true">›</span>
    <b>{esc(city['full'])}</b>
  </nav>

  <section class="city-hero">
    <p class="eyebrow">{city['flag']} {esc(city['country'])} · {esc(city['area'])} · {esc(city['en'])}</p>
    <h1>{esc(city['name'])} {esc(city['spot'])} 실시간 라이브 캠 · 현재 날씨</h1>
    <p class="lead">{esc(city['lead'])}</p>

    <div class="now-card" id="now-card" aria-live="polite">
      <div class="now-main">
        <span class="now-temp" id="now-temp">–</span>
        <span class="now-desc" id="now-desc">날씨 불러오는 중…</span>
      </div>
      <dl class="now-facts">
        <div><dt>체감</dt><dd id="now-feels">–</dd></div>
        <div><dt>오늘 최고/최저</dt><dd id="now-range">–</dd></div>
        <div><dt>풍속</dt><dd id="now-wind">–</dd></div>
        <div><dt>습도</dt><dd id="now-hum">–</dd></div>
        <div><dt>현지 시각</dt><dd id="now-time">–</dd></div>
        <div><dt>좌표</dt><dd>{city['lat']:.4f}, {city['lon']:.4f}</dd></div>
      </dl>
      <p class="now-stamp" id="now-stamp">Open-Meteo 실시간 · 기온은 {esc(city['spot'])} 기준</p>
    </div>
  </section>

  <section class="section outfit-sec" id="outfit">
    <h2>지금 {esc(city['name'])} 옷차림</h2>
    <div class="outfit-now" id="outfit-now">
      <p class="outfit-line"><span class="outfit-emoji" id="outfit-emoji">🧥</span>
      <span id="outfit-text">현재 기온을 불러오면 지금 입기 좋은 옷을 알려드립니다.</span></p>
      <p class="outfit-sub" id="outfit-sub"></p>
    </div>
    <p class="body-copy">{esc(city['wear_note'])}</p>
    <div class="table-wrap">
      <table class="band-table">
        <caption>기온대별 옷차림 기준표 (기상청 기준)</caption>
        <thead><tr><th scope="col">기온</th><th scope="col">옷차림</th></tr></thead>
        <tbody>
          <tr data-band="28"><th scope="row">28°C 이상</th><td>민소매 · 반팔 · 반바지 · 린넨 소재</td></tr>
          <tr data-band="23"><th scope="row">23~27°C</th><td>반팔 · 얇은 셔츠 · 반바지 · 면바지</td></tr>
          <tr data-band="20"><th scope="row">20~22°C</th><td>얇은 가디건 · 긴팔 · 면바지 · 청바지</td></tr>
          <tr data-band="17"><th scope="row">17~19°C</th><td>얇은 니트 · 맨투맨 · 가디건 · 청바지</td></tr>
          <tr data-band="12"><th scope="row">12~16°C</th><td>자켓 · 가디건 · 야상 · 스타킹 · 기모 바지</td></tr>
          <tr data-band="9"><th scope="row">9~11°C</th><td>트렌치코트 · 야상 · 점퍼 · 기모 바지</td></tr>
          <tr data-band="5"><th scope="row">5~8°C</th><td>울 코트 · 히트텍 · 가죽자켓 · 기모 바지</td></tr>
          <tr data-band="-99"><th scope="row">4°C 이하</th><td>패딩 · 두꺼운 코트 · 목도리 · 장갑 · 핫팩</td></tr>
        </tbody>
      </table>
    </div>
  </section>

  <section class="section" id="cams">
    <h2>{esc(city['name'])} 라이브 캠 {len(cams)}곳</h2>
    <p class="body-copy">{esc(city['scene'])}</p>
    <div class="cam-grid">
{cam_html}
    </div>
    <p class="legal-note">모든 영상은 제공 채널이 임베드를 허용한 <b>공식 YouTube 라이브</b>를 youtube-nocookie 플레이어로 재생합니다. 사이트는 영상을 저장·녹화·재송출하지 않으며, 권리자 요청 시 즉시 목록에서 내립니다.</p>
  </section>

  <section class="section" id="climate">
    <h2>{esc(city['name'])} 월별 평균 기온과 강수</h2>
    <p class="body-copy">{esc(city['climate'])}</p>
    <div class="table-wrap">
      <table class="climate-table">
        <caption>2025년 일별 실측(Open-Meteo 재분석) 월평균 · 오늘 월은 강조 표시</caption>
        <thead><tr><th scope="col">월</th><th scope="col">평균 최고</th><th scope="col">평균 최저</th><th scope="col">일평균</th><th scope="col">강수 합계</th></tr></thead>
        <tbody>
{climate_table(city)}
        </tbody>
      </table>
    </div>
    <p class="legal-note">표의 값은 관측 지점 기준이며, 실제 거리 체감 온도는 그늘·바람·해발에 따라 달라집니다.</p>
  </section>

  <section class="section" id="tips">
    <h2>{esc(city['name'])} 여행 전에 확인할 것</h2>
    <div class="tips">
{tips}    </div>
  </section>

  <section class="section" id="book">
{book_block(city)}
  </section>

  <section class="section" id="gear">
{aff_block(city)}
  </section>

  <section class="section" id="related">
    <h2>비슷한 시기에 볼 만한 도시</h2>
    <div class="rel-grid">{related}</div>
    <p class="more-link"><a href="/city/">도시 20곳 전체 보기 →</a></p>
  </section>
</main>

{FOOT}
<script>window.CITY = {json.dumps({"slug": slug, "name": city["name"], "spot": city["spot"], "lat": city["lat"], "lon": city["lon"], "tz": city["tz"]}, ensure_ascii=False)};</script>
<script src="../assets/city.js?v={asset_v}"></script>
</body>
</html>
"""
    return path, body


def build_index():
    cards = []
    for c in CITIES:
        rows = CLIM[c["slug"]]
        r = rows[BUILD_MONTH - 1]
        cards.append(
            f'      <a class="city-card" href="/city/{c["slug"]}.html">'
            f'<span class="cc-flag" aria-hidden="true">{c["flag"]}</span>'
            f'<span class="cc-body"><b>{c["full"]}</b><small>{c["en"]}</small>'
            f'<span class="cc-temp">12월 평균 {(r["tmax"] + r["tmin"]) / 2:.0f}° · 최고 {r["tmax"]:g}°</span></span>'
            f'<span class="cc-go" aria-hidden="true">→</span></a>'
        )
    desc = "도쿄·오사카·후쿠오카·삿포로·교토·오키나와·가나자와·타이베이·홍콩·다낭·나트랑·방콕·싱가포르·세부·발리·파리·런던·로마·뉴욕·LA 20곳의 실시간 라이브 캠과 현지 날씨·옷차림을 도시별로 정리했습니다."
    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "CollectionPage", "url": BASE + "/city/", "name": "도시별 실시간 라이브 캠 20곳",
             "description": desc, "inLanguage": "ko",
             "isPartOf": {"@type": "WebSite", "name": "날씨노트", "url": BASE + "/"}},
            {"@type": "ItemList", "numberOfItems": len(CITIES), "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "name": c["full"],
                 "url": f"{BASE}/city/{c['slug']}.html"} for i, c in enumerate(CITIES)]},
        ],
    }, ensure_ascii=False)
    body = f"""{HEAD.format(title="도시별 실시간 라이브 캠 20곳 · 날씨와 옷차림", desc=desc, base=BASE, path="/city/", ogimg="https://i.ytimg.com/vi/L6wO1-U2RTY/hqdefault.jpg", jsonld=jsonld, asset_v=ASSET_V)}
<main class="wrap city-main">
  <nav class="crumbs" aria-label="위치"><a href="/">날씨노트</a> <span aria-hidden="true">›</span> <b>도시 20곳</b></nav>
  <section class="city-hero">
    <p class="eyebrow">인기 여행지 20곳</p>
    <h1>도시별 실시간 라이브 캠과 현재 날씨</h1>
    <p class="lead">{esc(desc)} 도시를 고르면 그 도시의 캠·날씨·기온별 옷차림·월별 평균 기온표를 한 화면에서 볼 수 있습니다.</p>
  </section>
  <section class="section">
    <div class="city-list">
{chr(10).join(cards)}
    </div>
  </section>
  <section class="section">
    <h2>이렇게 쓰면 편합니다</h2>
    <div class="tips">
      <article class="tip"><h3>출발 전날</h3><p>도시 페이지의 라이브 캠으로 지금 하늘과 사람 옷차림을 보고, 아래 기온 카드로 겉옷 두께를 정하세요. 예보보다 현장 화면이 직관적입니다.</p></article>
      <article class="tip"><h3>여행 중</h3><p>비가 오는지, 해변이 붐비는지 화면으로 바로 확인할 수 있습니다. 미술관·실내 일정으로 바꿀지 판단할 때 쓰세요.</p></article>
      <article class="tip"><h3>옷 준비</h3><p>기온대별 옷차림 표는 기상청 기준을 그대로 옮겼습니다. 현재 기온에 맞는 줄이 자동으로 강조됩니다.</p></article>
    </div>
  </section>
</main>
{FOOT}
</body>
</html>
"""
    return "city/index.html", body


def build_sitemap():
    urls = [f"  <url><loc>{BASE}/</loc><lastmod>{TODAY}</lastmod><changefreq>daily</changefreq><priority>1.0</priority></url>",
            f"  <url><loc>{BASE}/city/</loc><lastmod>{TODAY}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>"]
    for c in CITIES:
        urls.append(f"  <url><loc>{BASE}/city/{c['slug']}.html</loc><lastmod>{TODAY}</lastmod><changefreq>daily</changefreq><priority>0.9</priority></url>")
    # 신뢰 페이지 4종(소개·개인정보처리방침·이용약관·문의) — tools/build_trust_pages.py
    for p in ("about", "privacy", "terms", "contact"):
        urls.append(f"  <url><loc>{BASE}/{p}/</loc><lastmod>{TODAY}</lastmod><changefreq>yearly</changefreq><priority>0.4</priority></url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(urls) + "\n</urlset>\n")


def main():
    written = []
    for c in CITIES:
        path, body = build_city(c)
        out = os.path.join(ROOT, path.lstrip("/"))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "w", encoding="utf-8").write(body)
        written.append(path)
    p, body = build_index()
    open(os.path.join(ROOT, p), "w", encoding="utf-8").write(body)
    written.append("/" + p)
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(build_sitemap())
    open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8").write(
        "User-agent: *\nAllow: /\n\nSitemap: " + BASE + "/sitemap.xml\nSitemap: " + BASE + "/sitemap-cities.xml\n")
    print(f"generated {len(written)} pages + sitemap.xml + robots.txt")
    for w in written:
        print(" ", w)


if __name__ == "__main__":
    main()
