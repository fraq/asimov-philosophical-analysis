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
from bs4 import BeautifulSoup, Comment, NavigableString
from markdown_it import MarkdownIt

SITE_DIR = Path(__file__).resolve().parent
BASE_URL = "https://fraq.github.io/asimov-philosophical-analysis"
VAULT_DASH = Path("/Users/mac/asimov/Asimov Vault/00_Dashboard")
PHASE_B_STATS_PATH = Path("/Users/mac/asimov/tools/book_analyzer/data/phase_b_stats.json")
MARKOV_STRESS_PATH = Path("/Users/mac/asimov/tools/book_analyzer/data/markov_stress_test.json")
GLOSSARY_PATH = SITE_DIR / "glossary.json"

PART1_MD = VAULT_DASH / "Asimov_Philosophical_Analysis.md"
PART2_MD = VAULT_DASH / "Asimov_Structural_Grammar_Essay.md"
APPENDIX_MD = VAULT_DASH / "Asimov_Structural_Methodology_Appendix.md"
PART1_HTML = SITE_DIR / "index.html"
PART2_HTML = SITE_DIR / "structural-grammar.html"
APPENDIX_HTML = SITE_DIR / "structural-appendix.html"

PAGE_SLUGS = {
    "Asimov_Philosophical_Analysis": "index.html",
    "Asimov_Structural_Grammar_Essay": "structural-grammar.html",
    "Asimov_Structural_Methodology_Appendix": "structural-appendix.html",
}

SKIP_GLOSSARY_TAGS = {
    "a", "code", "pre", "svg", "h1", "h2", "h3", "h4", "h5", "h6",
    "script", "style", "nav", "figcaption", "button",
}
SKIP_GLOSSARY_CLASSES = {"toc", "glossary-term", "next-part-card"}

