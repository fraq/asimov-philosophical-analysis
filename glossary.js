(function () {
  var dataEl = document.getElementById('glossary-data');
  var tooltip = document.getElementById('glossary-tooltip');
  if (!dataEl || !tooltip) return;

  var glossary;
  try {
    glossary = JSON.parse(dataEl.textContent || '{}');
  } catch (e) {
    return;
  }

  var titleEl = tooltip.querySelector('.glossary-tooltip-title');
  var bodyEl = tooltip.querySelector('.glossary-tooltip-body');
  if (!titleEl || !bodyEl) return;

  var activeBtn = null;
  var hideTimer = null;
  var openScrollY = 0;
  var openedByClick = false;
  var finePointer = window.matchMedia && window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  function clearHideTimer() {
    if (hideTimer !== null) {
      clearTimeout(hideTimer);
      hideTimer = null;
    }
  }

  function scheduleHide(delayMs) {
    clearHideTimer();
    hideTimer = setTimeout(function () {
      hide();
    }, delayMs);
  }

  function positionTooltip(btn) {
    var rects = btn.getClientRects();
    var rect = rects.length ? rects[0] : btn.getBoundingClientRect();
    var vw = window.innerWidth;
    var vh = window.innerHeight;
    var pad = 12;
    var gap = 10;

    tooltip.style.left = '0px';
    tooltip.style.top = '0px';
    var tw = tooltip.offsetWidth;
    var th = tooltip.offsetHeight;

    var preferBelow = rect.bottom + gap + th <= vh - pad;
    var preferAbove = rect.top - gap - th >= pad;
    var top;
    var placedAbove = false;

    if (preferBelow || (!preferAbove && vh - rect.bottom >= rect.top)) {
      top = Math.min(vh - pad - th, rect.bottom + gap);
    } else {
      top = Math.max(pad, rect.top - gap - th);
      placedAbove = true;
    }

    var centerX = rect.left + rect.width / 2;
    var left = centerX - tw / 2;
    left = Math.max(pad, Math.min(vw - tw - pad, left));

    tooltip.style.left = Math.round(left) + 'px';
    tooltip.style.top = Math.round(top) + 'px';
    tooltip.dataset.placement = placedAbove ? 'top' : 'bottom';
  }

  function show(btn, viaClick) {
    var termId = btn.getAttribute('data-term');
    var entry = glossary[termId];
    if (!entry) return;

    clearHideTimer();
    if (activeBtn && activeBtn !== btn) {
      activeBtn.setAttribute('aria-expanded', 'false');
      activeBtn.removeAttribute('aria-describedby');
    }

    activeBtn = btn;
    openedByClick = Boolean(viaClick);
    openScrollY = window.scrollY;

    titleEl.textContent = entry.title;
    bodyEl.textContent = entry.definition;

    btn.setAttribute('aria-expanded', 'true');
    btn.setAttribute('aria-describedby', 'glossary-tooltip');

    tooltip.hidden = false;
    tooltip.classList.add('is-visible');
    positionTooltip(btn);
  }

  function hide() {
    clearHideTimer();
    if (activeBtn) {
      activeBtn.setAttribute('aria-expanded', 'false');
      activeBtn.removeAttribute('aria-describedby');
      activeBtn = null;
    }
    openedByClick = false;
    tooltip.classList.remove('is-visible');
    tooltip.hidden = true;
  }

  var article = document.querySelector('.article');
  if (!article) return;

  article.addEventListener('click', function (e) {
    var btn = e.target.closest('.glossary-term');
    if (!btn) return;
    e.preventDefault();
    if (activeBtn === btn && openedByClick) {
      hide();
    } else {
      show(btn, true);
    }
  });

  if (finePointer) {
    article.addEventListener('mouseover', function (e) {
      var btn = e.target.closest('.glossary-term');
      if (!btn) return;
      if (activeBtn === btn) {
        clearHideTimer();
        return;
      }
      show(btn, false);
    });

    article.addEventListener('mouseout', function (e) {
      var btn = e.target.closest('.glossary-term');
      if (!btn) return;
      if (openedByClick) return;
      var related = e.relatedTarget;
      if (related && (btn.contains(related) || tooltip.contains(related))) return;
      scheduleHide(120);
    });

    tooltip.addEventListener('mouseenter', function () {
      clearHideTimer();
    });

    tooltip.addEventListener('mouseleave', function (e) {
      if (openedByClick) return;
      var related = e.relatedTarget;
      if (activeBtn && related && activeBtn.contains(related)) return;
      scheduleHide(120);
    });
  }

  article.addEventListener('focusin', function (e) {
    var btn = e.target.closest('.glossary-term');
    if (!btn) return;
    show(btn, false);
  });

  article.addEventListener('focusout', function (e) {
    var btn = e.target.closest('.glossary-term');
    if (!btn) return;
    var related = e.relatedTarget;
    if (related && tooltip.contains(related)) return;
    scheduleHide(120);
  });

  document.addEventListener('pointerdown', function (e) {
    if (!activeBtn) return;
    if (tooltip.contains(e.target) || activeBtn.contains(e.target)) return;
    hide();
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && activeBtn) {
      var prev = activeBtn;
      hide();
      prev.blur();
    }
  });

  window.addEventListener('scroll', function () {
    if (!activeBtn) return;
    if (Math.abs(window.scrollY - openScrollY) > 40) {
      hide();
    } else {
      positionTooltip(activeBtn);
    }
  }, { passive: true });

  window.addEventListener('resize', function () {
    if (activeBtn) {
      positionTooltip(activeBtn);
    }
  }, { passive: true });
})();
