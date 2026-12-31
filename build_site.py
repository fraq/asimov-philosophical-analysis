#!/usr/bin/env python3
"""Build static two-part longread site from Obsidian Vault dashboard essays:
  - index.html              <- Asimov_Philosophical_Analysis.md (Part 1)
  - structural-grammar.html <- Asimov_Structural_Grammar_Essay.md (Part 2)
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from markdown_it import MarkdownIt

SITE_DIR = Path(__file__).resolve().parent
BASE_URL = "https://fraq.github.io/asimov-philosophical-analysis"
VAULT_DASH = Path("/Users/mac/asimov/Asimov Vault/00_Dashboard")
PHASE_B_STATS_PATH = Path("/Users/mac/asimov/tools/book_analyzer/data/phase_b_stats.json")

PART1_MD = VAULT_DASH / "Asimov_Philosophical_Analysis.md"
PART2_MD = VAULT_DASH / "Asimov_Structural_Grammar_Essay.md"
PART1_HTML = SITE_DIR / "index.html"
PART2_HTML = SITE_DIR / "structural-grammar.html"

# Clean display mapping for special wikilinks
SPECIAL_LINKS = {
    "Home": "главная",
    "Chronological_Reading_Order": "хронологический план",
    "Universe_Map": "карта вселенной",
    "Corpus_NLP_Overview": "корпусного NLP-каталога",
    "Structural_Analysis_Overview": "сводной структурной карты",
    "Zettelkasten_Guide": "Zettelkasten",
    "Asimov_Philosophical_Analysis": '<a href="index.html">Части 1 («Эволюция идей»)</a>',
    "Asimov_Structural_Grammar_Essay": '<a href="structural-grammar.html">Части 2 («Грамматика мышления»)</a>',
    "1953 - Foundation Trilogy (Omnibus)": '<cite class="work">Foundation Trilogy</cite><span class="year"> (предисловие, 1953/1982)</span>',
    "1941 - Nightfall (Story)": '<cite class="work">Nightfall</cite><span class="year"> (1941)</span>',
    "1976 - Bicentennial Man (Story)": '<cite class="work">The Bicentennial Man</cite><span class="year"> (1976)</span>',
    "1988 - Polish Interview With Isaac Asimov": '<cite class="work">Polish Interview With Isaac Asimov</cite><span class="year"> (1988)</span>',
    "1974 - The Future of Humanity": '<cite class="work">The Future of Humanity</cite><span class="year"> (1974)</span>',
    "1974 - Tales of the Black Widowers": '<cite class="work">Tales of the Black Widowers</cite><span class="year"> (1974)</span>',
    "1992 - The Ugly Little Boy (Novel)": '<cite class="work">The Ugly Little Boy</cite><span class="year"> (роман, 1992)</span>',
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
    raw = target.strip().replace("\\|", "|")
    alias: str | None = None
    if "|" in raw:
        raw, alias = raw.split("|", 1)
        raw = raw.strip()
        alias = alias.strip()
    if alias is not None:
        if raw.startswith("Оппозиция — "):
            if "_" in alias:
                return f'<code>{html.escape(alias)}</code>'
            return f'<span class="idea">«{html.escape(alias)}»</span>'
        if raw.startswith("Цикл — ") or raw in CHARACTERS:
            return html.escape(alias)
        if raw in ZETTELS:
            return f'<span class="idea">«{html.escape(alias)}»</span>'
        if raw == "Asimov_Philosophical_Analysis":
            return f'<a href="index.html">{html.escape(alias)}</a>'
        if raw == "Asimov_Structural_Grammar_Essay":
            return f'<a href="structural-grammar.html">{html.escape(alias)}</a>'
        if re.match(r"^\d{4}\s*-\s*", raw):
            m_yr = re.match(r"^(.+?)\s*\((\d{4})\)$", alias)
            if m_yr:
                return f'<cite class="work">{html.escape(m_yr.group(1))}</cite><span class="year"> ({m_yr.group(2)})</span>'
            return f'<cite class="work">{html.escape(alias)}</cite>'
        return html.escape(alias)

    t = raw
    if t in SPECIAL_LINKS:
        return SPECIAL_LINKS[t]
    if t.startswith("Оппозиция — "):
        return f'<span class="idea">«{html.escape(t.removeprefix("Оппозиция — "))}»</span>'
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


def _fmt_ru(val: float, digits: int = 1) -> str:
    return f"{val:.{digits}f}".replace(".", ",")


def _render_line_panel(
    panel_title: str,
    panel_subtitle: str,
    epochs: list[str],
    ticks: list[int],
    max_y: float,
    series: list[tuple[str, list[float], str, list[int], bool]],
    y_suffix: str = "",
    digits: int = 1,
) -> str:
    w, h = 360, 240
    pad_l, pad_r, pad_t, pad_b = 40, 22, 26, 40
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
            f'<text x="{pad_l - 7}" y="{y + 3.5:.1f}" text-anchor="end" '
            f'font-size="10.2" fill="var(--ink-muted)">{tick}{y_suffix}</text>'
        )

    x_labels = [
        f'<text x="{x_pos(i):.1f}" y="{h - 14}" text-anchor="middle" '
        f'font-size="10.5" font-weight="600" fill="var(--ink-soft)">{lbl}</text>'
        for i, lbl in enumerate(epochs)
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
                f'font-size="10.3" font-weight="700" fill="{color}">{_fmt_ru(v, digits)}</text>'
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


def _render_grouped_bar_panel(
    panel_title: str,
    panel_subtitle: str,
    groups: list[str],
    ticks: list[float],
    max_y: float,
    left_vals: list[float],
    right_vals: list[float],
    left_color: str,
    right_color: str,
    digits: int = 2,
    suffix: str = "",
) -> str:
    w, h = 360, 240
    pad_l, pad_r, pad_t, pad_b = 42, 18, 28, 42
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b

    def y_pos(v: float) -> float:
        return pad_t + ph * (1.0 - v / max_y)

    grid = []
    for tick in ticks:
        y = y_pos(tick)
        dash = ' stroke-dasharray="3,4"' if tick > 0 else ""
        stroke_w = "1" if tick > 0 else "1.2"
        tlbl = f"{tick:g}".replace(".", ",") + suffix
        grid.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" '
            f'stroke="var(--border)"{dash} stroke-width="{stroke_w}"/>'
            f'<text x="{pad_l - 7}" y="{y + 3.5:.1f}" text-anchor="end" '
            f'font-size="10.2" fill="var(--ink-muted)">{tlbl}</text>'
        )

    slot = pw / len(groups)
    bar_w = slot * 0.28
    gap = 6.0
    bars = []
    x_labels = []
    for i, glbl in enumerate(groups):
        cx = pad_l + slot * (i + 0.5)
        for val, color, x0 in (
            (left_vals[i], left_color, cx - gap / 2 - bar_w),
            (right_vals[i], right_color, cx + gap / 2),
        ):
            y = y_pos(val)
            bh = max(1.0, y_pos(0) - y)
            bars.append(
                f'<rect x="{x0:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="4" fill="{color}"/>'
                f'<text x="{x0 + bar_w/2:.1f}" y="{y - 6:.1f}" text-anchor="middle" '
                f'font-size="10" font-weight="700" fill="{color}">{_fmt_ru(val, digits)}{suffix}</text>'
            )
        lines = glbl.split("\n")
        if len(lines) == 1:
            x_labels.append(
                f'<text x="{cx:.1f}" y="{h - 16}" text-anchor="middle" font-size="10.2" font-weight="600" fill="var(--ink-soft)">{html.escape(lines[0])}</text>'
            )
        else:
            x_labels.append(
                f'<text x="{cx:.1f}" y="{h - 22}" text-anchor="middle" font-size="10" font-weight="600" fill="var(--ink-soft)">{html.escape(lines[0])}'
                f'<tspan x="{cx:.1f}" dy="12" font-weight="500" fill="var(--ink-muted)">{html.escape(lines[1])}</tspan></text>'
            )

    return f"""<div class="chart-panel">
      <div class="panel-title">{panel_title}</div>
      <div class="panel-subtitle">{panel_subtitle}</div>
      <svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(panel_title)}">
        {''.join(grid)}
        {''.join(bars)}
        {''.join(x_labels)}
      </svg>
    </div>"""


def build_part1_svg() -> str:
    epochs = ["1939–49", "1950–59", "1960–79", "1980–95"]
    ethics = [50.67, 62.89, 79.74, 102.35]
    earth = [8.87, 15.55, 19.08, 21.50]
    science = [6.87, 3.37, 3.62, 1.53]

    panel_a = _render_line_panel(
        "Кластер этики и человечности",
        "humanity_ethics (шкала 0–110 на 10 тыс. слов)",
        epochs, [0, 25, 50, 75, 100], 115.0,
        [("humanity_ethics", ethics, "var(--series-ethics)", [-10, -10, -10, -10], True)],
    )
    panel_b = _render_line_panel(
        "Одиночные маркеры: earth vs science",
        "Частота на 10 тыс. слов (шкала 0–25)",
        epochs, [0, 5, 10, 15, 20, 25], 25.0,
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
  <div class="chart-grid">{panel_a}{panel_b}</div>
  <div class="chart-legend">
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-ethics);"></span><code>humanity_ethics</code> (50,7 → 102,4; ×2,0)</span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-earth);"></span><code>earth</code> (8,9 → 21,5; ×2,4)</span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-science);"></span><code>science</code> (6,9 → 1,5; ÷4,5)</span>
  </div>
</figure>
"""


