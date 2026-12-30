#!/usr/bin/env python3
"""Build static longread site (index.html) from Asimov_Philosophical_Analysis.md."""

from __future__ import annotations

import html
import re
from pathlib import Path
from markdown_it import MarkdownIt

SITE_DIR = Path(__file__).resolve().parent
SOURCE_MD = Path("/Users/mac/asimov/Asimov Vault/00_Dashboard/Asimov_Philosophical_Analysis.md")
OUTPUT_HTML = SITE_DIR / "index.html"

# Clean display mapping for special wikilinks
SPECIAL_LINKS = {
    "Home": "главная",
    "Chronological_Reading_Order": "хронологический план",
    "Universe_Map": "карта вселенной",
    "Corpus_NLP_Overview": "корпусного NLP-каталога",
    "Zettelkasten_Guide": "Zettelkasten",
    "1953 - Foundation Trilogy (Omnibus)": '<cite class="work">Foundation Trilogy</cite><span class="year"> (предисловие, 1953/1982)</span>',
    "1941 - Nightfall (Story)": '<cite class="work">Nightfall</cite><span class="year"> (1941)</span>',
    "1976 - Bicentennial Man (Story)": '<cite class="work">The Bicentennial Man</cite><span class="year"> (1976)</span>',
    "1988 - Polish Interview With Isaac Asimov": '<cite class="work">Polish Interview With Isaac Asimov</cite><span class="year"> (1988)</span>',
    "1974 - The Future of Humanity": '<cite class="work">The Future of Humanity</cite><span class="year"> (1974)</span>',
    "1974 - Tales of the Black Widowers": '<cite class="work">Tales of the Black Widowers</cite><span class="year"> (1974)</span>',
    "1993 - Isaac Asimov's Caliban": '<cite class="work">Caliban</cite><span class="year"> (1993)</span>',
    "1994 - Isaac Asimov's Inferno": '<cite class="work">Inferno</cite><span class="year"> (1994)</span>',
    "1996 - Isaac Asimov's Utopia": '<cite class="work">Utopia</cite><span class="year"> (1996)</span>',
}

CHARACTERS = {
    "Илайя Бейли",
    "Р. Дэниел Оливо",
    "Сьюзен Кэлвин",
    "Гэри Селдон",
    "Лакки Старр",
    "Мультивак",
}

ZETTELS = {
    "Гуманизация машин — граница человеческого",
    "Закрытые общества Земли и экспансия в космос",
    "Комплекс Франкенштейна и страх перед ИИ",
    "Мультивак и делегирование решений машинам",
    "Научная фантастика как логический детектив",
    "Психоистория — математика масс против личности",
    "Три закона робототехники и их парадоксы",
    "Упадок и возрождение империй",
}


def format_wikilink(target: str) -> str:
    raw = target.strip()
    alias: str | None = None
    if "|" in raw:
        raw, alias = raw.split("|", 1)
        raw = raw.strip()
        alias = alias.strip()
    if alias is not None:
        if raw.startswith("Цикл — "):
            return html.escape(alias)
        if raw in CHARACTERS:
            return html.escape(alias)
        if raw in ZETTELS:
            return f'<span class="idea">«{html.escape(alias)}»</span>'
        if re.match(r"^\d{4}\s*-\s*", raw):
            return f'<cite class="work">{html.escape(alias)}</cite>'
        return html.escape(alias)

    t = raw
    if t in SPECIAL_LINKS:
        return SPECIAL_LINKS[t]
    if t.startswith("Цикл — "):
        series_name = html.escape(t.removeprefix("Цикл — "))
        return f"цикл «{series_name}»"
    if t in CHARACTERS:
        return html.escape(t)
    if t in ZETTELS:
        return f'<span class="idea">«{html.escape(t)}»</span>'
    m = re.match(r"^(\d{4})\s*-\s*(.+)$", t)
    if m:
        year, title = m.group(1), m.group(2)
        title = re.sub(r"\s*\((Story|Novel|Novella|Collection|Omnibus)\)\s*$", "", title)
        return f'<cite class="work">{html.escape(title)}</cite><span class="year"> ({year})</span>'
    return html.escape(t)


def _fmt_ru(val: float) -> str:
    return f"{val:.1f}".replace(".", ",")


