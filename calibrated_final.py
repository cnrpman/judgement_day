from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = Path(__file__).resolve().parent

# ══════════════════════════════════════════════════════════
# HARD ANCHORS — Real Data
# ══════════════════════════════════════════════════════════
# Total LLM provider market revenue ($B, annualized run rate)
anchor_t   = np.array([2023.0, 2024.0, 2025.0, 2026.3])
anchor_rev = np.array([4.8,    13.0,   34.6,   81.5])
# Growth: +171%, +166%, +136% (annualized)
# Deceleration: growth dropping ~15-30pp/yr

# OpenAI own projection (for itself, not market):
# 2026: $30B, 2027: $62B, 2029: $100B → at 35% share = $86B, $177B, $286B

NOW = 2026.3
NOW_REV = 81.5  # $B run rate

years_fwd = np.arange(2026.25, 2036.25, 0.25)  # forward only
years_all = np.arange(2023, 2036.25, 0.25)

# ══════════════════════════════════════════════════════════
# HISTORICAL: Interpolate real data (same for all scenarios)
# ══════════════════════════════════════════════════════════
hist_years = years_all[years_all <= NOW]
# Linear interpolation keeps all anchors exact and removes the SciPy dependency.
hist_rev = np.interp(hist_years, anchor_t, anchor_rev)

# ══════════════════════════════════════════════════════════
# FORWARD: Three scenarios diverge from NOW
# ══════════════════════════════════════════════════════════
# Current growth: ~136% annualized (from late 2025 run rate to now)
# All start from $81.5B and 136% growth

def forward_revenue(years, scenario):
    """Quarterly forward projection from NOW."""
    rev = np.zeros(len(years))
    rev[0] = NOW_REV
    dt = 0.25  # quarterly

    for i in range(1, len(years)):
        t = years[i]

        if scenario == 'structural':
            # Growth decelerates ~30pp/yr, hits zero ~2030, goes negative
            # This is our original thesis: take rate compression wins
            g_annual = max(136 - 35 * (t - NOW), -20)  # floor at -20%

        elif scenario == 'plateau':
            # Growth decelerates but floors at ~5% (subscription buffer)
            g_annual = 5 + (136 - 5) * np.exp(-0.55 * (t - NOW))

        elif scenario == 'bull':
            # Slower deceleration, floors at ~10%
            # Maps closer to OpenAI's own projections
            g_annual = 10 + (136 - 10) * np.exp(-0.42 * (t - NOW))

        g_quarterly = (1 + g_annual/100) ** dt - 1
        rev[i] = rev[i-1] * (1 + g_quarterly)

    return rev

scenarios = ['structural', 'plateau', 'bull']
colors = {'structural': '#f97583', 'plateau': '#58a6ff', 'bull': '#3fb950'}
labels = {
    'structural': 'Structural Decline (inverted U)',
    'plateau':    'Mesa / Plateau',
    'bull':       'Bull (provider→platform)',
}

fwd_revs = {s: forward_revenue(years_fwd, s) for s in scenarios}

# Stitch history + forward
def full_curve(scenario):
    fwd = fwd_revs[scenario]
    return np.concatenate([hist_rev, fwd[1:]])  # skip first fwd point (=NOW)

full_years = np.concatenate([years_all[years_all <= NOW], years_fwd[1:]])

# ── Displaced value ──
def displaced_value(t):
    L, k, t0 = 9200, 0.48, 2028.0
    return L / (1 + np.exp(-k * (t - t0))) + 200

displaced_all = displaced_value(full_years)

# ── Consumer fraction ──
def consumer_frac(t):
    return np.clip(0.18 + 0.30 * np.exp(-0.5 * (t - 2024)), 0.15, 0.55)

# ══════════════════════════════════════════════════════════
# PRINT CALIBRATION
# ══════════════════════════════════════════════════════════
print("="*85)
print("CALIBRATED MODEL — anchored to real data, diverges after NOW (2026.3)")
print("="*85)

print(f"\n── Historical (real data) ──")
for t, r in zip(anchor_t, anchor_rev):
    idx = np.argmin(np.abs(full_years - t))
    disp = displaced_all[idx]
    cf = consumer_frac(t)
    implied_tr = r * (1-cf) / disp * 100 if disp > 0 else 0
    print(f"  {t:.1f}: Rev ${r:.1f}B | Displaced ${disp:,.0f}B | "
          f"Consumer {cf*100:.0f}% | Implied TR {implied_tr:.1f}%")