def build_part2_markov_svg(stats: dict) -> str:
    tg = stats["diagnostic_test2_transition_grammar"]
    cs = tg["canon_solo_novels"]
    cs80 = tg["canon_solo_novels_by_era"]["1980-1995"]
    su = tg["shared_universe_novels"]

    groups = ["canon_solo\n(N=19)", "canon_solo\n1980–95 (N=8)", "shared_universe\n(N=26)"]
    panel_a = _render_grouped_bar_panel(
        "Условная энтропия переходов (бит)",
        "Ниже = более жёсткая, направленная закономерность",
        groups, [0, 0.5, 1.0, 1.5], 1.85,
        [cs["prob_to_res"]["cond_entropy_bits"], cs80["prob_to_res"]["cond_entropy_bits"], su["prob_to_res"]["cond_entropy_bits"]],
        [cs["res_to_out"]["cond_entropy_bits"], cs80["res_to_out"]["cond_entropy_bits"], su["res_to_out"]["cond_entropy_bits"]],
        "var(--series-science)", "var(--series-ethics)", digits=2,
    )
    panel_b = _render_grouped_bar_panel(
        "Снижение неопределённости (%)",
        "Выше = сильнее предсказательная связь шага",
        groups, [0, 20, 40, 60], 68.0,
        [cs["prob_to_res"]["uncertainty_reduction_pct"], cs80["prob_to_res"]["uncertainty_reduction_pct"], su["prob_to_res"]["uncertainty_reduction_pct"]],
        [cs["res_to_out"]["uncertainty_reduction_pct"], cs80["res_to_out"]["uncertainty_reduction_pct"], su["res_to_out"]["uncertainty_reduction_pct"]],
        "var(--series-science)", "var(--series-ethics)", digits=1, suffix="%",
    )
    return f"""
<figure class="chart-card" aria-label="Зеркальная асимметрия марковских переходов в романах Азимова и продолжателей">
  <figcaption>
    <div class="chart-title">Зеркальная асимметрия «грамматики мышления» (романы)</div>
    <div class="chart-subtitle">Сопоставление стыков problem → resolution (вход) и resolution → outcome (правый хвост)</div>
  </figcaption>
  <div class="chart-grid">{panel_a}{panel_b}</div>
  <div class="chart-legend">
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-science);"></span>Вход <code>P → R</code> (<code>problem_frame → resolution_mechanism</code>)</span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-ethics);"></span>Правый хвост <code>R → O</code> (<code>resolution_mechanism → system_outcome</code>)</span>
  </div>
</figure>
"""