def _render_panel(
    panel_title: str,
    panel_subtitle: str,
    epochs: list[str],
    ticks: list[int],
    max_y: float,
    series: list[tuple[str, list[float], str, list[int], bool]],
) -> str:
    w, h = 360, 240
    pad_l, pad_r, pad_t, pad_b = 38, 22, 26, 40
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b

    def x_pos(i: int) -> float:
        return pad_l + (pw * i / (len(epochs) - 1))

    def y_pos(v: float) -> float:
        return pad_t + ph * (1.0 - v / max_y)

    def polyline(vals: list[float]) -> str:
        return " ".join(f"{x_pos(i):.1f},{y_pos(v):.1f}" for i, v in enumerate(vals))

    grid = []
    for tick in ticks:
        y = y_pos(tick)
        dash = ' stroke-dasharray="3,4"' if tick > 0 else ""
        stroke_w = "1" if tick > 0 else "1.2"
        grid.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" '
            f'stroke="var(--border)"{dash} stroke-width="{stroke_w}"/>'
            f'<text x="{pad_l - 8}" y="{y + 3.5:.1f}" text-anchor="end" '
            f'font-size="10.5" fill="var(--ink-muted)">{tick}</text>'
        )

    short_labels = ["1939–49", "1950–59", "1960–79", "1980–95"]
    x_labels = [
        f'<text x="{x_pos(i):.1f}" y="{h - 14}" text-anchor="middle" '
        f'font-size="10.5" font-weight="600" fill="var(--ink-soft)">{lbl}</text>'
        for i, lbl in enumerate(short_labels)
    ]

    layers = []
    for _name, vals, color, dys, fill_area in series:
        if fill_area:
            area_pts = (
                f"{x_pos(0):.1f},{y_pos(0):.1f} "
                + polyline(vals)
                + f" {x_pos(len(epochs) - 1):.1f},{y_pos(0):.1f}"
            )
            layers.append(f'<polygon points="{area_pts}" fill="{color}" opacity="0.10"/>')
        layers.append(
            f'<polyline fill="none" stroke="{color}" stroke-width="2.5" '
            f'stroke-linecap="round" stroke-linejoin="round" points="{polyline(vals)}"/>'
        )
        for i, v in enumerate(vals):
            cx, cy = x_pos(i), y_pos(v)
            dy = dys[i]
            layers.append(
                f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" fill="{color}" stroke="var(--surface-elev)" stroke-width="1.6"/>'
                f'<text x="{cx:.1f}" y="{cy + dy:.1f}" text-anchor="middle" '
                f'font-size="10.5" font-weight="700" fill="{color}">{_fmt_ru(v)}</text>'
            )

    return f"""<div class="chart-panel">
      <div class="panel-title">{panel_title}</div>
      <div class="panel-subtitle">{panel_subtitle}</div>
      <svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(panel_title)}">
        {''.join(grid)}
        {''.join(layers)}
        {''.join(x_labels)}
      </svg>
    </div>"""


def build_svg_chart() -> str:
    """Two-panel SVG chart so cluster scale and single-word scale stay honest and readable."""
    epochs = ["1939–1949", "1950–1959", "1960–1979", "1980–1995"]
    ethics = [50.67, 62.89, 79.74, 102.35]
    earth = [8.87, 15.55, 19.08, 21.50]
    science = [6.87, 3.37, 3.62, 1.53]

    panel_a = _render_panel(
        "Кластер этики и человечности",
        "humanity_ethics (шкала 0–110 на 10 тыс. слов)",
        epochs,
        [0, 25, 50, 75, 100],
        115.0,
        [("humanity_ethics", ethics, "var(--series-ethics)", [-10, -10, -10, -10], True)],
    )
    panel_b = _render_panel(
        "Одиночные маркеры: earth vs science",
        "Частота на 10 тыс. слов (шкала 0–25)",
        epochs,
        [0, 5, 10, 15, 20, 25],
        25.0,
        [
            ("earth", earth, "var(--series-earth)", [-10, -10, -10, -10], False),
            ("science", science, "var(--series-science)", [-10, -10, -10, -10], False),
        ],
    )

    return f"""
<figure class="chart-card" aria-label="Динамика ключевых концептов в сольном каноне Азимова (Страта A)">
  <figcaption>
    <div class="chart-title">Эволюция смысловых акцентов в сольном каноне Азимова (Страта A)</div>
    <div class="chart-subtitle">95 произведений, 1939–1995 гг. Раздельные шкалы для кластера и одиночных слов, без сборников и эпигонов</div>
  </figcaption>
  <div class="chart-grid">
    {panel_a}
    {panel_b}
  </div>
  <div class="chart-legend">
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-ethics);"></span><code>humanity_ethics</code> (50,7 → 102,4; ×2,0)</span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-earth);"></span><code>earth</code> (8,9 → 21,5; ×2,4)</span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-science);"></span><code>science</code> (6,9 → 1,5; ÷4,5)</span>
  </div>
</figure>
"""


