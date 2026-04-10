from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter
import matplotlib.font_manager as fm

# ── Try to use a real CJK text font if available ──
available_fonts = {f.name for f in fm.fontManager.ttflist}
preferred_cjk_fonts = [
    'Noto Sans CJK SC',
    'Noto Sans CJK TC',
    'Source Han Sans SC',
    'Source Han Sans CN',
    'PingFang SC',
    'Hiragino Sans GB',
    'Microsoft YaHei',
    'SimHei',
    'Heiti SC',
    'WenQuanYi Zen Hei',
]
selected_cjk_font = next((font for font in preferred_cjk_fonts if font in available_fonts), None)
if selected_cjk_font:
    plt.rcParams['font.family'] = selected_cjk_font
    HAS_CJK = True
else:
    plt.rcParams['font.family'] = 'DejaVu Sans'
    HAS_CJK = False

plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = Path(__file__).resolve().parent

# ══════════════════════════════════════════════════════════
# 1. Job Category Definitions
# ══════════════════════════════════════════════════════════
# Each category: (label_en, label_cn, workforce_M, avg_comp_k_usd,
#                  L_max_penetration, k_steepness, t0_midpoint_year)
#
# L  = long-run ceiling: what fraction of this role's labor VALUE
#      can ultimately be displaced by LLM (not headcount, but output value)
# k  = logistic steepness (how fast adoption ramps)
# t0 = year when penetration reaches L/2

categories = [
    # ── Tier 1: Early & deep penetration ──
    ("Content/Copy Writing",    "内容/文案写作",     15,  35, 0.72, 0.9, 2025.5),
    ("Translation/Localization","翻译/本地化",        5,  35, 0.80, 1.0, 2025.0),
    ("Customer Support",        "客服/技术支持",     25,  28, 0.65, 0.7, 2026.0),
    ("Data Entry/Processing",   "数据录入/处理",     18,  22, 0.75, 0.8, 2025.5),
    ("Software Engineering",    "软件工程",          30,  72, 0.55, 0.65, 2026.5),

    # ── Tier 2: Medium penetration, ramping now ──
    ("Data Analysis/BI",        "数据分析/BI",       12,  55, 0.50, 0.6, 2027.0),
    ("Marketing/Advertising",   "市场营销/广告",     22,  45, 0.45, 0.55, 2027.0),
    ("Graphic/UI Design",       "平面/UI设计",       12,  45, 0.40, 0.5, 2027.5),
    ("Admin/Office Support",    "行政/办公支持",     55,  30, 0.50, 0.5, 2027.5),
    ("Accounting/Bookkeeping",  "会计/记账",         22,  38, 0.45, 0.5, 2027.5),

    # ── Tier 3: Slower adoption, regulated or high-trust ──
    ("Legal Professionals",     "法律专业",          12,  75, 0.35, 0.45, 2028.5),
    ("Financial Analysis",      "金融分析",          15,  80, 0.40, 0.5, 2028.0),
    ("HR/Recruiting",           "人力资源/招聘",     18,  42, 0.40, 0.45, 2028.0),
    ("Healthcare Admin",        "医疗行政",          22,  35, 0.35, 0.4, 2028.5),
    ("Management/Executive",    "管理/高管",         35,  95, 0.20, 0.35, 2029.0),

    # ── Tier 4: Late / resistant ──
    ("Clinical Medicine",       "临床医学",          32, 110, 0.15, 0.3, 2030.0),
    ("Education/Teaching",      "教育/教学",         45,  38, 0.25, 0.35, 2029.5),
    ("Research Scientists",     "科研人员",          12,  62, 0.30, 0.4, 2029.0),
    ("Regulatory/Compliance",   "监管/合规",         10,  55, 0.30, 0.4, 2029.0),
    ("Skilled Trades Mgmt",     "技工管理/调度",     20,  40, 0.15, 0.3, 2030.0),
]

# ── Parse into arrays ──
labels_en = [c[0] for c in categories]
labels_cn = [c[1] for c in categories]
labels = labels_cn if HAS_CJK else labels_en
workforce = np.array([c[2] for c in categories])        # millions
avg_comp  = np.array([c[3] for c in categories])         # $k/year
L_max     = np.array([c[4] for c in categories])
k_steep   = np.array([c[5] for c in categories])
t0_mid    = np.array([c[6] for c in categories])