def build_part2_diachrony_svg(stats: dict) -> str:
    eras_key = ["1939-1949", "1950-1959", "1960-1979", "1980-1995"]
    epochs = ["1939–49", "1950–59", "1960–79", "1980–95"]
    mtld_vals = [stats["B1_diachronic"]["format_control"]["canon_solo_short_story"][e]["a2"]["mtld_mean"] for e in eras_key]
    nf = stats["B1_diachronic"]["confounder_control_no_formulaic"]
    norm_vals = [nf[e]["cat"]["system_outcome"].get("norm_restored", {}).get("pct", 0.0) for e in eras_key]
    ord_vals = [nf[e]["cat"]["system_outcome"].get("order_superseded", {}).get("pct", 0.0) for e in eras_key]

    panel_a = _render_line_panel(
        "Словарная аскеза короткой прозы",
        "MTLD в сольных рассказах (canon_solo, шкала 0–120)",
        epochs, [0, 30, 60, 90, 120], 122.0,
        [("mtld", mtld_vals, "var(--series-earth)", [-10, -10, -10, -10], True)],
    )
    panel_b = _render_line_panel(
        "Сдвиг системного исхода (%)",
        "Без потоковых циклов (canon_core, N=119)",
        epochs, [0, 20, 40, 60, 80], 82.0,
        [
            ("norm_restored", norm_vals, "var(--series-science)", [-10, -10, -10, 16], False),
            ("order_superseded", ord_vals, "var(--series-ethics)", [-10, -10, -10, -10], False),
        ],
        y_suffix="%",
    )
    return f"""
<figure class="chart-card" aria-label="Противофаза формы и мысли в эволюции Азимова 1939–1995">
  <figcaption>
    <div class="chart-title">Противофаза формы и мысли (1939–1995)</div>
    <div class="chart-subtitle">Словарь рассказов неуклонно упрощается, а в ядре без потоковых циклов смена порядка впервые обходит возврат к норме</div>
  </figcaption>
  <div class="chart-grid">{panel_a}{panel_b}</div>
  <div class="chart-legend">
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-earth);"></span>MTLD рассказов ({_fmt_ru(mtld_vals[0])} → {_fmt_ru(mtld_vals[-1])})</span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-science);"></span><code>norm_restored</code> ({_fmt_ru(norm_vals[0])}% → {_fmt_ru(norm_vals[-1])}%)</span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-ethics);"></span><code>order_superseded</code> ({_fmt_ru(ord_vals[0])}% → {_fmt_ru(ord_vals[-1])}%)</span>
  </div>
</figure>
"""


