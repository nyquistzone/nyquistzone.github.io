// Small progressive enhancements; every page works without JavaScript.
(function () {
  // copy buttons on code blocks
  document.querySelectorAll('.prose pre').forEach(function (pre) {
    var b = document.createElement('button');
    b.className = 'copy'; b.type = 'button'; b.textContent = 'Copy';
    b.addEventListener('click', function () {
      var code = pre.querySelector('code') || pre;
      navigator.clipboard.writeText(code.innerText).then(function () {
        b.textContent = 'Copied'; setTimeout(function () { b.textContent = 'Copy'; }, 1500);
      });
    });
    pre.appendChild(b);
  });

  // highlight the section being read in the contents sidebar
  var links = Array.prototype.slice.call(document.querySelectorAll('.toc a[href^="#"]'));
  if (links.length && 'IntersectionObserver' in window) {
    var byId = {};
    links.forEach(function (a) { byId[a.getAttribute('href').slice(1)] = a; });
    var heads = links.map(function (a) { return document.getElementById(a.getAttribute('href').slice(1)); }).filter(Boolean);
    var current = null;
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) {
          if (current) current.classList.remove('on');
          current = byId[e.target.id]; current.classList.add('on');
          var toc = document.querySelector('.toc');
          var r = current.getBoundingClientRect(), tr = toc.getBoundingClientRect();
          if (r.top < tr.top || r.bottom > tr.bottom) toc.scrollTop += r.top - tr.top - 120;
        }
      });
    }, { rootMargin: '-80px 0px -70% 0px' });
    heads.forEach(function (h) { obs.observe(h); });
  }

  // click a figure to see it full size
  var lb = document.createElement('div');
  lb.className = 'lb'; lb.innerHTML = '<img alt="">';
  document.body.appendChild(lb);
  lb.addEventListener('click', function () { lb.classList.remove('on'); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') lb.classList.remove('on'); });
  document.querySelectorAll('.prose figure img').forEach(function (img) {
    img.addEventListener('click', function (e) {
      e.preventDefault();
      lb.querySelector('img').src = img.dataset.full || img.src;
      lb.classList.add('on');
    });
  });

  // tutorial filters on the home page
  var filters = document.querySelector('.filters');
  if (filters) {
    filters.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      filters.querySelectorAll('button').forEach(function (x) { x.classList.toggle('on', x === b); });
      var tag = b.dataset.tag;
      document.querySelectorAll('.grid .card').forEach(function (c) {
        c.style.display = (tag === 'all' || (' ' + c.dataset.tags + ' ').indexOf(' ' + tag + ' ') >= 0) ? '' : 'none';
      });
    });
  }
  // quizzes: instant feedback, explanation, score; answers remembered in this browser
  function store(k, v) { try { if (v === undefined) return JSON.parse(localStorage.getItem(k)); localStorage.setItem(k, JSON.stringify(v)); } catch (e) { return null; } }
  document.querySelectorAll('.quiz').forEach(function (quiz) {
    var key = 'nz-quiz:' + quiz.dataset.quiz, total = +quiz.dataset.total;
    var qs = Array.prototype.slice.call(quiz.querySelectorAll('.quiz-q'));
    var foot = quiz.querySelector('.quiz-foot'), result = quiz.querySelector('.quiz-result'), reset = quiz.querySelector('.quiz-reset');
    var picks = store(key) || {};
    function show(li, pick) {
      var ans = +li.dataset.answer;
      li.querySelectorAll('.opt').forEach(function (o) {
        var i = +o.dataset.i; o.disabled = true;
        o.classList.toggle('right', i === ans);
        o.classList.toggle('wrong', i === pick && pick !== ans);
        o.classList.toggle('dim', i !== ans && i !== pick);
      });
      li.classList.add(pick === ans ? 'ok' : 'no');
      li.querySelector('.explain').hidden = false;
    }
    function score() {
      var done = 0, right = 0;
      qs.forEach(function (li, n) { if (picks[n] !== undefined) { done++; if (picks[n] === +li.dataset.answer) right++; } });
      if (done === total) {
        foot.classList.add('done'); reset.hidden = false;
        result.textContent = 'You scored ' + right + ' / ' + total + (right === total ? ' — full marks!' : right >= total * 0.7 ? ' — well done.' : ' — re-read the section and try again.');
        store(key + ':score', [right, total]);
      } else if (done) {
        result.textContent = done + ' of ' + total + ' answered';
      }
    }
    qs.forEach(function (li, n) {
      if (picks[n] !== undefined) show(li, picks[n]);
      li.querySelectorAll('.opt').forEach(function (o) {
        o.addEventListener('click', function () {
          if (picks[n] !== undefined) return;
          picks[n] = +o.dataset.i; store(key, picks); show(li, picks[n]); score();
        });
      });
    });
    reset.addEventListener('click', function () {
      picks = {}; store(key, picks);
      qs.forEach(function (li) {
        li.classList.remove('ok', 'no'); li.querySelector('.explain').hidden = true;
        li.querySelectorAll('.opt').forEach(function (o) { o.disabled = false; o.classList.remove('right', 'wrong', 'dim'); });
      });
      foot.classList.remove('done'); reset.hidden = true; result.textContent = 'Pick an answer to see the explanation.';
    });
    score();
  });

  // show quiz scores on the tutorial cards
  document.querySelectorAll('.card .quizchip').forEach(function (chip) {
    var right = 0, total = 0, any = false;
    for (var n = 1; n <= +chip.dataset.quizzes; n++) {
      var s = store('nz-quiz:' + chip.dataset.slug + ':' + n + ':score');
      if (s) { any = true; right += s[0]; total += s[1]; }
    }
    if (any) { chip.textContent = 'Quiz ' + right + '/' + total; chip.classList.add('passed'); }
  });
})();
