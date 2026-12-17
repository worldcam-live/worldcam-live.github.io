/* 날씨노트 — /city/ 매거진 페이지 인터랙션
 * 1) 서울·도시별 실시간 시계  2) 기온 슬라이더 옷차림  3) 20개 도시 필터·정렬·검색
 * 4) 도시 상세 모달: 실제 라이브 캠(YouTube 공식 임베드) + Open-Meteo 실시간 기온
 *    + 1~12월 평균 기온 SVG 차트 + 기온대별 옷차림 표(현재 줄 강조, 지금 줄 아래 준비물 액션)
 *    + 캠·현재 기온 옆 여행 동선 노트(숙소·액티비티·투어/티켓) + 고지·개별 도시 페이지 링크
 * 수치는 전부 window.NOTEBOOK(= 기존 배포 데이터)에서만 읽는다.
 */
(function () {
  'use strict';

  var DATA = window.NOTEBOOK;
  if (!DATA || !DATA.cities) return;
  var CITIES = DATA.cities;
  var BANDS = DATA.bands;
  var MONTH = DATA.month || (new Date().getMonth() + 1);
  var BY_SLUG = {};
  CITIES.forEach(function (c) { BY_SLUG[c.slug] = c; });

  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function num(v, unit) {
    if (v == null || isNaN(v)) return '–';
    var n = Math.round(v * 10) / 10;
    var s = (n < 0 ? '−' + Math.abs(n) : String(n)).replace(/\.0$/, '');
    return s + (unit == null ? '' : unit);
  }
  function bandFor(t) {
    for (var i = 0; i < BANDS.length; i++) if (t >= BANDS[i].min) return BANDS[i];
    return BANDS[BANDS.length - 1];
  }

  /* 기온대별 준비물 — 쿠팡 검색 링크(제휴). 검색어는 옷차림 표와 같은 기준표의 keyword를 그대로 쓴다. */
  var GEAR_TEXT = {
    28: '반팔티셔츠 · 린넨 · 반바지 특가 보기',
    23: '반팔셔츠 · 면바지 여름옷 특가 보기',
    20: '얇은가디건 · 긴팔티 특가 보기',
    17: '맨투맨 · 얇은니트 특가 보기',
    12: '자켓 · 기모바지 특가 보기',
    9: '트렌치코트 · 점퍼 특가 보기',
    5: '울코트 · 히트텍 · 기모바지 특가 보기',
    '-99': '패딩 · 목도리 · 장갑 특가 보기'
  };
  var BAND_RANGE = { 28: '28° 이상', 23: '23~27°', 20: '20~22°', 17: '17~19°', 12: '12~16°', 9: '9~11°', 5: '5~8°', '-99': '4° 이하' };
  function gearText(band) { return GEAR_TEXT[band.min] || (band.keyword + ' 특가 보기'); }
  function coupang(kw) { return 'https://www.coupang.com/np/search?q=' + encodeURIComponent(kw); }

  /* ───────── 시계 ───────── */
  function clockIn(tz) {
    try {
      return new Intl.DateTimeFormat('en-GB', {
        timeZone: tz, hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false
      }).format(new Date());
    } catch (e) { return '--:--:--'; }
  }
  function tickClocks() {
    $$('[data-tz]').forEach(function (el) {
      var t = clockIn(el.getAttribute('data-tz'));
      if (el.textContent !== t) el.textContent = t;
    });
  }

  /* ───────── 기온 슬라이더 ───────── */
  var WMO_TEXT = { 0: '맑음', 1: '대체로 맑음', 2: '구름 조금', 3: '흐림', 45: '안개', 48: '짙은 안개' };

  function initSlider() {
    var input = $('#temp-slider');
    if (!input) return;
    var outT = $('#slider-temp'), outItems = $('#slider-items'), outNote = $('#slider-note');
    var gearEl = $('#slider-gear'), gearLabel = $('#slider-gear-text'), gearRange = $('#slider-gear-range');
    function paint() {
      var v = Number(input.value);
      var b = bandFor(v);
      outT.textContent = num(v, '°');
      outItems.textContent = b.short;
      outNote.textContent = b.items;
      input.setAttribute('aria-valuetext', num(v, '도') + ', ' + b.short);
      if (gearEl) {
        gearEl.href = coupang(b.keyword);
        gearEl.setAttribute('aria-label', num(v, '도') + ' 기준 ' + gearText(b) + ' — 쿠팡에서 열기');
        if (gearLabel) gearLabel.textContent = gearText(b);
        if (gearRange) gearRange.textContent = BAND_RANGE[b.min] || (b.min + '° 이상');
      }
    }
    input.addEventListener('input', paint);
    paint();
  }

  /* ───────── 필터·정렬·검색 ───────── */
  function initGrid() {
    var grid = $('#city-grid');
    if (!grid) return;
    var cards = $$('.city-card', grid);
    var countEl = $('#result-count');
    var search = $('#city-search');
    var state = { group: 'all', sort: 'base', q: '' };

    cards.forEach(function (c, i) { c.setAttribute('data-i', i); });

    function apply() {
      var shown = 0;
      cards.forEach(function (c) {
        var okG = state.group === 'all' || c.getAttribute('data-group') === state.group;
        var okQ = !state.q || (c.getAttribute('data-search') || '').indexOf(state.q) >= 0;
        var ok = okG && okQ;
        c.hidden = !ok;
        if (ok) shown++;
      });
      var order = cards.slice().sort(function (a, b) {
        if (state.sort === 'warm') return Number(b.getAttribute('data-temp')) - Number(a.getAttribute('data-temp'));
        if (state.sort === 'cold') return Number(a.getAttribute('data-temp')) - Number(b.getAttribute('data-temp'));
        return Number(a.getAttribute('data-i')) - Number(b.getAttribute('data-i'));
      });
      order.forEach(function (c) { grid.appendChild(c); });
      var empty = $('#grid-empty');
      if (empty) empty.hidden = shown !== 0;
      if (countEl) countEl.textContent = shown + ' / ' + cards.length + '곳 표시 · 12월 평균 기온 기준 정렬';
    }

    $$('[data-filter]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        state.group = btn.getAttribute('data-filter');
        $$('[data-filter]').forEach(function (b) { b.setAttribute('aria-pressed', String(b === btn)); });
        apply();
      });
    });
    $$('[data-sort]').forEach(function (btn) {
      btn.addEventListener('click', function () {
        state.sort = btn.getAttribute('data-sort');
        $$('[data-sort]').forEach(function (b) { b.setAttribute('aria-pressed', String(b === btn)); });
        apply();
      });
    });
    if (search) {
      search.addEventListener('input', function () {
        state.q = search.value.trim().toLowerCase();
        apply();
      });
    }
    apply();
  }

  /* ───────── 모달 ───────── */
  var dlg = $('#city-modal');
  var lastFocus = null;
  var weatherCache = {};
  var current = null;

  function openCity(slug, opts) {
    var city = BY_SLUG[slug];
    if (!city || !dlg) return;
    current = city;
    lastFocus = document.activeElement;
    renderHead(city);
    renderCams(city);
    renderWeatherShell(city);
    renderChart(city);
    renderBands(city, city.dec.mean);
    renderTrip(city);
    renderAffiliate(city);
    $$('.cam-chip', dlg).forEach(function (b, i) { b.setAttribute('aria-pressed', String(i === 0)); });
    if (typeof dlg.showModal === 'function' && !dlg.open) dlg.showModal();
    else dlg.setAttribute('open', '');
    document.body.classList.add('is-locked');
    var body = $('.modal-body', dlg);
    if (body) body.scrollTop = 0;
    loadWeather(city);
    if (!opts || !opts.silent) {
      try {
        var u = new URL(location.href);
        u.searchParams.set('city', city.slug);
        history.replaceState(null, '', u.toString());
      } catch (e) { /* noop */ }
    }
  }

  function closeModal() {
    if (!dlg) return;
    if (dlg.open && typeof dlg.close === 'function') dlg.close();
    else dlg.removeAttribute('open');
    document.body.classList.remove('is-locked');
    var frame = $('.cam-frame', dlg);
    if (frame) frame.innerHTML = '';
    try {
      var u = new URL(location.href);
      u.searchParams.delete('city');
      history.replaceState(null, '', u.toString());
    } catch (e) { /* noop */ }
    if (lastFocus && lastFocus.focus) lastFocus.focus();
    current = null;
  }

  function renderHead(c) {
    $('#modal-head').innerHTML =
      '<span class="flag" aria-hidden="true">' + esc(c.flag) + '</span>' +
      '<div><h2 id="modal-title">' + esc(c.name) + '<small>' + esc(c.en) + ' · ' + esc(c.country) + ' ' + esc(c.area) + '</small></h2></div>' +
      '<button type="button" class="modal-close" id="modal-close" aria-label="상세 닫기">✕</button>';
    var btn = $('#modal-close');
    if (btn) btn.addEventListener('click', closeModal);
  }

  function renderCams(c) {
    var wrap = $('#modal-cams');
    var cams = c.cams || [];
    if (!cams.length) {
      wrap.innerHTML = '<div class="cam-frame"><div class="cam-fallback">이 도시는 등록된 라이브 캠이 없습니다. ' +
        '<a href="/city/' + esc(c.slug) + '.html">도시 페이지에서 확인</a></div></div>';
      return;
    }
    var first = cams[0];
    var chips = cams.map(function (m, i) {
      return '<button type="button" class="cam-chip" data-cam="' + i + '" aria-pressed="' + (i === 0) + '">' + esc(m.name) + '</button>';
    }).join('');
    wrap.innerHTML =
      '<div class="cam-frame" id="cam-frame"></div>' +
      (cams.length > 1 ? '<div class="cam-chips" role="group" aria-label="카메라 선택">' + chips + '</div>' : '') +
      '<p class="cam-meta" id="cam-meta"></p>';
    setCam(first);
  }

  function selectCam(idx) {
    if (!current || !current.cams) return;
    var cams = current.cams;
    var chip = $('.cam-chip[data-cam="' + idx + '"]', dlg);
    if (!chip || !cams[idx]) return;
    $$('.cam-chip', dlg).forEach(function (x) { x.setAttribute('aria-pressed', String(x === chip)); });
    setCam(cams[idx]);
  }

  function setCam(cam) {
    var frame = $('#cam-frame');
    var meta = $('#cam-meta');
    if (!frame) return;
    var poster = (current && current.cardThumb) || '';
    frame.style.background = poster
      ? 'linear-gradient(180deg,rgba(10,8,6,.15),rgba(10,8,6,.45)), url("' + poster + '") center/cover no-repeat #0d0a08'
      : '#0d0a08';
    if (cam.mode === 'external') {
      frame.innerHTML = '<div class="cam-fallback"><b>' + esc(cam.name) + '</b><br>' +
        '이 캠은 제공기관이 임베드를 막아 두어 공식 페이지에서 직접 확인합니다.<br><br>' +
        '<a href="' + esc(cam.url) + '" target="_blank" rel="noopener">공식 라이브 바로가기 ↗</a></div>';
    } else {
      frame.innerHTML = '<iframe src="https://www.youtube-nocookie.com/embed/' + esc(cam.yt) +
        '?autoplay=1&mute=1&playsinline=1&rel=0&modestbranding=1&origin=' + encodeURIComponent(location.origin) + '"' +
        ' title="' + esc(cam.name) + ' 라이브 캠" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share"' +
        ' allowfullscreen referrerpolicy="strict-origin-when-cross-origin" loading="lazy"></iframe>' +
        '<div class="cam-poster" id="cam-poster">' +
          (poster ? '<img src="' + esc(poster) + '" alt="" aria-hidden="true">' : '') +
          '<span class="cam-poster-badge"><b aria-hidden="true"></b>LIVE 캠 연결 중</span>' +
          '<a class="cam-poster-link" href="' + esc(cam.url) + '" target="_blank" rel="noopener" hidden>원본 영상 보기 ↗</a>' +
        '</div>';
      watchPlayer(frame);
    }
    if (meta) {
      meta.innerHTML = esc(cam.provider || '제공 채널') + ' · ' + esc(cam.name) +
        (cam.url ? ' · <a href="' + esc(cam.url) + '" target="_blank" rel="noopener">원본 영상 ↗</a>' : '') +
        ' · 모든 영상은 공식 YouTube 임베드(youtube-nocookie)로만 재생합니다.';
    }
  }

  /* 유튜브 플레이어가 응답하면 포스터를 걷고, 응답이 없으면 원본 링크를 남긴다 */
  function watchPlayer(frame) {
    var posterEl = $('#cam-poster', frame);
    var iframe = frame.querySelector('iframe');
    if (!posterEl || !iframe) return;
    var done = false;
    function hide() {
      if (done) return;
      done = true;
      posterEl.classList.add('is-hidden');
      setTimeout(function () { if (posterEl.parentNode) posterEl.parentNode.removeChild(posterEl); }, 600);
    }
    function onMsg(e) {
      if (e.source !== iframe.contentWindow) return;
      hide();
      window.removeEventListener('message', onMsg);
    }
    window.addEventListener('message', onMsg);
    posterEl.addEventListener('click', hide);
    setTimeout(function () {
      if (done) return;
      var link = $('.cam-poster-link', posterEl);
      var badge = $('.cam-poster-badge', posterEl);
      if (badge) badge.textContent = '영상이 안 보이면 원본으로';
      if (link) link.hidden = false;
    }, 7000);
  }

  function renderWeatherShell(c) {
    $('#modal-now').innerHTML =
      '<div class="now-strip">' +
        '<div class="now-big"><b id="m-temp">' + num(c.dec.mean, '°') + '</b><span id="m-desc">불러오는 중…</span></div>' +
        '<dl class="now-facts">' +
          '<div><dt>체감</dt><dd id="m-feels">–</dd></div>' +
          '<div><dt>오늘 최고/최저</dt><dd id="m-range">–</dd></div>' +
          '<div><dt>풍속</dt><dd id="m-wind">–</dd></div>' +
          '<div><dt>습도</dt><dd id="m-hum">–</dd></div>' +
          '<div><dt>현지 시각</dt><dd id="m-time">' + esc(clockIn(c.tz)) + '</dd></div>' +
          '<div><dt>12월 평균</dt><dd title="12월 평균 최고 ' + num(c.dec.tmax, '°') + '">' + num(c.dec.mean, '°') + '</dd></div>' +
        '</dl>' +
      '</div>' +
      '<p class="now-stamp" id="m-stamp">Open-Meteo 실시간 · 기온은 ' + esc(c.spot) + ' 기준</p>';
  }

  function loadWeather(c) {
    var stamp = $('#m-stamp');
    if (weatherCache[c.slug]) { paintWeather(c, weatherCache[c.slug]); return; }
    var u = new URL('https://api.open-meteo.com/v1/forecast');
    u.searchParams.set('latitude', c.lat);
    u.searchParams.set('longitude', c.lon);
    u.searchParams.set('current', 'temperature_2m,apparent_temperature,weather_code,wind_speed_10m,relative_humidity_2m,precipitation,is_day');
    u.searchParams.set('daily', 'temperature_2m_max,temperature_2m_min');
    u.searchParams.set('timezone', c.tz);
    u.searchParams.set('forecast_days', '1');
    u.searchParams.set('wind_speed_unit', 'ms');
    var ctrl = window.AbortController ? new AbortController() : null;
    var timer = setTimeout(function () { if (ctrl) ctrl.abort(); }, 9000);
    fetch(u.toString(), { cache: 'no-store', signal: ctrl ? ctrl.signal : undefined })
      .then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.json(); })
      .then(function (d) {
        clearTimeout(timer);
        weatherCache[c.slug] = d;
        if (current && current.slug === c.slug) paintWeather(c, d);
      })
      .catch(function () {
        clearTimeout(timer);
        if (!current || current.slug !== c.slug) return;
        var s = $('#m-stamp');
        if (!s) return;
        s.className = 'now-stamp is-fallback';
        s.textContent = '실시간 기온을 받지 못해 12월 평균 ' + num(c.dec.mean, '°') + '로 표시합니다 (최고 ' +
          num(c.dec.tmax, '°') + ' / 최저 ' + num(c.dec.tmin, '°') + '). 새로 고치면 다시 시도합니다.';
      });
  }

  function paintWeather(c, d) {
    var cur = d.current || {};
    var day = d.daily || {};
    var t = cur.temperature_2m;
    if (t == null) return;
    $('#m-temp').textContent = num(t, '°');
    var w = WMO_TEXT[cur.weather_code];
    $('#m-desc').textContent = (w ? w : '현지 날씨') + (cur.is_day === 0 ? ' · 밤' : '');
    $('#m-feels').textContent = num(cur.apparent_temperature, '°');
    var hi = day.temperature_2m_max ? day.temperature_2m_max[0] : null;
    var lo = day.temperature_2m_min ? day.temperature_2m_min[0] : null;
    $('#m-range').textContent = num(hi, '°') + ' / ' + num(lo, '°');
    $('#m-wind').textContent = num(cur.wind_speed_10m, ' m/s');
    $('#m-hum').textContent = cur.relative_humidity_2m == null ? '–' : cur.relative_humidity_2m + '%';
    $('#m-time').textContent = clockIn(c.tz);
    var stamp = $('#m-stamp');
    var now = new Date().toLocaleTimeString('ko-KR', { hour: '2-digit', minute: '2-digit', hour12: false });
    stamp.className = 'now-stamp';
    stamp.innerHTML = '<span class="src">Open-Meteo 실시간 · 갱신 ' + now + ' KST · 기온은 ' + esc(c.spot) +
      ' 기준</span> · 12월 평균 ' + num(c.dec.mean, '°') + ' (2025년 실측)';
    renderBands(c, t);
  }

  /* ───────── 월별 기온 SVG 차트 ───────── */
  function renderChart(c) {
    var rows = c.climate;
    var W = 660, H = 236, padL = 30, padR = 14, padT = 16, padB = 30;
    var all = [];
    rows.forEach(function (r) { all.push(r.tmax, r.tmin); });
    var max = Math.max.apply(null, all), min = Math.min.apply(null, all);
    max = Math.ceil((max + 2) / 5) * 5;
    min = Math.floor((min - 2) / 5) * 5;
    var iw = W - padL - padR, ih = H - padT - padB;
    function x(i) { return padL + (iw * i) / (rows.length - 1); }
    function y(v) { return padT + ih * (1 - (v - min) / (max - min)); }
    var mean = rows.map(function (r) { return (r.tmax + r.tmin) / 2; });

    var band = 'M' + rows.map(function (r, i) { return x(i).toFixed(1) + ' ' + y(r.tmax).toFixed(1); }).join(' L') +
      ' L' + rows.slice().reverse().map(function (r, k) { var i = rows.length - 1 - k; return x(i).toFixed(1) + ' ' + y(r.tmin).toFixed(1); }).join(' L') + ' Z';
    var tmaxLine = 'M' + rows.map(function (r, i) { return x(i).toFixed(1) + ' ' + y(r.tmax).toFixed(1); }).join(' L');
    var tminLine = 'M' + rows.map(function (r, i) { return x(i).toFixed(1) + ' ' + y(r.tmin).toFixed(1); }).join(' L');
    var meanLine = 'M' + mean.map(function (v, i) { return x(i).toFixed(1) + ' ' + y(v).toFixed(1); }).join(' L');

    var grid = '', gy = 5;
    for (var v = Math.ceil(min / 10) * 10; v <= max; v += 10) {
      grid += '<line x1="' + padL + '" x2="' + (W - padR) + '" y1="' + y(v).toFixed(1) + '" y2="' + y(v).toFixed(1) +
        '" stroke="rgba(22,19,14,.12)" stroke-width="1"' + (v === 0 ? ' stroke-dasharray="3 3"' : '') + '/>' +
        '<text x="' + (padL - 8) + '" y="' + (y(v) + 3.5).toFixed(1) + '" text-anchor="end" font-size="9.5" font-family="ui-monospace,Menlo,monospace" fill="#8b8374">' + v + '°</text>';
    }

    var labels = '', dots = '';
    rows.forEach(function (r, i) {
      var isNow = r.m === MONTH;
      var m = mean[i];
      labels += '<text x="' + x(i).toFixed(1) + '" y="' + (H - 8) + '" text-anchor="middle" font-size="10.5" font-family="ui-monospace,Menlo,monospace" fill="' + (isNow ? '#fb4900' : '#8b8374') + '" font-weight="' + (isNow ? '700' : '400') + '">' + r.m + '</text>';
      if (isNow) {
        labels += '<line x1="' + x(i).toFixed(1) + '" x2="' + x(i).toFixed(1) + '" y1="' + padT + '" y2="' + (H - padB + 4) + '" stroke="rgba(251,73,0,.28)" stroke-width="10" stroke-linecap="round"/>';
      }
      dots += '<circle cx="' + x(i).toFixed(1) + '" cy="' + y(m).toFixed(1) + '" r="' + (isNow ? 5 : 3.4) + '" fill="' + (isNow ? '#fb4900' : '#16130e') + '">' +
        '<title>' + r.m + '월 · 평균 최고 ' + num(r.tmax, '°') + ', 평균 최저 ' + num(r.tmin, '°') + ', 일평균 ' + num(m, '°') + ', 강수 ' + num(r.pr, 'mm') + '</title></circle>';
    });

    var svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(c.name) + ' 1월부터 12월까지 월별 평균 기온 차트">' +
      grid +
      '<path d="' + band + '" fill="rgba(251,73,0,.13)"/>' +
      '<path d="' + tmaxLine + '" fill="none" stroke="#fb8b57" stroke-width="1.6" stroke-linejoin="round"/>' +
      '<path d="' + tminLine + '" fill="none" stroke="#6a86d8" stroke-width="1.6" stroke-linejoin="round"/>' +
      '<path d="' + meanLine + '" fill="none" stroke="#16130e" stroke-width="2.4" stroke-linejoin="round"/>' +
      dots + labels +
      '</svg>';

    $('#modal-chart').innerHTML =
      '<div class="chart-wrap">' + svg +
        '<div class="chart-legend"><span><i style="background:#16130e"></i>일평균</span>' +
        '<span><i style="background:#fb8b57"></i>평균 최고</span>' +
        '<span><i style="background:#6a86d8"></i>평균 최저</span>' +
        '<span><i style="background:rgba(251,73,0,.13);height:9px"></i>최고~최저 범위</span></div>' +
      '</div>' +
      '<p class="chart-cap">2025년 일별 실측(Open-Meteo 재분석) 월평균 · ' + MONTH + '월 열을 주황색으로 표시했습니다. 점에 마우스를 올리면 그 달 수치가 보입니다.</p>';
  }

  /* ───────── 옷차림 표 ───────── */
  var BAND_LABEL = { 28: '28°C 이상', 23: '23~27°C', 20: '20~22°C', 17: '17~19°C', 12: '12~16°C', 9: '9~11°C', 5: '5~8°C', '-99': '4°C 이하' };
  function renderBands(c, temp) {
    var tv = temp == null ? c.dec.mean : temp;
    var b = bandFor(tv);
    var html = '<table class="band-table"><caption>기상청 기준 기온대별 옷차림 · ' + esc(c.name) + ' 지금 ' + num(tv, '°') + ' 줄을 강조했습니다.</caption>' +
      '<thead><tr><th scope="col">기온</th><th scope="col">옷차림</th></tr></thead><tbody>';
    BANDS.forEach(function (band) {
      var isNow = band.min === b.min;
      html += '<tr data-band="' + band.min + '"' + (isNow ? ' class="is-now"' : '') + '><th scope="row">' +
        (BAND_LABEL[band.min] || (band.min + '°C 이상')) + '</th><td>' + esc(band.items) + '</td></tr>';
      if (isNow) {
        html += '<tr class="band-gear"><td colspan="2">' +
          '<a class="band-gear-link" href="' + coupang(band.keyword) + '" target="_blank" rel="sponsored nofollow noopener"' +
            ' aria-label="지금 ' + num(tv, '도') + ' ' + esc(c.name) + ' 기준 ' + esc(gearText(band)) + ' — 쿠팡에서 열기">' +
            '<span class="bg-tag">쿠팡</span>' +
            '<b>지금 ' + num(tv, '°') + ' — ' + esc(gearText(band)) + '</b>' +
            '<span class="bg-arrow" aria-hidden="true">↗</span></a>' +
          '<span class="bg-note">이 기온에 맞춘 준비물입니다. 쿠팡 파트너스 활동의 일환으로 일정액의 수수료를 제공받습니다.</span>' +
          '</td></tr>';
      }
    });
    html += '</tbody></table>';
    var el = $('#modal-outfit');
    if (el) el.innerHTML = html;
  }

  /* ──── 제휴 동선 ──── */
  /* 캠·현재 기온 요약 바로 옆에 두는 여행 노트(숙소·액티비티·투어·티켓) */
  function renderTrip(c) {
    var el = $('#modal-trip');
    if (!el) return;
    var a = c.aff;
    el.innerHTML =
      '<div class="trip-note">' +
        '<p class="trip-head"><b>' + esc(c.name) + ' 여행 동선</b><span>숙소 → 액티비티 → 투어 · 티켓</span></p>' +
        '<ul class="trip-list">' +
          '<li><span class="trip-tag">숙소</span><a href="https://3ha.in/r/' + esc(a.hotel) + '" target="_blank" rel="sponsored noopener">' +
            '<b>' + esc(c.name) + ' 호텔 최저가 비교</b><small>아고다 · 날짜별 요금과 후기</small></a></li>' +
          '<li><span class="trip-tag">액티비티</span><a href="https://3ha.in/r/' + esc(a.act) + '" target="_blank" rel="sponsored noopener">' +
            '<b>' + esc(a.actName) + '</b><small>클룩 · ' + esc(a.actDesc) + '</small></a></li>' +
          '<li><span class="trip-tag">투어·티켓</span><a href="https://myrealt.rip/' + esc(a.mrt) + '" target="_blank" rel="sponsored noopener">' +
            '<b>' + esc(a.mrtName) + '</b><small>마이리얼트립 · ' + esc(a.mrtDesc) + '</small></a></li>' +
        '</ul>' +
        '<p class="trip-fine">아고다 · 클룩 · 마이리얼트립 제휴 링크입니다. 예약과 결제는 각 사이트에서 이뤄지고 결제 금액은 달라지지 않습니다.</p>' +
      '</div>';
  }

  /* 모달 맨 아래는 고지와 전체 페이지 링크만 남긴다 */
  function renderAffiliate(c) {
    $('#modal-book').innerHTML =
      '<p class="disclosure">이 페이지에는 제휴 마케팅 활동의 일환으로 수수료를 제공받는 링크가 포함되어 있습니다. ' +
        '숙소·투어 예약과 결제는 아고다·클룩·마이리얼트립에서 이뤄지며, 이 포스팅은 쿠팡 파트너스 활동의 일환으로 일정액의 수수료를 제공받습니다. 결제 금액은 달라지지 않습니다.</p>' +
      '<div class="modal-more"><a href="/city/' + esc(c.slug) + '.html">' + esc(c.name) + ' 라이브 캠·날씨 페이지 전체 보기 →</a>' +
        '<small>' + esc(c.cams.length) + '개 캠 · 월별 평균·강수표 · 여행 팁</small></div>';
  }

  /* ───────── 이벤트 연결 ───────── */
  function boot() {
    tickClocks();
    setInterval(tickClocks, 1000);
    initSlider();
    initGrid();

    document.addEventListener('click', function (e) {
      var chip = e.target.closest('[data-cam]');
      if (chip) {
        e.preventDefault();
        selectCam(Number(chip.getAttribute('data-cam')));
        return;
      }
      var open = e.target.closest('[data-city]');
      if (open) {
        e.preventDefault();
        openCity(open.getAttribute('data-city'));
        return;
      }
      var jump = e.target.closest('[data-jump]');
      if (jump) {
        e.preventDefault();
        var el = document.getElementById(jump.getAttribute('data-jump'));
        if (el) el.scrollIntoView({ behavior: 'smooth', block: 'start' });
        return;
      }
      var warm = e.target.closest('#btn-warmest');
      if (warm) {
        e.preventDefault();
        openCity(warm.getAttribute('data-slug') || 'bangkok');
      }
    });

    if (dlg) {
      dlg.addEventListener('cancel', function (e) { e.preventDefault(); closeModal(); });
      dlg.addEventListener('click', function (e) { if (e.target === dlg) closeModal(); });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && dlg.open) closeModal();
      });
    }

    try {
      var slug = new URL(location.href).searchParams.get('city');
      if (slug && BY_SLUG[slug]) openCity(slug, { silent: true });
    } catch (e) { /* noop */ }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