def render_page(
    *,
    md_path: Path,
    out_path: Path,
    slug: str,
    active_part: int,
    kicker: str,
    meta_spans: list[str],
    hero_stats: list[tuple[str, str]],
    description: str,
    og_description: str,
    og_image: str,
    next_card_html: str,
    pre_md_replacements: list[tuple[str, str]],
    post_html_hook,
) -> None:
    raw = md_path.read_text(encoding="utf-8")
    if raw.startswith("---\n"):
        end_fm = raw.find("\n---\n", 4)
        if end_fm != -1:
            raw = raw[end_fm + 5 :].lstrip("\n")

    m_h1 = re.match(r"^#\s+(.+)\n+", raw)
    title = m_h1.group(1).strip() if m_h1 else "Проект Азимова"
    body_md = raw[m_h1.end() :] if m_h1 else raw
    body_md = re.sub(r"^Навигация:.*\n+", "", body_md).lstrip("\n")

    for old, new in pre_md_replacements:
        body_md = body_md.replace(old, new)

    body_md = re.sub(r"\[\[([^\]]+)\]\]", lambda m: format_wikilink(m.group(1)), body_md)

    md = MarkdownIt("commonmark", {"html": True, "typographer": False}).enable(["table", "strikethrough"])
    rendered = md.render(body_md)
    rendered = re.sub(r"(<table[\s\S]*?</table>)", r'<div class="table-wrap">\1</div>', rendered)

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
    rendered = post_html_hook(rendered)

    toc_html = "\n".join(
        f'<li><a href="#{sec_id}">{html.escape(label)}</a></li>'
        for sec_id, label in toc_items
    )
    meta_html = "\n      ".join(f"<span>{html.escape(s)}</span>" for s in meta_spans)
    stats_html = "\n      ".join(
        f'<div class="stat-card"><span class="stat-value">{html.escape(v)}</span><span class="stat-label">{html.escape(lbl)}</span></div>'
        for v, lbl in hero_stats
    )
    canonical = f"{BASE_URL}/{slug}" if slug else f"{BASE_URL}/"
    p1_cls = ' class="current"' if active_part == 1 else ""
    p2_cls = ' class="current"' if active_part == 2 else ""

    page_html = f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description)}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:title" content="{html.escape(title)}">
  <meta property="og:description" content="{html.escape(og_description)}">
  <meta property="og:type" content="article">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{BASE_URL}/{og_image}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="stylesheet" href="style.css">
</head>
<body>
  <div class="progress-track" aria-hidden="true"><div class="progress-bar" id="progressBar"></div></div>

  <header class="topbar">
    <div class="topbar-left">
      <a class="topbar-brand" href="#top">Проект Азимова · 1939–2001</a>
      <nav class="series-switch" aria-label="Статьи цикла">
        <a href="index.html"{p1_cls}>Часть 1<span class="switch-sub"> · Эволюция идей</span></a>
        <a href="structural-grammar.html"{p2_cls}>Часть 2<span class="switch-sub"> · Грамматика</span></a>
      </nav>
    </div>
    <div class="topbar-actions">
      <button type="button" class="toc-toggle" id="tocToggle" aria-expanded="false" aria-controls="tocNav">Оглавление</button>
      <button type="button" class="theme-toggle" id="themeToggle" aria-label="Переключить тему">☾ Тёмная</button>
    </div>
  </header>

  <section class="hero" id="top">
    <p class="hero-kicker">{html.escape(kicker)}</p>
    <h1>{html.escape(title)}</h1>
    <p class="hero-meta">
      {meta_html}
    </p>
    <div class="hero-stats" aria-label="Ключевые параметры корпуса">
      {stats_html}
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
      {next_card_html}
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
    out_path.write_text(page_html, encoding="utf-8")
    print(f"Built {out_path.name} ({len(page_html):,} bytes, {len(toc_items)} sections).")


