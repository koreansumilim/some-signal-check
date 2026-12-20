/* ==========================================================================
   썸·어장관리 호감도 1분 진단기 — app.js
   100% 브라우저 정적 동작 (외부 API·서버·외부 폰트 호출 없음)
   ========================================================================== */
(function () {
  'use strict';

  var CFG = window.SOME_SIGNAL_CONFIG || {};
  var GUIDE = CFG.guide || {};

  /* ------------------------------------------------------------------------
     1) 문항 정의 (10문항)
     각 선택지: a = 호감도 기여(0~10), f = 어장 지수 기여(0~10)
     ------------------------------------------------------------------------ */
  var QUESTIONS = [
    {
      id: 'reply_speed',
      short: '답장 속도',
      title: '카톡을 보내면 답장은 보통 얼마나 걸려?',
      hint: '가장 자주 있는 평소 패턴을 골라 주세요.',
      options: [
        { code: '0', label: '10분 안에 바로 오는 편', desc: '바빠도 짧게라도 금방 답장해', a: 10, f: 0 },
        { code: '1', label: '몇 시간 뒤에 오는 편', desc: '반나절 안에는 대체로 답장해', a: 5, f: 4 },
        { code: '2', label: '하루 이상 지나서, 그것도 가끔', desc: '안 읽고 지나가거나 며칠 뒤에', a: 1, f: 9 }
      ]
    },
    {
      id: 'first_contact',
      short: '선톡 비율',
      title: '대화를 먼저 시작하는 건 주로 누구야?',
      hint: '최근 한 달을 떠올려 보세요.',
      options: [
        { code: '0', label: '상대가 먼저 자주 보내', desc: '“뭐해?” “밥 먹었어?”가 먼저 옴', a: 10, f: 0 },
        { code: '1', label: '반반 정도', desc: '서로 번갈아 가며 시작해', a: 5, f: 3 },
        { code: '2', label: '거의 항상 내가 먼저', desc: '안 보내면 그걸로 대화가 끝남', a: 2, f: 8 }
      ]
    },
    {
      id: 'weekend_plan',
      short: '주말 약속',
      title: '주말·공휴일 약속을 잡을 때 상대는?',
      hint: '주말에는 연락이 되는지도 함께 떠올려 보세요.',
      options: [
        { code: '0', label: '주말에 먼저 잡자고 해', desc: '“토요일에 뭐 해? 보고 싶다”', a: 10, f: 0 },
        { code: '1', label: '“시간 되면 보자”고만 해', desc: '말은 있는데 날짜는 안 잡힘', a: 5, f: 4 },
        { code: '2', label: '주말엔 연락이 잘 안 돼', desc: '평일에만 연락이 오는 편', a: 1, f: 9 }
      ]
    },
    {
      id: 'date_confirm',
      short: '날짜 확정',
      title: '“이번 주에 시간 돼?”라고 물으면?',
      hint: '약속을 구체적인 날짜로 바꿀 수 있는지가 핵심이에요.',
      options: [
        { code: '0', label: '“토요일 어때?”처럼 날짜를 제안해', desc: '대안 날짜까지 구체적으로', a: 10, f: 0 },
        { code: '1', label: '“언제 시간 돼?” 하고 확정은 미뤄', desc: '될 것 같다고만 하고 끝', a: 5, f: 5 },
        { code: '2', label: '“다음에 보자”만 반복해', desc: '두 번 물어도 날짜가 안 나옴', a: 2, f: 8 }
      ]
    },
    {
      id: 'questions',
      short: '관심·질문 빈도',
      title: '대화에서 상대가 나에게 질문하는 빈도는?',
      hint: '내 하루·감정·취향을 궁금해하는지 떠올려 보세요.',
      options: [
        { code: '0', label: '많이 묻고, 나중에도 기억해', desc: '“어제 그 일은 어땠어?”라고 다시 물음', a: 10, f: 0 },
        { code: '1', label: '그때그때 공감은 해 줘', desc: '대화 중에는 묻지만 다음 날엔 잊음', a: 5, f: 4 },
        { code: '2', label: '내 얘기엔 “ㅋㅋ” 한 줄', desc: '금방 상대 이야기로 화제가 넘어감', a: 2, f: 8 }
      ]
    },
    {
      id: 'story_reaction',
      short: 'SNS·스토리 반응',
      title: '내가 SNS에 올리면 상대 반응은?',
      hint: '프사·스토리·게시물에 대한 반응이에요.',
      options: [
        { code: '0', label: '스토리 답장으로 대화를 이어 와', desc: '“여기 어디야? 사진 좋다”', a: 10, f: 0 },
        { code: '1', label: '좋아요 정도만 누르는 편', desc: '반응은 있지만 대화로 이어지진 않음', a: 5, f: 4 },
        { code: '2', label: '거의 반응이 없어', desc: '내 스토리엔 관심이 없는 편', a: 2, f: 7 }
      ]
    },
    {
      id: 'past_love',
      short: '과거·연애관 질문',
      title: '과거 연애·연애관을 물어보면?',
      hint: '지금의 관계를 정의할 단서를 주는지가 포인트예요.',
      options: [
        { code: '0', label: '먼저 궁금해하고 나에게도 묻는다', desc: '이상형·연애관을 자연스럽게 나눔', a: 10, f: 0 },
        { code: '1', label: '물으면 대답은 하는 편', desc: '먼저 묻진 않지만 답은 해 줌', a: 5, f: 3 },
        { code: '2', label: '웃으며 넘기거나 화제를 돌려', desc: '“그런 거 왜 물어봐 ㅋㅋ”', a: 2, f: 8 }
      ]
    },
    {
      id: 'late_night',
      short: '밤늦은 연락',
      title: '밤늦은 연락(23시 이후) 패턴은?',
      hint: '낮에도 연락이 되는지가 중요해요.',
      options: [
        { code: '0', label: '낮에도 밤에도 꾸준해', desc: '시간대 상관없이 연락이 와', a: 10, f: 0 },
        { code: '1', label: '밤늦게만 갑자기 연락이 와', desc: '낮엔 조용하다가 밤에만 카톡', a: 2, f: 9 },
        { code: '2', label: '거의 연락하지 않아', desc: '밤 연락은 거의 없는 편', a: 5, f: 3 }
      ]
    },
    {
      id: 'after_date',
      short: '만난 다음 날 연락',
      title: '만난 다음 날, 연락은 어떻게 돼?',
      hint: '24시간 안의 연락이 관계 온도를 보여 줘요.',
      options: [
        { code: '0', label: '“어제 즐거웠어, 다음엔 ~하자”라고 먼저 와', desc: '다음 약속까지 언급하며 먼저 연락', a: 10, f: 0 },
        { code: '1', label: '“잘 들어갔어?” 정도로 짧게', desc: '안부는 하지만 다음 약속은 없음', a: 5, f: 4 },
        { code: '2', label: '먼저 연락 안 오면 그걸로 끝', desc: '내가 보내야만 이어지는 편', a: 2, f: 8 }
      ]
    },
    {
      id: 'define',
      short: '관계 정의',
      title: '“우리 뭐야?”라고 묻거나 관계 이야기를 하면?',
      hint: '마지막 질문이에요. 솔직하게 골라 주세요.',
      options: [
        { code: '0', label: '먼저 미래·관계 이야기를 꺼내', desc: '“우리”라는 말을 자연스럽게 씀', a: 10, f: 0 },
        { code: '1', label: '“좋은 사람이지”처럼 애매하게 답해', desc: '싫진 않은데 확정은 안 해 줌', a: 5, f: 5 },
        { code: '2', label: '장난으로 넘기거나 답을 피해', desc: '“우린 좋은 사이잖아 ㅋㅋ”', a: 2, f: 9 }
      ]
    }
  ];

  /* ------------------------------------------------------------------------
     2) 결과 유형 (4가지)
     ------------------------------------------------------------------------ */
  var TYPES = {
    straight_green: {
      id: 'straight_green',
      no: '01',
      name: '직진 청신호형',
      color: 't-green',
      heroClass: 't-green',
      tagline: '상대도 당신에게 마음이 있어요. 지금은 확신을 주고 관계를 한 단계 진전시킬 때예요.',
      summary: '답장·선톡·약속 제안이 고르게 좋아요. 이 사람은 당신을 ‘연애 대상’으로 보고 있을 가능성이 높아요.',
      insights: [
        '호감을 확인했으면 다음은 <b>관계의 이름</b>이에요. 2주 안에 대면으로 솔직하게 마음을 전해 보세요.',
        '지금 필요한 건 더 밀기보다 <b>확신을 주는 것</b> — “다음에 같이 ~하자” 같은 미래 표현과 진심 어린 칭찬 한마디면 충분해요.',
        '고백은 분위기 좋은 저녁, <b>5분 이내로 짧게</b>. 장소와 타이밍을 미리 정해 두면 훨씬 자연스러워요.'
      ]
    },
    ambiguous_fishing: {
      id: 'ambiguous_fishing',
      no: '02',
      name: '간보기·여지형',
      color: 't-amber',
      heroClass: 't-amber',
      tagline: '호감은 있지만 아직 확신이 없어요. ‘더 잘해 주기’보다 호감의 근거를 쌓아 주도권을 가져오는 구간이에요.',
      summary: '대화는 이어지는데 약속이 구체적으로 잡히지 않거나 반응이 들쭉날쭉할 수 있어요. 상대가 여지를 남겨 둔 상태지만, 리듬만 바꾸면 충분히 ‘특별한 사람’으로 올라설 수 있어요.',
      insights: [
        '만남은 <b>3번 중 1번만</b> 내가 제안하세요. 나머지는 상대가 먼저 약속을 잡는지 지켜보는 게 핵심이에요.',
        '대화의 70%는 상대 이야기로 — 질문·공감·기억. “제일 먼저 너한테 말함” 같은 가벼운 특별함을 한 번씩 건네 보세요.',
        '관계 정의 질문은 아직 금지. 장문 카톡보다 <b>‘만남 다음 날 감사 한 줄’</b>이 관계를 움직여요.'
      ]
    },
    fishing_alert: {
      id: 'fishing_alert',
      no: '03',
      name: '전형적 어장관리 경보',
      color: 't-coral',
      heroClass: '',
      tagline: '지금은 상대가 나를 편한 선택지로 두고 있을 위험이 커요. 하지만 완전히 마음이 닫힌 건 아니에요 — 연락 템포와 답장 방식만 바꾸면 주도권을 뒤집을 여지가 남아 있어요.',
      summary: '주말·약속·관계 정의 같은 ‘책임’의 순간에 흐려지는 시그널이 보여요. 다만 이건 ‘확정’이 아니라 ‘지금의 리듬’에 대한 경고등이에요. 판은 아직 뒤집을 수 있어요.',
      insights: [
        '선톡은 <b>한 번만</b>, 대신 대화의 리듬은 내가 정하세요. 답장은 상대 템포의 0.8~1.2배 — 연락 빈도만 절반으로 줄여도 주도권이 조금씩 넘어와요.',
        '2~4주는 내 일상·모임·운동에 집중하며 상대의 반응을 관찰하세요. 이유를 캐묻는 대신 <b>밝고 짧은 카톡</b>으로 “늘 기다리는 사람”이 아니라는 걸 보여 주세요.',
        '“나 너를 좋아해서 계속 연락하는 건데, 그냥 편한 친구로 지내고 싶은 거면 나도 정리할게” — 이 한마디로 <b>관계의 기준을 내가 세우고</b>, 상대의 대답에 따라 관계를 역전시키거나 깔끔하게 정리하세요.'
      ]
    },
    friend_zone: {
      id: 'friend_zone',
      no: '04',
      name: '친구선 고정형',
      color: 't-plum',
      heroClass: 't-plum',
      tagline: '호감이 아예 없는 건 아니지만 아직 연애 대상으로 보이지 않아요. 지금은 관계를 밀기보다, 내 매력을 다시 보여 주며 설렘을 되살릴 시간이에요.',
      summary: '연락은 가끔 되지만 설렘이나 진전이 잘 느껴지지 않아요. 판을 뒤집을 여지는 충분하니, 조급해하지 말고 ‘친구’가 아닌 ‘설레는 사람’으로 기억되게 해 보세요.',
      insights: [
        '연락 빈도를 조금 줄이고, 내 일상·취미가 자연스럽게 보이는 대화와 SNS로 변화를 만들어 보세요.',
        '관심사·취미가 겹치는 경험을 데이트로 제안하세요. “전에 말했던 그 전시”처럼 <b>상대가 한 말을 기억했다는 신호</b>를 주세요.',
        '먼저 약속 날짜를 두 개 제시해 보고, 둘 다 거절되면 한 템포 쉬어 가세요. 내 감정을 너무 빨리 다 내주지 않으면서 <b>설렘의 여지</b>를 남겨 두는 게 포인트예요.'
      ]
    }
  };

  var TYPE_ORDER = ['straight_green', 'ambiguous_fishing', 'fishing_alert', 'friend_zone'];

  /* ------------------------------------------------------------------------
     3) 점수 계산 & 유형 판정
     ------------------------------------------------------------------------ */
  function calculate(answers) {
    var affinity = 0;
    var fishing = 0;
    for (var i = 0; i < QUESTIONS.length; i++) {
      var q = QUESTIONS[i];
      var idx = answers[i];
      if (idx === null || idx === undefined || !q.options[idx]) continue;
      affinity += q.options[idx].a;
      fishing += q.options[idx].f;
    }
    affinity = Math.max(0, Math.min(100, affinity));
    fishing = Math.max(0, Math.min(100, fishing));

    var typeId;
    if (fishing >= 58 || (fishing >= 48 && affinity < 45)) {
      typeId = 'fishing_alert';
    } else if (affinity >= 74) {
      typeId = 'straight_green';
    } else if (affinity >= 44) {
      typeId = 'ambiguous_fishing';
    } else {
      typeId = 'friend_zone';
    }
    return { affinity: affinity, fishing: fishing, typeId: typeId, type: TYPES[typeId] };
  }

  /* ------------------------------------------------------------------------
     4) 상태 & DOM
     ------------------------------------------------------------------------ */
  var state = { answers: new Array(QUESTIONS.length).fill(null), index: 0 };

  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  var screens = {
    landing: $('#screen-landing'),
    quiz: $('#screen-quiz'),
    result: $('#screen-result')
  };

  function showScreen(name) {
    Object.keys(screens).forEach(function (k) {
      if (screens[k]) screens[k].classList.toggle('active', k === name);
    });
    window.scrollTo({ top: 0, behavior: 'auto' });
  }

  /* ------------------------------------------------------------------------
     5) 퀴즈 렌더
     ------------------------------------------------------------------------ */
  function renderQuiz() {
    var i = state.index;
    var q = QUESTIONS[i];
    var selected = state.answers[i];

    $('#quiz-step').innerHTML = '<b>Q' + (i + 1) + '</b> / ' + QUESTIONS.length;
    var pct = Math.round(((i + (selected !== null ? 1 : 0)) / QUESTIONS.length) * 100);
    var bar = $('#progress-bar');
    bar.style.width = Math.max(4, Math.round(((i) / QUESTIONS.length) * 100)) + '%';
    bar.setAttribute('aria-valuenow', String(pct));

    $('#q-badge').textContent = 'Q' + (i + 1) + ' · ' + q.short;
    $('#q-title').textContent = q.title;
    $('#q-hint').textContent = q.hint || '';

    var html = '';
    for (var k = 0; k < q.options.length; k++) {
      var o = q.options[k];
      var isSel = selected === k;
      html += '<button type="button" class="option' + (isSel ? ' selected' : '') + '" data-option-index="' + k +
        '" role="radio" aria-checked="' + (isSel ? 'true' : 'false') + '" data-testid="option-' + k + '">' +
        '<span class="radio" aria-hidden="true"></span>' +
        '<span><span class="o-label">' + o.label + '</span><span class="o-desc">' + o.desc + '</span></span>' +
        '</button>';
    }
    var opts = $('#options');
    opts.innerHTML = html;
    opts.setAttribute('aria-label', q.title);

    $$('.option', opts).forEach(function (btn) {
      btn.addEventListener('click', function () {
        selectOption(parseInt(btn.getAttribute('data-option-index'), 10));
      });
    });

    var prevBtn = $('#quiz-prev');
    prevBtn.disabled = i === 0;
    var nextBtn = $('#quiz-next');
    nextBtn.disabled = selected === null;
    nextBtn.textContent = i === QUESTIONS.length - 1 ? '결과 보기 →' : '다음 질문 →';
    $('#quiz-footnote').textContent = (i + 1) + ' / ' + QUESTIONS.length + ' 문항 · 답변은 이 브라우저에만 저장돼요 (회원가입 없음)';
  }

  function selectOption(k) {
    state.answers[state.index] = k;
    renderQuiz();
    var nextBtn = $('#quiz-next');
    if (nextBtn && !nextBtn.disabled) nextBtn.focus({ preventScroll: true });
  }

  function goNext() {
    if (state.answers[state.index] === null) return;
    if (state.index < QUESTIONS.length - 1) {
      state.index += 1;
      renderQuiz();
    } else {
      finishQuiz();
    }
  }

  function goPrev() {
    if (state.index > 0) {
      state.index -= 1;
      renderQuiz();
    }
  }

  function startQuiz() {
    state.answers = new Array(QUESTIONS.length).fill(null);
    state.index = 0;
    clearResultParams();
    showScreen('quiz');
    renderQuiz();
  }

  /* ------------------------------------------------------------------------
     6) 결과 렌더
     ------------------------------------------------------------------------ */
  var lastResult = null;

  function applyRing(el, value) {
    el.style.setProperty('--val', String(value));
    var b = el.querySelector('b');
    if (b) b.innerHTML = value + '<small>%</small>';
  }

  function renderResult(result, opts) {
    opts = opts || {};
    lastResult = result;
    var t = result.type;

    var hero = $('#result-hero');
    hero.className = 'result-hero ' + (t.heroClass || '');
    $('#result-type').textContent = t.name;
    $('#result-tagline').textContent = t.tagline;
    $('#result-summary').textContent = t.summary;

    applyRing($('#ring-affinity'), result.affinity);
    applyRing($('#ring-fishing'), result.fishing);

    var affNote = result.affinity >= 74 ? '상대의 관심 신호가 뚜렷해요'
      : result.affinity >= 44 ? '호감의 씨앗은 있어요'
      : '지금은 낮지만 반전의 여지는 있어요';
    var fishNote = result.fishing >= 58 ? '주도권 역전이 필요한 구간이에요'
      : result.fishing >= 35 ? '애매한 신호가 섞여 있어요'
      : '어장 신호는 거의 없어요';
    $('#affinity-note').textContent = affNote;
    $('#fishing-note').textContent = fishNote;

    var ins = $('#insights');
    ins.innerHTML = '';
    t.insights.forEach(function (text, i) {
      var div = document.createElement('div');
      div.className = 'insight';
      div.innerHTML = '<span class="i-no">' + (i + 1) + '</span><p>' + text + '</p>';
      ins.appendChild(div);
    });

    var chips = $('#summary-chips');
    chips.innerHTML = '';
    QUESTIONS.forEach(function (q, i) {
      var idx = state.answers[i];
      if (idx === null || !q.options[idx]) return;
      var span = document.createElement('span');
      span.className = 'chip';
      span.innerHTML = '<b>' + q.short + '</b>' + q.options[idx].label;
      chips.appendChild(span);
    });

    renderGuide(t, result);
    updateResultUrl(result, opts.replaceUrl !== false);
    showScreen('result');
  }

  function renderGuide(t, result) {
    var card = $('#guide-card');
    if (!card) return;
    var url = typeof GUIDE.url === 'string' ? GUIDE.url : '';
    var ok = GUIDE.enabled !== false && /^https?:\/\//.test(url);
    card.style.display = ok ? 'block' : 'none';
    if (!ok) return;

    var cta = $('#guide-cta');
    cta.href = url;
    cta.setAttribute('target', '_blank');
    cta.setAttribute('rel', 'noopener');
    $('#guide-title').textContent = GUIDE.title || '썸에서 연인으로: 어장관리 판별 & 호감도 상승 카톡 실전 가이드';
    $('#guide-desc').textContent = GUIDE.desc || '';
    $('#guide-price').innerHTML = (GUIDE.priceLabel || '5,900원') + '<small>PDF 즉시 다운로드</small>';
    $('#guide-badge').textContent = GUIDE.badge || '내 유형 맞춤 PDF 가이드';
    $('#guide-cta-label').textContent = (GUIDE.ctaByType && GUIDE.ctaByType[t.id]) || GUIDE.ctaLabel || '가이드 바로 받기';
    $('#guide-note').textContent = GUIDE.note || '';

    var per = (GUIDE.perType && GUIDE.perType[t.id]) || '';
    var perEl = $('#guide-pertype');
    if (per) {
      perEl.style.display = 'block';
      perEl.innerHTML = '<b>' + t.name + ' 맞춤</b> — ' + per;
    } else {
      perEl.style.display = 'none';
    }

    var ul = $('#guide-bullets');
    ul.innerHTML = '';
    (GUIDE.bullets || []).forEach(function (b) {
      var li = document.createElement('li');
      li.textContent = b;
      ul.appendChild(li);
    });
  }

  /* ------------------------------------------------------------------------
     7) URL 공유 파라미터
     ?t=<typeId>&a=<문항별 선택 인덱스 10자리>
     ------------------------------------------------------------------------ */
  function answerCode(answers) {
    return answers.map(function (a) { return a === null || a === undefined ? 'x' : String(a); }).join('');
  }

  function parseAnswers(code) {
    if (typeof code !== 'string' || code.length !== QUESTIONS.length) return null;
    var out = [];
    for (var i = 0; i < code.length; i++) {
      var n = parseInt(code.charAt(i), 10);
      if (isNaN(n) || n < 0 || n >= QUESTIONS[i].options.length) return null;
      out.push(n);
    }
    return out;
  }

  function baseUrl() {
    var site = CFG.siteUrl && /^https?:\/\//.test(CFG.siteUrl) ? CFG.siteUrl : (location.origin + location.pathname);
    return site.replace(/\/?$/, '/');
  }

  function resultShareUrl(result) {
    return baseUrl() + '?t=' + encodeURIComponent(result.typeId) + '&a=' + answerCode(state.answers);
  }

  function updateResultUrl(result, useHistory) {
    if (!useHistory || !window.history || !window.history.replaceState) return;
    var url = '?t=' + encodeURIComponent(result.typeId) + '&a=' + answerCode(state.answers);
    try { window.history.replaceState(null, '', url); } catch (e) { /* file:// 등 */ }
  }

  function clearResultParams() {
    if (!window.history || !window.history.replaceState) return;
    if (location.search) {
      try { window.history.replaceState(null, '', location.pathname); } catch (e) { /* ignore */ }
    }
  }

  function finishQuiz() {
    var result = calculate(state.answers);
    renderResult(result);
  }

  /* ------------------------------------------------------------------------
     8) 공유 / 복사
     ------------------------------------------------------------------------ */
  var feedbackTimer = null;
  function feedback(msg) {
    var el = $('#copy-feedback');
    if (!el) return;
    el.textContent = msg;
    if (feedbackTimer) clearTimeout(feedbackTimer);
    feedbackTimer = setTimeout(function () { el.textContent = ''; }, 3200);
  }

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text);
    }
    return new Promise(function (resolve, reject) {
      try {
        var ta = document.createElement('textarea');
        ta.value = text;
        ta.style.position = 'fixed';
        ta.style.opacity = '0';
        document.body.appendChild(ta);
        ta.select();
        var ok = document.execCommand('copy');
        document.body.removeChild(ta);
        ok ? resolve() : reject(new Error('copy failed'));
      } catch (e) { reject(e); }
    });
  }

  function shareText(result) {
    return '내 썸 시그널 진단 결과: ' + result.type.name + '\n' +
      '호감도 ' + result.affinity + '% · 어장 지수 ' + result.fishing + '%\n' +
      result.type.tagline;
  }

  function shareResult() {
    if (!lastResult) return;
    var url = resultShareUrl(lastResult);
    var text = shareText(lastResult);
    if (navigator.share) {
      navigator.share({
        title: '썸·어장관리 호감도 1분 진단 — ' + lastResult.type.name,
        text: text,
        url: url
      }).then(function () {
        feedback('공유 창을 열었어요!');
      }).catch(function (err) {
        if (err && err.name === 'AbortError') return;
        copyText(url + '\n' + text).then(function () { feedback('공유 링크를 복사했어요!'); })
          .catch(function () { feedback('주소창의 링크를 복사해 주세요.'); });
      });
    } else {
      copyText(url + '\n' + text).then(function () { feedback('공유 링크를 복사했어요!'); })
        .catch(function () { feedback('주소창의 링크를 복사해 주세요.'); });
    }
  }

  function copyResultLink() {
    if (!lastResult) return;
    var url = resultShareUrl(lastResult);
    copyText(url).then(function () { feedback('결과 링크를 복사했어요!'); })
      .catch(function () { feedback('복사에 실패했어요. 주소창의 링크를 복사해 주세요.'); });
  }

  /* ------------------------------------------------------------------------
     9) 초기화
     ------------------------------------------------------------------------ */
  function parseParamsAndRestore() {
    var params = new URLSearchParams(location.search);
    var t = params.get('t');
    var a = params.get('a');
    if (!t || !a) return false;
    var answers = parseAnswers(a);
    if (!answers) return false;
    var result = calculate(answers);
    if (result.typeId !== t) return false; // 위조/오래된 링크는 무시하고 계산 결과를 신뢰
    state.answers = answers;
    renderResult(result, { replaceUrl: false });
    return true;
  }

  function bindEvents() {
    $$('[data-start-quiz]').forEach(function (btn) {
      btn.addEventListener('click', startQuiz);
    });
    $('#quiz-prev').addEventListener('click', goPrev);
    $('#quiz-next').addEventListener('click', goNext);
    $('#share-btn').addEventListener('click', shareResult);
    $('#copy-btn').addEventListener('click', copyResultLink);
    $('#restart-btn').addEventListener('click', startQuiz);

    document.addEventListener('keydown', function (e) {
      if (!screens.quiz.classList.contains('active')) return;
      if (e.key === '1' || e.key === '2' || e.key === '3') {
        var k = parseInt(e.key, 10) - 1;
        if (k < QUESTIONS[state.index].options.length) selectOption(k);
      } else if (e.key === 'ArrowRight' || e.key === 'Enter') {
        if (state.answers[state.index] !== null && document.activeElement && document.activeElement.classList.contains('option')) {
          // 옵션 클릭 직후 Enter/→는 다음 질문으로
          if (e.key === 'ArrowRight') goNext();
        } else if (!document.activeElement.classList.contains('option')) {
          goNext();
        }
      } else if (e.key === 'ArrowLeft') {
        goPrev();
      }
    });
  }

  function init() {
    bindEvents();
    if (!parseParamsAndRestore()) {
      renderQuiz();
      showScreen('landing');
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  /* 테스트/디버그용 (브라우저 전역) */
  window.SomeSignalCheck = {
    QUESTIONS: QUESTIONS,
    TYPES: TYPES,
    calculate: calculate,
    state: state,
    startQuiz: startQuiz,
    selectOption: selectOption,
    goNext: goNext,
    goPrev: goPrev
  };
})();