def main() -> None:
    raw = SOURCE_MD.read_text(encoding="utf-8")

    # Strip YAML frontmatter
    if raw.startswith("---\n"):
        end_fm = raw.find("\n---\n", 4)
        if end_fm != -1:
            raw = raw[end_fm + 5 :].lstrip("\n")

    # Extract H1 title
    m_h1 = re.match(r"^#\s+(.+)\n+", raw)
    title = m_h1.group(1).strip() if m_h1 else "Проект Азимова"
    body_md = raw[m_h1.end() :] if m_h1 else raw

    # Remove Obsidian navigation line
    body_md = re.sub(r"^Навигация:.*\n+", "", body_md).lstrip("\n")

    # Smooth contextual phrases before wikilink replacement
    body_md = body_md.replace("В исходном каталоге [[Corpus_NLP_Overview]]", "В исходном корпусном каталоге")
    body_md = body_md.replace("в графе [[Zettelkasten_Guide]]", "в графе Zettelkasten")
    body_md = body_md.replace("| Ключевые узлы в Vault |", "| Ключевые тексты и темы |")

    # Replace [[wikilinks]] with clean HTML spans/citations
    body_md = re.sub(r"\[\[([^\]]+)\]\]", lambda m: format_wikilink(m.group(1)), body_md)

    # Render Markdown -> HTML
    md = MarkdownIt("commonmark", {"html": True, "typographer": False}).enable(["table", "strikethrough"])
    rendered = md.render(body_md)

    # Wrap tables for mobile horizontal scrolling
    rendered = re.sub(r"(<table[\s\S]*?</table>)", r'<div class="table-wrap">\1</div>', rendered)

    # Add anchor IDs to <h2> and build TOC
    toc_items: list[tuple[str, str]] = []
    sec_counter = 0

    def repl_h2(match: re.Match) -> str:
        nonlocal sec_counter
        sec_counter += 1
        inner = match.group(1)
        plain = re.sub(r"<[^>]+>", "", inner).strip()
        sec_id = f"section-{sec_counter}"
        toc_items.append((sec_id, plain))
        return f'<h2 id="{sec_id}">{inner}</h2>'

    rendered = re.sub(r"<h2>([\s\S]*?)</h2>", repl_h2, rendered)

    # Inject inline SVG chart immediately after the epoch dynamics table in Section 1
    chart_html = build_svg_chart()
    table_wraps = list(re.finditer(r'</div>', rendered))
    if len(table_wraps) >= 2:
        pos = table_wraps[1].end()
        rendered = rendered[:pos] + "\n" + chart_html + "\n" + rendered[pos:]

    toc_html = "\n".join(
        f'<li><a href="#{sec_id}">{html.escape(label)}</a></li>'
        for sec_id, label in toc_items
    )

    page_html = f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="Глубокое корпусное и литературно-философское исследование библиотеки Айзека Азимова (1939–1995): 167 произведений, более 10 млн слов, эволюция идей от рационализма к космическому патернализму.">
  <link rel="canonical" href="https://fraq.github.io/asimov-philosophical-analysis/">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="Корпусный NLP-анализ и близкое чтение канона Азимова и 27 межавторских продолжений.">
  <meta property="og:type" content="article">
  <meta property="og:url" content="https://fraq.github.io/asimov-philosophical-analysis/">
  <meta property="og:image" content="https://fraq.github.io/asimov-philosophical-analysis/og-preview.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <div class="progress-track" aria-hidden="true"><div class="progress-bar" id="progressBar"></div></div>

  <header class="topbar">
    <a class="topbar-brand" href="#top">Проект Азимова · 1939–1995</a>
    <div class="topbar-actions">
      <button type="button" class="toc-toggle" id="tocToggle" aria-expanded="false" aria-controls="tocNav">Оглавление</button>
      <button type="button" class="theme-toggle" id="themeToggle" aria-label="Переключить тему">☾ Тёмная</button>
    </div>
  </header>

  <section class="hero" id="top">
    <p class="hero-kicker">Корпусное и философское исследование</p>
    <h1>{html.escape(title)}</h1>
    <p class="hero-meta">
      <span>Диапазон: 1939–1995 (+ межавторские циклы до 2001)</span>
      <span>Метод: distant reading + close reading</span>
      <span>~5 600 слов · ~25 мин чтения</span>
    </p>
    <div class="hero-stats" aria-label="Ключевые параметры корпуса">
      <div class="stat-card"><span class="stat-value">167</span><span class="stat-label">карточек произведений</span></div>
      <div class="stat-card"><span class="stat-value">10,1 млн</span><span class="stat-label">слов в полном корпусе</span></div>
      <div class="stat-card"><span class="stat-value">95 / 27</span><span class="stat-label">сольных / межавторских</span></div>
      <div class="stat-card"><span class="stat-value">42</span><span class="stat-label">локально проверенных цитаты</span></div>
    </div>
  </section>

  <div class="layout">
    <nav class="toc" id="tocNav" aria-label="Оглавление статьи">
      <p class="toc-title">Содержание</p>
      <ol>
        {toc_html}
      </ol>
    </nav>

    <main class="article">
      {rendered}
    </main>
  </div>

  <footer class="footer">
    <span>Построено на основе локального корпусного исследования библиотеки Айзека Азимова</span>
    <a href="#top">Наверх ↑</a>
  </footer>

  <script>
    (function () {{
      var root = document.documentElement;
      var themeBtn = document.getElementById('themeToggle');
      var stored = localStorage.getItem('asimov-theme');
      if (stored === 'dark' || stored === 'light') {{
        root.setAttribute('data-theme', stored);
      }}
      function syncLabel() {{
        var isDark = root.getAttribute('data-theme') === 'dark' ||
          (!root.getAttribute('data-theme') && window.matchMedia('(prefers-color-scheme: dark)').matches);
        themeBtn.textContent = isDark ? '☀ Светлая' : '☾ Тёмная';
      }}
      syncLabel();
      themeBtn.addEventListener('click', function () {{
        var isDark = root.getAttribute('data-theme') === 'dark' ||
          (!root.getAttribute('data-theme') && window.matchMedia('(prefers-color-scheme: dark)').matches);
        var next = isDark ? 'light' : 'dark';
        root.setAttribute('data-theme', next);
        localStorage.setItem('asimov-theme', next);
        syncLabel();
      }});

      var tocBtn = document.getElementById('tocToggle');
      var tocNav = document.getElementById('tocNav');
      tocBtn.addEventListener('click', function () {{
        var open = tocNav.classList.toggle('open');
        tocBtn.setAttribute('aria-expanded', String(open));
      }});
      tocNav.addEventListener('click', function (e) {{
        if (e.target.tagName === 'A' && window.innerWidth <= 980) {{
          tocNav.classList.remove('open');
          tocBtn.setAttribute('aria-expanded', 'false');
        }}
      }});

      var bar = document.getElementById('progressBar');
      function updateProgress() {{
        var docH = document.documentElement.scrollHeight - window.innerHeight;
        var pct = docH > 0 ? Math.min(100, Math.max(0, (window.scrollY / docH) * 100)) : 0;
        bar.style.width = pct.toFixed(1) + '%';
      }}
      window.addEventListener('scroll', updateProgress, {{ passive: true }});
      updateProgress();

      var links = Array.prototype.slice.call(tocNav.querySelectorAll('a'));
      var heads = links.map(function (a) {{ return document.querySelector(a.getAttribute('href')); }}).filter(Boolean);
      if ('IntersectionObserver' in window && heads.length) {{
        var obs = new IntersectionObserver(function (entries) {{
          entries.forEach(function (entry) {{
            if (entry.isIntersecting) {{
              links.forEach(function (a) {{ a.classList.toggle('active', a.getAttribute('href') === '#' + entry.target.id); }});
            }}
          }});
        }}, {{ rootMargin: '-15% 0px -70% 0px' }});
        heads.forEach(function (h) {{ obs.observe(h); }});
      }}
    }})();
  </script>
</body>
</html>
"""
    OUTPUT_HTML.write_text(page_html, encoding="utf-8")
    print(f"Built {OUTPUT_HTML} ({len(page_html):,} bytes, {len(toc_items)} sections).")


if __name__ == "__main__":
    main()