def main() -> None:
    stats = json.loads(PHASE_B_STATS_PATH.read_text(encoding="utf-8"))

    # Part 1 (index.html — exact URL preserved!)
    part1_svg = build_part1_svg()

    def hook_part1(rendered: str) -> str:
        table_wraps = list(re.finditer(r"</div>", rendered))
        if len(table_wraps) >= 2:
            pos = table_wraps[1].end()
            return rendered[:pos] + "\n" + part1_svg + "\n" + rendered[pos:]
        return rendered

    render_page(
        md_path=PART1_MD,
        out_path=PART1_HTML,
        slug="",
        active_part=1,
        kicker="Часть 1 · Корпусное и философское исследование",
        meta_spans=[
            "Диапазон: 1939–1995 (+ межавторские циклы до 2001)",
            "Метод: distant reading + close reading",
            "~5 600 слов · ~25 мин чтения",
        ],
        hero_stats=[
            ("167", "карточек произведений"),
            ("10,1 млн", "слов в полном корпусе"),
            ("95 / 27", "сольных / межавторских"),
            ("42", "локально проверенных цитаты"),
        ],
        description="Глубокое корпусное и литературно-философское исследование библиотеки Айзека Азимова (1939–1995): 167 произведений, более 10 млн слов, эволюция идей от рационализма к космическому патернализму.",
        og_description="Корпусный NLP-анализ и близкое чтение канона Азимова и 27 межавторских продолжений.",
        og_image="og-preview.png",
        next_card_html="""<a class="next-part-card" href="structural-grammar.html">
        <span class="next-part-kicker">Читать Часть 2 →</span>
        <span class="next-part-title">Грамматика мышления Айзека Азимова: структурный анализ 157 произведений (1939–2001)</span>
        <span class="next-part-sub">От частотности слов к форме текста, цепям Маркова, противофазе стиля и мысли и «эффекту фанфика» у продолжателей.</span>
      </a>""",
        pre_md_replacements=[
            ("В исходном каталоге [[Corpus_NLP_Overview]]", "В исходном корпусном каталоге"),
            ("в графе [[Zettelkasten_Guide]]", "в графе Zettelkasten"),
            ("| Ключевые узлы в Vault |", "| Ключевые тексты и темы |"),
        ],
        post_html_hook=hook_part1,
    )

    # Part 2 (structural-grammar.html)
    markov_svg = build_part2_markov_svg(stats)
    diachrony_svg = build_part2_diachrony_svg(stats)

    def hook_part2(rendered: str) -> str:
        rendered = rendered.replace("<!-- chart-markov-placeholder -->", markov_svg)
        rendered = rendered.replace("<!-- chart-diachrony-placeholder -->", diachrony_svg)
        return rendered

    render_page(
        md_path=PART2_MD,
        out_path=PART2_HTML,
        slug="structural-grammar.html",
        active_part=2,
        kicker="Часть 2 · Структурная нарратология и Distant Reading",
        meta_spans=[
            "Корпус v1.1: 157 уникальных произведений (0 дублей TF-IDF > 0,85)",
            "Метод: форма A2 + закрытый кодебук v1.0-frozen (Single-Pass Full Context)",
            "~25 мин чтения",
        ],
        hero_stats=[
            ("157", "уникальных произведений"),
            ("5,09 млн", "слов полного контекста"),
            ("0,79 / 1,30", "H(Out|Res) соло / эпигоны"),
            ("0 / 48", "краевых искажений внимания"),
        ],
        description="Структурный анализ 157 произведений корпуса Айзека Азимова (1939–2001): цепи Маркова, противофаза формы и мысли, парадокс невидимой прозы и сравнение с 26 межавторскими романами.",
        og_description="От словаря к архитектуре сюжета: детерминированные метрики формы, закрытый кодебук v1.0-frozen и асимметрия Маркова.",
        og_image="og-structural.png",
        next_card_html="""<a class="next-part-card" href="index.html">
        <span class="next-part-kicker">← Вернуться к Части 1</span>
        <span class="next-part-title">Проект Азимова: корпусное и философское исследование эволюции идей (1939–1995)</span>
        <span class="next-part-sub">Лексические кластеры 10,1 млн слов, история создания «Основания», диалектика автономии и патернализма и прямая речь автора.</span>
      </a>""",
        pre_md_replacements=[
            ("(часть исследования ([[Asimov_Philosophical_Analysis]]))", ""),
        ],
        post_html_hook=hook_part2,
    )


if __name__ == "__main__":
    main()
