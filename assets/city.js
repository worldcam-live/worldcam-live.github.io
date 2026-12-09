/* 월드캠 웨더 — 도시 페이지 로직
 * - Open-Meteo 현재 날씨(기온·체감·풍속·습도·현지 시각·오늘 최고/최저)
 * - 기온대별 옷차림 추천 + 표 행 강조
 * - 기온에 맞춘 준비물 카드(쿠팡 검색 링크) 갱신
 * - 라이브 캠 썸네일 클릭 시 YouTube 공식 임베드(youtube-nocookie) 삽입
 */
(function () {
  'use strict';

  var CITY = window.CITY;
  if (!CITY) return;

  var $ = function (s) { return document.querySelector(s); };
  var esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };

  var WMO = {
    0: ['맑음', '☀️'], 1: ['대체로 맑음', '🌤️'], 2: ['구름 조금', '⛅'], 3: ['흐림', '☁️'],
    45: ['안개', '🌫️'], 48: ['짙은 안개', '🌫️'], 51: ['약한 이슬비', '🌦️'], 53: ['이슬비', '🌦️'],
    55: ['강한 이슬비', '🌧️'], 56: ['어는 이슬비', '🌧️'], 57: ['어는 이슬비', '🌧️'],
    61: ['약한 비', '🌦️'], 63: ['비', '🌧️'], 65: ['강한 비', '🌧️'], 66: ['어는 비', '🌧️'],
    67: ['어는 비', '🌧️'], 71: ['약한 눈', '🌨️'], 73: ['눈', '🌨️'], 75: ['많은 눈', '❄️'],
    77: ['눈알갱이', '🌨️'], 80: ['소나기', '🌦️'], 81: ['소나기', '🌧️'], 82: ['호우', '⛈️'],
    85: ['눈 소나기', '🌨️'], 86: ['많은 눈 소나기', '❄️'], 95: ['뇌우', '⛈️'],
    96: ['뇌우·우박', '⛈️'], 99: ['뇌우·우박', '⛈️']
  };
  var RAIN = [51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82, 95, 96, 99];
  var SNOW = [71, 73, 75, 77, 85, 86];

  /* 기상청 기준 기온대별 옷차림 (min 이상이면 해당 구간) */
  var BANDS = [
    { min: 28, label: '한여름', emoji: '🥵', items: '민소매 · 반팔 · 반바지 · 린넨 소재', keyword: '반팔티셔츠', short: '민소매나 반팔, 통풍 잘 되는 소재' },
    { min: 23, label: '여름', emoji: '☀️', items: '반팔 · 얇은 셔츠 · 반바지 · 면바지', keyword: '반팔셔츠', short: '반팔에 얇은 셔츠 한 장' },
    { min: 20, label: '초가을·늦봄', emoji: '🌤️', items: '얇은 가디건 · 긴팔 · 면바지 · 청바지', keyword: '얇은가디건', short: '긴팔에 얇은 가디건' },
    { min: 17, label: '선선함', emoji: '🍃', items: '얇은 니트 · 맨투맨 · 가디건 · 청바지', keyword: '맨투맨', short: '얇은 니트나 맨투맨' },
    { min: 12, label: '쌀쌀함', emoji: '🧥', items: '자켓 · 가디건 · 야상 · 스타킹 · 기모 바지', keyword: '자켓', short: '자켓이나 두꺼운 가디건' },
    { min: 9, label: '늦가을·초봄', emoji: '🧣', items: '트렌치코트 · 야상 · 점퍼 · 기모 바지', keyword: '트렌치코트', short: '트렌치코트나 점퍼' },
    { min: 5, label: '겨울', emoji: '❄️', items: '울 코트 · 히트텍 · 가죽자켓 · 기모 바지', keyword: '울코트', short: '울 코트에 히트텍 안감' },
    { min: -99, label: '한파', emoji: '🥶', items: '패딩 · 두꺼운 코트 · 목도리 · 장갑 · 핫팩', keyword: '패딩', short: '패딩에 목도리·장갑까지' }
  ];

  function bandFor(t) {
    for (var i = 0; i < BANDS.length; i++) if (t >= BANDS[i].min) return BANDS[i];
    return BANDS[BANDS.length - 1];
  }
  function fmt(v, unit) { return v == null ? '–' : (Math.round(v * 10) / 10) + (unit || ''); }

  /* ───────── 날씨 ───────── */
  function fetchWeather() {
    var u = new URL('https://api.open-meteo.com/v1/forecast');
    u.searchParams.set('latitude', CITY.lat);
    u.searchParams.set('longitude', CITY.lon);
    u.searchParams.set('current', 'temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m,precipitation,is_day');
    u.searchParams.set('daily', 'temperature_2m_max,temperature_2m_min,precipitation_probability_max');
    u.searchParams.set('timezone', CITY.tz);
    u.searchParams.set('forecast_days', '1');
    u.searchParams.set('wind_speed_unit', 'ms');
    return fetch(u.toString(), { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error('http ' + r.status);
      return r.json();
    });
  }

  function localTime() {
    try {
      return new Intl.DateTimeFormat('ko-KR', {
        timeZone: CITY.tz, hour: '2-digit', minute: '2-digit', hour12: false
      }).format(new Date());
    } catch (e) { return '–'; }
  }

  function paintWeather(d) {
    var c = d.current || {};
    var day = (d.daily || {});
    var meta = WMO[c.weather_code] || ['—', '🌡️'];
    var t = c.temperature_2m;

    $('#now-temp').textContent = fmt(t, '°');
    $('#now-desc').textContent = meta[1] + ' ' + meta[0];
    $('#now-feels').textContent = fmt(c.apparent_temperature, '°');
    var hi = day.temperature_2m_max ? day.temperature_2m_max[0] : null;
    var lo = day.temperature_2m_min ? day.temperature_2m_min[0] : null;
    $('#now-range').textContent = (fmt(hi, '°')) + ' / ' + (fmt(lo, '°'));
    $('#now-wind').textContent = fmt(c.wind_speed_10m, ' m/s');
    $('#now-hum').textContent = c.relative_humidity_2m == null ? '–' : c.relative_humidity_2m + '%';
    $('#now-time').textContent = localTime() + (c.is_day ? ' ☀️' : ' 🌙');
    var stamp = new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit', hour12: false });
    $('#now-stamp').textContent = 'Open-Meteo 실시간 · 갱신 ' + stamp + ' KST · 기온은 ' + CITY.spot + ' 기준';

    paintOutfit(t, c);
  }

  function paintOutfit(t, cur) {
    if (t == null) return;
    var b = bandFor(t);
    var code = cur.weather_code;
    var notes = [];

    $('#outfit-emoji').textContent = b.emoji;
    $('#outfit-text').innerHTML = '지금 <b>' + fmt(t, '°') + '</b> — 추천 옷차림은 ' + esc(b.short) + '입니다.';
    if (RAIN.indexOf(code) >= 0) notes.push('지금 비가 내리고 있습니다. 우산이나 방수 겉옷을 챙기세요.');
    else if (SNOW.indexOf(code) >= 0) notes.push('지금 눈이 내리고 있습니다. 미끄러지지 않는 신발이 필요합니다.');
    if ((cur.precipitation || 0) > 0 && RAIN.indexOf(code) < 0) notes.push('약한 비가 감지되었습니다. 얇은 우비를 챙기면 좋습니다.');
    if ((cur.wind_speed_10m || 0) >= 8) notes.push('바람이 ' + fmt(cur.wind_speed_10m, 'm/s') + '로 강합니다. 체감은 ' + fmt(cur.apparent_temperature, '°') + ' 정도로 보세요.');
    if (cur.is_day === 0) notes.push('현지가 밤입니다. 낮 기온보다 3~5도 낮게 느껴질 수 있습니다.');
    notes.push('준비물: ' + b.items);
    $('#outfit-sub').textContent = notes.join(' ');

    /* 표에서 해당 구간 강조 */
    var rows = document.querySelectorAll('.band-table tbody tr');
    for (var i = 0; i < rows.length; i++) {
      rows[i].classList.toggle('is-now', rows[i].getAttribute('data-band') === String(b.min));
    }

    /* 준비물 카드: 현재 기온 기준으로 교체 */
    var rec = $('#aff-rec');
    var link = $('#aff-link');
    if (rec) rec.innerHTML = '현재 ' + fmt(t, '°') + ' — ' + esc(b.short) + ' 준비물을 찾아보세요.';
    if (link) {
      link.href = 'https://www.coupang.com/np/search?q=' + encodeURIComponent(b.keyword);
      link.textContent = b.keyword + ' 검색 ↗';
    }
  }

  /* ───────── 캠 재생(썸네일 → 공식 임베드) ───────── */
  function play(yt, btn) {
    var card = btn.closest('.cam-card');
    if (!card) return;
    var holder = card.querySelector('.cam-frame');
    if (!holder) {
      holder = document.createElement('div');
      holder.className = 'cam-frame';
      card.insertBefore(holder, card.firstChild);
    }
    if (holder.getAttribute('data-loaded') === yt) return;
    holder.setAttribute('data-loaded', yt);
    holder.innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/' + yt +
      '?autoplay=1&mute=1&playsinline=1&rel=0&modestbranding=1&origin=' + encodeURIComponent(location.origin) + '"' +
      ' title="라이브 영상" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"' +
      ' allowfullscreen referrerpolicy="strict-origin-when-cross-origin" loading="lazy"></iframe>';
    var thumb = card.querySelector('.cam-thumb');
    if (thumb) thumb.hidden = true;
  }

  function boot() {
    document.addEventListener('click', function (e) {
      var b = e.target.closest('[data-play]');
      if (b) { e.preventDefault(); play(b.getAttribute('data-play'), b); }
    });

    fetchWeather().then(paintWeather).catch(function () {
      $('#now-desc').textContent = '날씨를 불러오지 못했습니다';
      $('#now-stamp').textContent = '잠시 후 새로고침하면 다시 시도합니다 · Open-Meteo';
    });

    /* 로컬 시각은 30초마다 갱신(시계만) */
    setInterval(function () {
      var el = $('#now-time');
      if (el && el.textContent !== '–') {
        var dayNight = el.textContent.indexOf('☀️') >= 0 ? ' ☀️' : ' 🌙';
        el.textContent = localTime() + dayNight;
      }
    }, 30000);

    /* 이번 달 행 강조 */
    var nowMonth = new Date().getMonth() + 1;
    var tr = document.querySelector('.climate-table tbody tr[data-m="' + nowMonth + '"]');
    if (tr) tr.classList.add('is-now');
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