# Total labor value per category ($B/year)
# M people × $k/person = $B  (e.g. 15M × $35k = $525B)
labor_value = workforce * avg_comp  # units: M × k$ = $B

total_knowledge_labor = labor_value.sum()
total_workforce = workforce.sum()

# ══════════════════════════════════════════════════════════
# 2. S-curve model
# ══════════════════════════════════════════════════════════
years = np.linspace(2023, 2035, 500)

def logistic(t, L, k, t0):
    """Penetration rate at time t."""
    return L / (1 + np.exp(-k * (t - t0)))

# Penetration matrix: (n_categories, n_timepoints)
pen_matrix = np.zeros((len(categories), len(years)))
for i in range(len(categories)):
    pen_matrix[i] = logistic(years, L_max[i], k_steep[i], t0_mid[i])

# Displaced value per category over time ($B)
displaced_matrix = pen_matrix * labor_value[:, None]

# Weighted aggregate penetration
total_displaced = displaced_matrix.sum(axis=0)
agg_penetration = total_displaced / total_knowledge_labor

# ══════════════════════════════════════════════════════════
# 3. LLM Provider Revenue Model
# ══════════════════════════════════════════════════════════
# Take rate declines over time due to inference cost deflation
# Start ~6% in 2024, declining ~25%/year
def take_rate(t):
    """Effective take rate (provider rev / displaced labor value)."""
    base = 0.06
    decay = 0.22  # annual decline rate
    return base * np.exp(-decay * (t - 2024))

take_rates = take_rate(years)
# But take rate has a floor (margin + value capture)
take_rates = np.maximum(take_rates, 0.008)

provider_rev = total_displaced * take_rates  # $B/year

# ══════════════════════════════════════════════════════════
# 4. Visualization
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(22, 28))
fig.patch.set_facecolor('#0d1117')

title_main = "LLM Labor Displacement: Penetration Model by Job Category" if not HAS_CJK else "LLM 劳动置换：分岗位渗透率模型"
fig.suptitle(title_main, fontsize=22, fontweight='bold', color='white', y=0.98)

# Color palette - grouped by tier
tier_colors = {
    0: ['#ff6b6b', '#ff8787', '#ffa8a8', '#ffc9c9', '#e03131'],  # Tier 1: reds
    1: ['#51cf66', '#69db7c', '#8ce99a', '#b2f2bb', '#2f9e44'],  # Tier 2: greens
    2: ['#339af0', '#4dabf7', '#74c0fc', '#a5d8ff', '#1971c2'],  # Tier 3: blues
    3: ['#fcc419', '#ffd43b', '#ffe066', '#ffec99', '#f08c00'],  # Tier 4: yellows
}

colors = []
for tier, indices in [(0, range(0,5)), (1, range(5,10)), (2, range(10,15)), (3, range(15,20))]:
    for j, _ in enumerate(indices):
        colors.append(tier_colors[tier][j])

# ── Panel 1: Individual S-curves ──
ax1 = fig.add_subplot(4, 1, 1)
ax1.set_facecolor('#161b22')
for i in range(len(categories)):
    ax1.plot(years, pen_matrix[i] * 100, color=colors[i], linewidth=1.8,
             alpha=0.85, label=labels[i])

ax1.set_ylabel('Penetration Rate (%)', color='white', fontsize=13)
ax1.set_title('Per-Category Penetration Curves (Logistic S-curves)' if not HAS_CJK else '各岗位渗透率曲线（Logistic S 型）',
              color='white', fontsize=15, pad=10)