# Clean display mapping for special wikilinks
SPECIAL_LINKS = {
    "Home": "главная",
    "Chronological_Reading_Order": "хронологический план",
    "Universe_Map": "карта вселенной",
    "Corpus_NLP_Overview": "корпусный NLP-каталог",
    "Structural_Analysis_Overview": "сводная структурная карта",
    "Zettelkasten_Guide": "Zettelkasten",
    "Asimov_Philosophical_Analysis": '<a href="index.html">Часть 1: «Эволюция идей»</a>',
    "Asimov_Structural_Grammar_Essay": '<a href="structural-grammar.html">Часть 2: «Грамматика мышления»</a>',
    "Asimov_Structural_Methodology_Appendix": '<a href="structural-appendix.html">Методологическое приложение</a>',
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
        anchor_suffix = ""
        base_raw = raw
        if "#" in raw:
            base_raw, heading = raw.split("#", 1)
            base_raw = base_raw.strip()
            m_sec = re.match(r"^\s*(\d+)\.", heading)
            if m_sec:
                anchor_suffix = f"#section-{m_sec.group(1)}"
        if base_raw in PAGE_SLUGS:
            return f'<a href="{PAGE_SLUGS[base_raw]}{anchor_suffix}">{html.escape(alias)}</a>'
        if base_raw.startswith("Оппозиция — "):
            if "_" in alias:
                return f'<code>{html.escape(alias)}</code>'
            return f'<span class="idea">«{html.escape(alias)}»</span>'
        if base_raw.startswith("Цикл — ") or base_raw in CHARACTERS:
            return html.escape(alias)
        if base_raw in ZETTELS:
            return f'<span class="idea">«{html.escape(alias)}»</span>'
        if re.match(r"^\d{4}\s*-\s*", base_raw):
            m_yr = re.match(r"^(.+?)\s*(\([^)]*\d{4}[^)]*\))$", alias)
            if m_yr:
                return f'<cite class="work">{html.escape(m_yr.group(1))}</cite><span class="year"> {html.escape(m_yr.group(2))}</span>'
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
    digits: int = 1,
    suffix: str = "",
    min_y: float = 0.0,
    show_plus: bool = False,
) -> str:
    w, h = 360, 250
    pad_l, pad_r, pad_t, pad_b = 46, 18, 28, 46
    pw = w - pad_l - pad_r
    ph = h - pad_t - pad_b
    span_y = max_y - min_y

    def y_pos(v: float) -> float:
        return pad_t + ph * (1.0 - (v - min_y) / span_y)

    def fmt_val(v: float) -> str:
        s = _fmt_ru(v, digits)
        if show_plus and v > 0:
            s = "+" + s
        return s.replace("-", "−") + suffix

    y0_axis = y_pos(0.0)
    grid = []
    for tick in ticks:
        y = y_pos(tick)
        is_zero = abs(tick) < 1e-9
        dash = "" if is_zero else ' stroke-dasharray="3,4"'
        stroke_w = "1.4" if is_zero else "1"
        stroke_col = "var(--ink-muted)" if is_zero else "var(--border)"
        tlbl = f"{tick:g}".replace(".", ",").replace("-", "−")
        if show_plus and tick > 0:
            tlbl = "+" + tlbl
        tlbl += suffix
        grid.append(
            f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w - pad_r}" y2="{y:.1f}" '
            f'stroke="{stroke_col}"{dash} stroke-width="{stroke_w}"/>'
            f'<text x="{pad_l - 7}" y="{y + 3.5:.1f}" text-anchor="end" '
            f'font-size="9.8" fill="var(--ink-muted)">{tlbl}</text>'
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
            yv = y_pos(val)
            if val >= 0:
                rect_y = yv
                bh = max(1.5, y0_axis - yv)
                lbl_y = rect_y - 5.5
            else:
                rect_y = y0_axis
                bh = max(1.5, yv - y0_axis)
                lbl_y = rect_y + bh + 11.5
            bars.append(
                f'<rect x="{x0:.1f}" y="{rect_y:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="3.5" fill="{color}"/>'
                f'<text x="{x0 + bar_w/2:.1f}" y="{lbl_y:.1f}" text-anchor="middle" '
                f'font-size="9.6" font-weight="700" fill="{color}">{fmt_val(val)}</text>'
            )
        lines = glbl.split("\n")
        if len(lines) == 1:
            x_labels.append(
                f'<text x="{cx:.1f}" y="{h - 14}" text-anchor="middle" font-size="10.0" font-weight="600" fill="var(--ink-soft)">{html.escape(lines[0])}</text>'
            )
        else:
            x_labels.append(
                f'<text x="{cx:.1f}" y="{h - 20}" text-anchor="middle" font-size="9.8" font-weight="600" fill="var(--ink-soft)">{html.escape(lines[0])}'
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


def build_part2_transitions_svg(stress: dict) -> str:
    t1 = stress["test1_permutation_bias"]
    ds = stress["test2_downsampling_shared_to_n19"]["shared_downsampled"]
    t3 = stress["test3_tautology_decoupling"]["decoupled_tests"]

    groups_a = ["Азимов романы\n(N=19)", "Продолжатели\n(даунсэмпл N=19)", "Азимов весь\n(N=124)"]
    pr_vals = [
        t1["canon_solo_novels"]["prob_to_res"]["delta_u_pct"],
        round(ds["delta_u_prob_to_res"]["mean"] * 100.0, 1),
        t1["canon_solo_all"]["prob_to_res"]["delta_u_pct"],
    ]
    ro_vals = [
        t1["canon_solo_novels"]["res_to_out"]["delta_u_pct"],
        round(ds["delta_u_res_to_out"]["mean"] * 100.0, 1),
        t1["canon_solo_all"]["res_to_out"]["delta_u_pct"],
    ]
    panel_a = _render_grouped_bar_panel(
        "Чистый эффект ΔU (п.п. сверх шума)",
        "U_obs − U_null, 10 000 перестановок",
        groups_a, [-15, 0, 15, 30, 45], 46.0,
        pr_vals, ro_vals,
        "var(--series-science)", "var(--series-ethics)",
        digits=1, min_y=-20.0, show_plus=True,
    )

    groups_b = ["Азимов романы\n(19 → 17)", "Продолжатели\n(26 → 20)", "Азимов весь\n(124 → 118)"]
    before_vals = [
        t1["canon_solo_novels"]["res_to_out"]["delta_u_pct"],
        t1["shared_universe_novels"]["res_to_out"]["delta_u_pct"],
        t1["canon_solo_all"]["res_to_out"]["delta_u_pct"],
    ]
    after_vals = [
        t3["canon_solo_novels"]["decoupled_res_to_out"]["delta_u_pct"],
        t3["shared_universe_novels"]["decoupled_res_to_out"]["delta_u_pct"],
        t3["canon_solo_all"]["decoupled_res_to_out"]["delta_u_pct"],
    ]
    panel_b = _render_grouped_bar_panel(
        "Тест на тавтологию кодебука (R → O)",
        "ΔU (п.п.) до и после снятия 4 склеенных кодов",
        groups_b, [-15, 0, 15, 30], 32.0,
        before_vals, after_vals,
        "var(--series-earth)", "var(--series-ethics)",
        digits=1, min_y=-18.0, show_plus=True,
    )
    return f"""
<figure class="chart-card" aria-label="Стресс-тест матрицы условных переходов: пермутационная поправка ΔU и тест на тавтологию">
  <figcaption>
    <div class="chart-title">Стресс-тест асимметрии переходов: чистый эффект ΔU (после поправки на малую выборку)</div>
    <div class="chart-subtitle">Вход P→R жёстко разводит группы при равном N=19 (0-й перцентиль); на N=124 связь R→O переживает очистку от тавтологий, а тест CMI (I=0,446 бит, p=0,0001) фиксирует совместную зависимость (Prob, Res)→Out</div>
  </figcaption>
  <div class="chart-grid">{panel_a}{panel_b}</div>
  <div class="chart-legend">
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-science);"></span>Панель А: вход <code>P → R</code></span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-ethics);"></span>Панель А: выход <code>R → O</code> / Панель Б: после очистки</span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-earth);"></span>Панель Б: все механизмы (до очистки)</span>
    <span class="legend-item">Маргинальная энтропия исходов (романы): <code>H(Out) = 1,465</code> vs <code>1,888</code> бит</span>
  </div>
</figure>
"""


def build_part2_diachrony_svg(stats: dict, stress: dict) -> str:
    eras_key = ["1939-1949", "1950-1959", "1960-1979", "1980-1995"]
    epochs = ["1939–49", "1950–59", "1960–79", "1980–95"]
    mtld_vals = [stats["B1_diachronic"]["format_control"]["canon_solo_short_story"][e]["a2"]["mtld_mean"] for e in eras_key]
    nf = stats["B1_diachronic"]["confounder_control_no_formulaic"]
    norm_vals = [nf[e]["cat"]["system_outcome"].get("norm_restored", {}).get("pct", 0.0) for e in eras_key]
    ord_vals = [nf[e]["cat"]["system_outcome"].get("order_superseded", {}).get("pct", 0.0) for e in eras_key]
    f_ord = stress["test5_fisher_era_shift"]["canon_core_no_formulaic"]["order_superseded_vs_other"]

    panel_a = _render_line_panel(
        "Словарная аскеза короткой прозы",
        "MTLD в сольных рассказах (canon_solo, шкала 0–120)",
        epochs, [0, 30, 60, 90, 120], 122.0,
        [("mtld", mtld_vals, "var(--series-earth)", [-10, -10, -10, -10], True)],
    )
    panel_b = _render_line_panel(
        "Сдвиг системного исхода (%)",
        "Ядро без формульных циклов (N=119)",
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
    <div class="chart-subtitle">Словарь рассказов неуклонно упрощается, а доля смены порядка в 1980–95 вырастает втрое относительно 1939–79 ({_fmt_ru(f_ord["early_pct"])}% → {_fmt_ru(f_ord["late_pct"])}%)</div>
  </figcaption>
  <div class="chart-grid">{panel_a}{panel_b}</div>
  <div class="chart-legend">
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-earth);"></span>MTLD рассказов ({_fmt_ru(mtld_vals[0])} → {_fmt_ru(mtld_vals[-1])})</span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-science);"></span>Возврат нормы ({_fmt_ru(norm_vals[0])}% → {_fmt_ru(norm_vals[-1])}%)</span>
    <span class="legend-item"><span class="legend-swatch" style="background: var(--series-ethics);"></span>Смена порядка ({_fmt_ru(f_ord["early_pct"])}% в 1939–79 → {_fmt_ru(f_ord["late_pct"])}% в 1980–95, рост втрое)</span>
  </div>
</figure>
"""


def convert_inline_math(text: str) -> str:
    """Convert inline LaTeX math ($...$) into clean semantic HTML without CDN dependencies."""
    # Keep "$p$-value" as one unified text node so glossary matching sees "p-value" cleanly.
    text = re.sub(r"\$p\$-value", "<em>p-value</em>", text)

    def repl(m: re.Match) -> str:
        s = m.group(1).strip()
        s = s.replace("{,}", ",")
        s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
        s = re.sub(r"\\frac\{([^}]*)\}\{([^}]*)\}", r"(\1 / \2)", s)
        s = s.replace(r"\sum", "Σ").replace(r"\log", "log")
        s = re.sub(r"\\Delta\s+", "Δ", s)
        s = s.replace(r"\Delta", "Δ")
        s = s.replace(r"\mid", " | ")
        s = s.replace(r"\perp", " ⊥ ")
        s = s.replace(r"\kappa", "κ")
        s = s.replace(r"\to", "→")
        s = s.replace(r"\ge", "≥").replace(r"\le", "≤")
        s = s.replace("-", "−")
        s = re.sub(r"_\{([^}]*)\}", r"<sub>\1</sub>", s)
        s = re.sub(r"_([A-Za-z0-9]+)", r"<sub>\1</sub>", s)
        # Clean stray whitespace around pipe
        s = re.sub(r"\s+\|\s+", " | ", s)
        return f'<span class="math">{s}</span>'

    # Only match math expressions (avoid currency amounts like "$3 641 ... $50 000")
    return re.sub(r"\$(?!\s)([^$\n]*?[\\A-Za-z=][^$\n]*?)(?<!\s)\$", repl, text)


def compile_glossary(glossary_path: Path) -> tuple[list[dict], list[tuple[str, re.Pattern]]]:
    entries = json.loads(glossary_path.read_text(encoding="utf-8"))
    compiled: list[tuple[str, re.Pattern]] = []
    for entry in entries:
        tid = entry["id"]
        for pat in entry["patterns"]:
            full = rf"(?<![А-Яа-яЁёA-Za-z0-9_])(?:{pat})(?![А-Яа-яЁёA-Za-z0-9_])"
            compiled.append((tid, re.compile(full, re.IGNORECASE | re.UNICODE)))
    return entries, compiled


def _is_skipped_node(node: NavigableString) -> bool:
    if isinstance(node, Comment):
        return True
    parent = node.parent
    while parent is not None and getattr(parent, "name", None) is not None:
        if parent.name == "[document]" or parent.attrs.get("id") == "__article_root__":
            break
        if parent.name in SKIP_GLOSSARY_TAGS:
            return True
        classes = set(parent.get("class") or [])
        if classes & SKIP_GLOSSARY_CLASSES:
            return True
        parent = parent.parent
    return False


def annotate_glossary(
    rendered_html: str,
    entries: list[dict],
    compiled_patterns: list[tuple[str, re.Pattern]],
) -> tuple[str, dict[str, dict], dict[str, int]]:
    """DOM-safely wrap the first occurrence of each glossary term per <h2> section."""
    entry_map = {e["id"]: e for e in entries}
    soup = BeautifulSoup(f'<div id="__article_root__">{rendered_html}</div>', "html.parser")
    root = soup.find(id="__article_root__")

    used_counts: dict[str, int] = {}
    seen_in_section: set[str] = set()

    for child in list(root.children):
        if getattr(child, "name", None) == "h2":
            seen_in_section = set()
            continue
        if isinstance(child, NavigableString):
            continue
        # Never enter top-level skipped blocks (e.g., figure/chart cards)
        if getattr(child, "name", None) in SKIP_GLOSSARY_TAGS:
            continue

        text_nodes = [
            tn for tn in list(child.descendants)
            if isinstance(tn, NavigableString) and not _is_skipped_node(tn) and tn.strip()
        ]
        for tn in text_nodes:
            src = str(tn)
            pos = 0
            pieces = []
            changed = False
            while pos < len(src):
                best = None
                for tid, regex in compiled_patterns:
                    if tid in seen_in_section:
                        continue
                    m = regex.search(src, pos)
                    if not m:
                        continue
                    cand = (m.start(), -(m.end() - m.start()), m.end(), tid)
                    if best is None or cand < best:
                        best = cand
                if best is None:
                    pieces.append(NavigableString(src[pos:]))
                    break
                start_i, _neg_len, end_i, tid = best
                if start_i > pos:
                    pieces.append(NavigableString(src[pos:start_i]))
                btn = soup.new_tag(
                    "button",
                    attrs={
                        "type": "button",
                        "class": "glossary-term",
                        "data-term": tid,
                        "aria-expanded": "false",
                    },
                )
                btn.string = src[start_i:end_i]
                pieces.append(btn)
                seen_in_section.add(tid)
                used_counts[tid] = used_counts.get(tid, 0) + 1
                changed = True
                pos = end_i

            if changed:
                # Re-add trailing text if loop broke early (already handled via pieces)
                anchor = tn
                for piece in pieces:
                    anchor.insert_after(piece)
                    anchor = piece
                tn.extract()

    out_html = "".join(str(c) for c in root.children)
    # Restore camelCase SVG attribute names that Python's html.parser lowercases.
    svg_attr_map = {
        "viewbox=": "viewBox=",
        "preserveaspectratio=": "preserveAspectRatio=",
        "textlength=": "textLength=",
    }
    for low, camel in svg_attr_map.items():
        out_html = out_html.replace(low, camel)

    page_glossary = {
        tid: {"title": entry_map[tid]["title"], "definition": entry_map[tid]["definition"]}
        for tid in sorted(used_counts)
    }
    return out_html, page_glossary, used_counts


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
    glossary_entries: list[dict],
    glossary_patterns: list[tuple[str, re.Pattern]],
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
    body_md = convert_inline_math(body_md)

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
    rendered, page_glossary, term_counts = annotate_glossary(rendered, glossary_entries, glossary_patterns)
    glossary_json_str = json.dumps(page_glossary, ensure_ascii=False).replace("</", "<\\/")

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
    p3_cls = ' class="current"' if active_part == 3 else ""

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
        <a href="structural-appendix.html"{p3_cls}>Приложение<span class="switch-sub"> · Методология</span></a>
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
  <div id="glossary-tooltip" class="glossary-tooltip" role="tooltip" hidden>
    <span class="glossary-tooltip-title"></span>
    <span class="glossary-tooltip-body"></span>
  </div>
  <script type="application/json" id="glossary-data">{glossary_json_str}</script>
  <script src="glossary.js" defer></script>
</body>
</html>
"""
    out_path.write_text(page_html, encoding="utf-8")
    total_wraps = sum(term_counts.values())
    print(f"Built {out_path.name} ({len(page_html):,} bytes, {len(toc_items)} sections, {len(term_counts)} unique glossary terms / {total_wraps} wraps).")
    print("  Terms:", ", ".join(f"{k}:{v}" for k, v in sorted(term_counts.items())))


def main() -> None:
    stats = json.loads(PHASE_B_STATS_PATH.read_text(encoding="utf-8"))
    stress = json.loads(MARKOV_STRESS_PATH.read_text(encoding="utf-8"))
    glossary_entries, glossary_patterns = compile_glossary(GLOSSARY_PATH)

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
        <span class="next-part-sub">От частотности слов к форме текста, матрице условных переходов, противофазе стиля и мысли и «эффекту фанфика» у продолжателей.</span>
      </a>""",
        pre_md_replacements=[
            ("В исходном каталоге [[Corpus_NLP_Overview]]", "В исходном корпусном каталоге"),
            ("в графе [[Zettelkasten_Guide]]", "в графе Zettelkasten"),
            ("| Ключевые узлы в Vault |", "| Ключевые тексты и темы |"),
        ],
        post_html_hook=hook_part1,
        glossary_entries=glossary_entries,
        glossary_patterns=glossary_patterns,
    )

    # Part 2 (structural-grammar.html)
    transitions_svg = build_part2_transitions_svg(stress)
    diachrony_svg = build_part2_diachrony_svg(stats, stress)

    def hook_part2(rendered: str) -> str:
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
            "Метод: метрики формы + закрытая сюжетная анкета (детали — в Приложении)",
            "~18 мин чтения",
        ],
        hero_stats=[
            ("157", "уникальных произведений"),
            ("104 → 79", "аскеза словаря (MTLD)"),
            ("14% → 42%", "смена порядка в 80-е (×3)"),
            ("0% / 26,9%", "подвешенных финалов"),
        ],
        description="Структурный анализ 157 произведений корпуса Айзека Азимова (1939–2001): свобода выбора инструмента, противофаза формы и мысли, парадокс невидимой прозы и зеркало 26 межавторских романов.",
        og_description="От словаря к архитектуре сюжета: как устроен творческий метод Азимова и чем он отличается от коммерческих продолжений.",
        og_image="og-structural.png",
        next_card_html="""<a class="next-part-card" href="structural-appendix.html">
        <span class="next-part-kicker">Открыть Методологическое приложение →</span>
        <span class="next-part-title">Полный статистический аппарат, калибровка и проверка валидности</span>
        <span class="next-part-sub">Кодебук v1.0-frozen, κ Коэна, децильный тест внимания, пермутационный стресс-тест, таблицы сопряжённости, точный тест Фишера и аудит слепых зон.</span>
      </a>
      <a class="next-part-card" href="index.html">
        <span class="next-part-kicker">← Вернуться к Части 1</span>
        <span class="next-part-title">Проект Азимова: корпусное и философское исследование эволюции идей (1939–1995)</span>
        <span class="next-part-sub">Лексические кластеры 10,1 млн слов, история создания «Основания», диалектика автономии и патернализма и прямая речь автора.</span>
      </a>""",
        pre_md_replacements=[],
        post_html_hook=hook_part2,
        glossary_entries=glossary_entries,
        glossary_patterns=glossary_patterns,
    )

    # Methodological Appendix (structural-appendix.html)
    def hook_appendix(rendered: str) -> str:
        return rendered.replace("<!-- chart-transitions-placeholder -->", transitions_svg)

    render_page(
        md_path=APPENDIX_MD,
        out_path=APPENDIX_HTML,
        slug="structural-appendix.html",
        active_part=3,
        kicker="Приложение к Части 2 · Методология и статистика",
        meta_spans=[
            "Полная доказательная база: слои A1–A3, стресс-тест и валидация",
            "Воспроизводимый расчёт: seed=42, 0 вызовов LLM при перепроверке",
            "~15 мин чтения",
        ],
        hero_stats=[
            ("157", "первичных произведений"),
            ("0,80–1,00", "κ Коэна (калибровка)"),
            ("0 / 48", "искажений внимания"),
            ("10 000", "перестановок (стресс-тест)"),
        ],
        description="Полное методологическое приложение к структурному анализу корпуса Айзека Азимова: корпусная гигиена A1, метрики формы A2, кодебук v1.0-frozen, пермутационный стресс-тест, точный тест Фишера, проверка flash vs pro и аудит слепых зон.",
        og_description="Таблицы сопряжённости, κ Коэна, даунсэмплинг, CMI, точный тест Фишера и Anti-Retcon аудит для 157 произведений корпуса Азимова.",
        og_image="og-structural.png",
        next_card_html="""<a class="next-part-card" href="structural-grammar.html">
        <span class="next-part-kicker">← Вернуться к Части 2</span>
        <span class="next-part-title">Грамматика мышления Айзека Азимова: структурный анализ 157 произведений (1939–2001)</span>
        <span class="next-part-sub">Основное эссе о свободе выбора инструмента, противофазе формы и мысли, «невидимой прозе» и эффекте фанфика.</span>
      </a>""",
        pre_md_replacements=[],
        post_html_hook=hook_appendix,
        glossary_entries=glossary_entries,
        glossary_patterns=glossary_patterns,
    )


if __name__ == "__main__":
    main()