print(f"\n── Forward Projections ──")
header = f"  {'Year':<6}"
for s in scenarios:
    header += f"  {s:>14}"
header += f"  {'Displaced':>10}  {'Growth(struct)':>14}"
print(header)
print(f"  {'-'*78}")

for ky in [2026, 2027, 2028, 2029, 2030, 2032, 2035]:
    line = f"  {ky:<6}"
    for s in scenarios:
        curve = full_curve(s)
        idx = np.argmin(np.abs(full_years - ky))
        line += f"  ${curve[idx]:>12,.0f}B"
    idx_d = np.argmin(np.abs(full_years - ky))
    # structural growth rate
    g = max(136 - 35 * (ky - NOW), -20)
    line += f"  ${displaced_all[idx_d]:>8,.0f}B  {g:>+12.0f}%"
    print(line)

# Peaks
print(f"\n── PEAKS ──")
for s in scenarios:
    curve = full_curve(s)
    peak_idx = np.argmax(curve)
    idx_35 = np.argmin(np.abs(full_years - 2035))
    print(f"  {s:<14}: Peak ${curve[peak_idx]:,.0f}B at {full_years[peak_idx]:.1f} | "
          f"2035: ${curve[idx_35]:,.0f}B ({curve[idx_35]/curve[peak_idx]*100:.0f}%)")

# ══════════════════════════════════════════════════════════
# VISUALIZATION
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(22, 26))
fig.patch.set_facecolor('#0d1117')
fig.suptitle('LLM Provider Revenue — Calibrated Model (April 2026)',
             fontsize=22, fontweight='bold', color='white', y=0.99)

# ── Panel 1: Revenue ──
ax1 = fig.add_subplot(3, 1, 1)
ax1.set_facecolor('#161b22')

# Real data points
ax1.scatter(anchor_t, anchor_rev, color='#ffd33d', s=180, zorder=10,
            label='Real data', edgecolors='white', linewidth=2)
for t, r in zip(anchor_t, anchor_rev):
    lbl = f'{t:.0f}' if t == int(t) else 'Now'
    ax1.annotate(f'{lbl}: ${r:.0f}B', xy=(t, r),
                xytext=(t-0.9, r+15), color='#ffd33d', fontsize=11,
                fontweight='bold',
                arrowprops=dict(arrowstyle='->', color='#ffd33d', lw=1))

# Historical (shared)
hist_yrs = full_years[full_years <= NOW]
ax1.plot(hist_yrs, hist_rev, color='#ffd33d', linewidth=2.5, linestyle='-', alpha=0.7)

# Forward scenarios
for s in scenarios:
    curve = full_curve(s)
    # Only plot forward part with full opacity
    fwd_mask = full_years >= NOW
    ax1.plot(full_years[fwd_mask], curve[fwd_mask],
             color=colors[s], linewidth=3, label=labels[s])
    ax1.fill_between(full_years[fwd_mask], curve[fwd_mask],
                     alpha=0.06, color=colors[s])

    # Peak annotation
    peak_idx = np.argmax(curve)
    peak_val = curve[peak_idx]
    peak_yr = full_years[peak_idx]
    idx_35 = np.argmin(np.abs(full_years - 2035))

    y_off = {'structural': -25, 'plateau': 10, 'bull': 25}
    ax1.plot(peak_yr, peak_val, 'o', color=colors[s], markersize=10, zorder=5)
    ax1.annotate(f'Peak ${peak_val:.0f}B ({peak_yr:.0f})\n'
                 f'2035: ${curve[idx_35]:.0f}B',
                xy=(peak_yr, peak_val),
                xytext=(min(peak_yr+0.8, 2034), peak_val + y_off[s]),
                color=colors[s], fontsize=10.5, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color=colors[s], lw=1.5))

# OpenAI implied projections
oai_t = [2027, 2029]
oai_mkt = [177, 286]
ax1.scatter(oai_t, oai_mkt, marker='D', color='white', s=80, zorder=8,
            edgecolors='#3fb950', linewidth=2,
            label="OpenAI's forecast implies")
for t, v in zip(oai_t, oai_mkt):
    ax1.annotate(f'OAI→${v:.0f}B', xy=(t, v), xytext=(t+0.3, v+10),
                color='white', fontsize=9.5)