ax1.set_xlim(2023, 2035)
ax1.set_ylim(0, 85)
ax1.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5, linewidth=1)
ax1.text(2026.4, 78, 'Now (2026.4)', color='#8b949e', fontsize=10)
ax1.legend(loc='upper left', ncol=4, fontsize=8.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white', framealpha=0.9)
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# ── Panel 2: Stacked area — displaced labor value by category ──
ax2 = fig.add_subplot(4, 1, 2)
ax2.set_facecolor('#161b22')

# Sort by tier for stacking
ax2.stackplot(years, displaced_matrix, colors=colors, alpha=0.8,
              labels=labels)
ax2.set_ylabel('Displaced Labor Value ($B/yr)', color='white', fontsize=13)
ax2.set_title('Cumulative Displaced Labor Value by Category' if not HAS_CJK else '各岗位累计置换劳动价值（$B/年）',
              color='white', fontsize=15, pad=10)
ax2.set_xlim(2023, 2035)
ax2.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5, linewidth=1)
ax2.legend(loc='upper left', ncol=4, fontsize=8, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white', framealpha=0.9)
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# ── Panel 3: Aggregate penetration curve ──
ax3 = fig.add_subplot(4, 1, 3)
ax3.set_facecolor('#161b22')

ax3.fill_between(years, agg_penetration * 100, alpha=0.3, color='#58a6ff')
ax3.plot(years, agg_penetration * 100, color='#58a6ff', linewidth=2.5)

# Mark key years
key_years = [2024, 2025, 2026, 2027, 2028, 2029, 2030, 2032, 2035]
for ky in key_years:
    idx = np.argmin(np.abs(years - ky))
    val = agg_penetration[idx] * 100
    ax3.plot(ky, val, 'o', color='#f0883e', markersize=7, zorder=5)
    ax3.annotate(f'{ky}: {val:.1f}%', xy=(ky, val),
                xytext=(10, 10), textcoords='offset points',
                color='#f0883e', fontsize=9.5, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color='#f0883e', lw=1))

ax3.set_ylabel('Weighted Avg Penetration (%)', color='white', fontsize=13)
ax3.set_title('Aggregate Penetration (Labor-Value Weighted)' if not HAS_CJK else '加权平均渗透率（按劳动价值加权）',
              color='white', fontsize=15, pad=10)
ax3.set_xlim(2023, 2035)
ax3.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5, linewidth=1)
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

# ── Panel 4: Provider Revenue + Take Rate ──
ax4 = fig.add_subplot(4, 1, 4)
ax4.set_facecolor('#161b22')

ax4.fill_between(years, provider_rev, alpha=0.3, color='#3fb950')
ax4.plot(years, provider_rev, color='#3fb950', linewidth=2.5, label='LLM Provider Revenue ($B/yr)')

ax4_twin = ax4.twinx()
ax4_twin.plot(years, take_rates * 100, color='#f97583', linewidth=2, linestyle='--',
              label='Take Rate (%)', alpha=0.8)
ax4_twin.set_ylabel('Take Rate (%)', color='#f97583', fontsize=13)
ax4_twin.tick_params(colors='#f97583')
ax4_twin.set_ylim(0, 7)

for ky in [2024, 2026, 2028, 2030, 2032, 2035]:
    idx = np.argmin(np.abs(years - ky))
    val = provider_rev[idx]
    ax4.plot(ky, val, 'o', color='#f0883e', markersize=7, zorder=5)
    ax4.annotate(f'${val:.0f}B', xy=(ky, val),
                xytext=(10, 10), textcoords='offset points',
                color='#f0883e', fontsize=10, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color='#f0883e', lw=1))

ax4.set_xlabel('Year', color='white', fontsize=13)
ax4.set_ylabel('Provider Revenue ($B/yr)', color='#3fb950', fontsize=13)
ax4.set_title('LLM Provider Revenue (Displaced Value × Take Rate)' if not HAS_CJK else 'LLM 供应商收入（置换价值 × Take Rate）',
              color='white', fontsize=15, pad=10)
ax4.set_xlim(2023, 2035)
ax4.axvline(x=2026.3, color='#8b949e', linestyle='--', alpha=0.5, linewidth=1)
ax4.tick_params(colors='#8b949e')
ax4.grid(True, alpha=0.15, color='#8b949e')

# Combine legends
lines1, labels1 = ax4.get_legend_handles_labels()
lines2, labels2 = ax4_twin.get_legend_handles_labels()
ax4.legend(lines1 + lines2, labels1 + labels2, loc='upper left', fontsize=10,
           facecolor='#21262d', edgecolor='#30363d', labelcolor='white')

for spine in ax4.spines.values():
    spine.set_color('#30363d')
for spine in ax4_twin.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.96])
plt.savefig(OUTPUT_DIR / 'penetration_model.png', dpi=150,
            facecolor='#0d1117', bbox_inches='tight')
print("Chart saved.")

# ══════════════════════════════════════════════════════════
# 5. Print Summary Table
# ══════════════════════════════════════════════════════════
print(f"\n{'='*90}")
print(f"  KNOWLEDGE WORKER LANDSCAPE SUMMARY")
print(f"{'='*90}")
print(f"  Total workforce modeled: {total_workforce:.0f}M people")
print(f"  Total labor value: ${total_knowledge_labor:.0f}B/year")
print(f"{'='*90}")
print(f"\n{'Category':<28} {'People(M)':>9} {'Comp($k)':>9} {'Value($B)':>9} {'L_max':>7} {'t0':>7}")
print(f"{'-'*80}")
for i in range(len(categories)):
    print(f"  {labels_en[i]:<26} {workforce[i]:>7.0f}   {avg_comp[i]:>7.0f}   {labor_value[i]:>7.0f}   {L_max[i]:>5.0%}   {t0_mid[i]:>7.1f}")

print(f"\n{'='*90}")
print(f"  PENETRATION & REVENUE PROJECTIONS")
print(f"{'='*90}")
print(f"  {'Year':<8} {'Agg Pen%':>10} {'Displaced($B)':>14} {'Take Rate':>10} {'Provider Rev($B)':>16}")
print(f"  {'-'*62}")
for ky in [2024, 2025, 2026, 2027, 2028, 2029, 2030, 2032, 2035]:
    idx = np.argmin(np.abs(years - ky))
    print(f"  {ky:<8} {agg_penetration[idx]*100:>9.2f}% {total_displaced[idx]:>13.0f} {take_rates[idx]*100:>9.2f}% {provider_rev[idx]:>15.0f}")

# ══════════════════════════════════════════════════════════
# 6. Density heatmap — penetration by workforce size
# ══════════════════════════════════════════════════════════
fig2, ax5 = plt.subplots(figsize=(20, 10))
fig2.patch.set_facecolor('#0d1117')
ax5.set_facecolor('#161b22')

# Create heatmap data: rows = categories (sorted by t0), cols = years
sort_idx = np.argsort(t0_mid)
heatmap_data = pen_matrix[sort_idx] * 100
sorted_labels = [labels_en[i] for i in sort_idx]
sorted_workforce = workforce[sort_idx]
sorted_labor_val = labor_value[sort_idx]

# Sample years for display
yr_sample_idx = np.array([np.argmin(np.abs(years - y)) for y in np.arange(2023, 2036, 0.5)])
heatmap_sampled = heatmap_data[:, yr_sample_idx]
yr_labels = [f'{y:.0f}' if y % 1 == 0 else '' for y in np.arange(2023, 2036, 0.5)]

im = ax5.imshow(heatmap_sampled, aspect='auto', cmap='YlOrRd', vmin=0, vmax=80,
                interpolation='bilinear')

ax5.set_yticks(range(len(sorted_labels)))
ylabels_display = [f"{sorted_labels[i]}  ({sorted_workforce[i]:.0f}M, ${sorted_labor_val[i]:.0f}B)"
                   for i in range(len(sorted_labels))]
ax5.set_yticklabels(ylabels_display, color='white', fontsize=10)

ax5.set_xticks(range(0, len(yr_labels), 2))
ax5.set_xticklabels([yr_labels[i] for i in range(0, len(yr_labels), 2)],
                     color='#8b949e', fontsize=10)
ax5.set_xlabel('Year', color='white', fontsize=13)

cbar = plt.colorbar(im, ax=ax5, pad=0.01)
cbar.set_label('Penetration Rate (%)', color='white', fontsize=12)
cbar.ax.tick_params(colors='#8b949e')

# Mark "now"
now_idx = np.argmin(np.abs(np.arange(2023, 2036, 0.5) - 2026.3))
ax5.axvline(x=now_idx, color='white', linestyle='--', alpha=0.7, linewidth=1.5)
ax5.text(now_idx + 0.3, -0.8, 'NOW', color='white', fontsize=11, fontweight='bold')

ax5.set_title('Penetration Density: Job Category × Time (sorted by adoption speed)' if not HAS_CJK
              else '渗透率密度：岗位 × 时间（按采纳速度排序）',
              color='white', fontsize=16, pad=15)

for spine in ax5.spines.values():
    spine.set_color('#30363d')

plt.tight_layout()
plt.savefig(OUTPUT_DIR / 'penetration_heatmap.png', dpi=150,
            facecolor='#0d1117', bbox_inches='tight')
print("\nHeatmap saved.")