ax1.axvline(x=NOW, color='white', linestyle='--', alpha=0.6, linewidth=1.5)
ax1.set_ylabel('Total Provider Revenue ($B/yr)', color='white', fontsize=14)
ax1.set_title('All scenarios share history, diverge from NOW',
              color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, 2036)
ax1.legend(loc='upper left', fontsize=10.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# ── Panel 2: Growth Rate ──
ax2 = fig.add_subplot(3, 1, 2)
ax2.set_facecolor('#161b22')

# Real growth rates
real_growth_rates = []
for i in range(1, len(anchor_t)):
    dt = anchor_t[i] - anchor_t[i-1]
    g = (anchor_rev[i] / anchor_rev[i-1]) ** (1/dt) - 1
    real_growth_rates.append(g * 100)
rgr_t = [(anchor_t[i] + anchor_t[i+1])/2 for i in range(len(anchor_t)-1)]

ax2.scatter(rgr_t, real_growth_rates, color='#ffd33d', s=150, zorder=10,
            edgecolors='white', linewidth=1.5, label='Real growth')
for t, g in zip(rgr_t, real_growth_rates):
    ax2.annotate(f'{g:.0f}%', xy=(t, g), xytext=(t+0.15, g+6),
                color='#ffd33d', fontsize=11, fontweight='bold')

# Forward growth by scenario
for s in scenarios:
    g_vals = []
    for t in years_fwd:
        if s == 'structural':
            g = max(136 - 35 * (t - NOW), -20)
        elif s == 'plateau':
            g = 5 + (136 - 5) * np.exp(-0.55 * (t - NOW))
        elif s == 'bull':
            g = 10 + (136 - 10) * np.exp(-0.42 * (t - NOW))
        g_vals.append(g)
    ax2.plot(years_fwd, g_vals, color=colors[s], linewidth=2.5, label=labels[s])

# Zero line
ax2.axhline(y=0, color='#f97583', linewidth=2, linestyle='--', alpha=0.7)
ax2.axvline(x=NOW, color='white', linestyle='--', alpha=0.5, linewidth=1.5)

# Mark where structural hits zero
zero_yr = NOW + 136/35
ax2.plot(zero_yr, 0, 'o', color='#f97583', markersize=12, zorder=5)
ax2.annotate(f'Revenue peaks\n{zero_yr:.1f}',
            xy=(zero_yr, 0), xytext=(zero_yr+0.5, 25),
            color='#f97583', fontsize=12, fontweight='bold',
            arrowprops=dict(arrowstyle='->', color='#f97583', lw=2))

ax2.set_ylabel('Annual Growth Rate (%)', color='white', fontsize=14)
ax2.set_title('Growth Deceleration Determines Everything',
              color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, 2036)
ax2.set_ylim(-30, 200)
ax2.legend(loc='upper right', fontsize=10.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# ── Panel 3: Implied Take Rate ──
ax3 = fig.add_subplot(3, 1, 3)
ax3.set_facecolor('#161b22')

for s in scenarios:
    curve = full_curve(s)
    cf = consumer_frac(full_years)
    disp_rev = curve * (1 - cf)
    implied_tr = np.clip(disp_rev / displaced_all * 100, 0, 15)
    ax3.plot(full_years, implied_tr, color=colors[s], linewidth=2.5,
             label=labels[s])

    # Annotate 2030 value
    idx_30 = np.argmin(np.abs(full_years - 2030))
    ax3.plot(2030, implied_tr[idx_30], 'o', color=colors[s], markersize=8, zorder=5)
    y_off = {'structural': -0.3, 'plateau': 0.3, 'bull': 0.6}
    ax3.annotate(f'{implied_tr[idx_30]:.1f}%',
                xy=(2030, implied_tr[idx_30]),
                xytext=(2030.5, implied_tr[idx_30] + y_off[s]),
                color=colors[s], fontsize=10, fontweight='bold')

ax3.axvline(x=NOW, color='white', linestyle='--', alpha=0.5, linewidth=1.5)
ax3.set_xlabel('Year', color='white', fontsize=14)
ax3.set_ylabel('Implied Take Rate (%)', color='white', fontsize=14)
ax3.set_title('Take Rate: What Each Revenue Path Requires to Be True',
              color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, 2036)
ax3.set_ylim(0, 8)
ax3.legend(loc='upper right', fontsize=10.5, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.97])
plt.savefig(OUTPUT_DIR / 'calibrated_final.png', dpi=140,
            facecolor='#0d1117', bbox_inches='tight')
print("\nFinal calibrated chart saved.")
