from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams['font.family'] = 'DejaVu Sans'
plt.rcParams['axes.unicode_minus'] = False

OUTPUT_DIR = Path(__file__).resolve().parent

# ══════════════════════════════════════════════════════════
# ONLY USE OBSERVABLES
# ══════════════════════════════════════════════════════════
# 1. Provider revenue (real)
# 2. Token pricing (real)
# 3. API call volume (partially disclosed)
# NO fake displacement denominators

# ── Real revenue anchors ──
data_t   = [2023.0, 2024.0, 2025.0, 2026.3]
data_rev = [4.8,    13.0,   34.6,   81.5]

# ── Real token pricing ($/M output, frontier) ──
# "Frontier" = best model available at that time
frontier_price = [
    (2023.25, 60.0, 'GPT-4'),
    (2023.85, 30.0, 'GPT-4 Turbo'),
    (2024.37, 10.0, 'GPT-4o'),
    (2024.50, 15.0, 'Sonnet 3.5'),
    (2025.60, 10.0, 'GPT-5'),
    (2025.80,  8.0, 'o3'),
    (2026.17, 25.0, 'Opus 4.6'),
    (2026.17, 15.0, 'Sonnet 4.6'),
]

# "GPT-4 equivalent" cheapest price
equiv_price = [
    (2023.25, 60.0),
    (2023.85, 30.0),
    (2024.37, 10.0),
    (2024.55, 0.60),    # 4o-mini
    (2024.98, 0.028),   # DeepSeek V3
    (2025.75, 0.42),    # DeepSeek V3.2
    (2026.17, 0.42),
]

# ── Decompose revenue = price × volume ──
# Token revenue / blended_price = total tokens sold
# Subscription revenue sits outside the price x volume decomposition.
# Blended price estimate (weighted across all tiers)
blended_price = [
    (2023.0,  45.0),   # almost all GPT-4
    (2024.0,   8.0),   # mix of 4o + some cheap
    (2025.0,   4.5),   # GPT-5 + lots of cheap routing
    (2026.3,   5.5),   # Opus/Sonnet premium + cheap routing
]
bp_t = [x[0] for x in blended_price]
bp_p = [x[1] for x in blended_price]


def consumer_sub(t):
    """Consumer subscription revenue ($B), not token-based."""
    if t <= 2024:
        return 3.0
    elif t <= 2026.3:
        return 3 + 15 * ((t - 2024) / 2.3) ** 1.5
    else:
        # Grows ~20%/yr then slows
        base = 18
        g = 8 + (20 - 8) * np.exp(-0.3 * (t - NOW))
        return base * (1 + g/100) ** (t - NOW)

# Implied token volume (trillions of output tokens / year)
implied_volume = []
for (t, rev), (_, price) in zip(zip(data_t, data_rev), blended_price):
    token_rev = max(rev - consumer_sub(t), 0)
    vol_T = token_rev * 1e3 / price  # $B × 1e3 / ($/Mtok) = M Mtok = T tokens
    implied_volume.append(vol_T)

iv_t = data_t
iv_v = implied_volume

# ══════════════════════════════════════════════════════════
# FORWARD MODEL: Revenue = Price trajectory × Volume trajectory
# ══════════════════════════════════════════════════════════
NOW = 2026.3
years = np.linspace(2023, 2036, 600)

# ── Price trajectory (3 scenarios) ──
# All scenarios share: frontier price declines but slower than old models
# Key insight from data: frontier price HELD at $10-25 range for 2 years
# while old-model-equivalent crashed to $0.03
# Blended depends on mix

def blended_price_fwd(t, scenario):
    """Blended $/M output token."""
    if t <= NOW:
        return np.interp(t, bp_t, bp_p)

    p_now = 5.5  # current blended

    if scenario == 'price_war':
        # Open source closes gap, aggressive competition
        # Blended drops ~30%/yr
        return max(p_now * np.exp(-0.35 * (t - NOW)), 0.4)

    elif scenario == 'tiered':
        # Frontier holds pricing, cheap tier crashes
        # Blended drops ~20%/yr (mix shifts to premium)
        return max(p_now * np.exp(-0.22 * (t - NOW)), 0.8)

    elif scenario == 'premium':
        # New capabilities (agents, reasoning) command premium
        # Blended drops only ~10%/yr
        return max(p_now * np.exp(-0.10 * (t - NOW)), 1.5)

# ── Volume trajectory (3 scenarios) ──
# Current implied volume: ~11.5T output tokens/yr (2026)
# Gemini: 85B API requests/month = ~1T/month (but not all output tokens)
# Volume growth drivers: more users, more agent loops, more tasks

def volume_fwd(t, scenario):
    """Trillions of output tokens / year."""
    if t <= NOW:
        return np.interp(t, iv_t, iv_v)

    v_now = iv_v[-1]

    # Volume follows logistic (S-curve), not exponential
    # There IS a ceiling: total addressable "thinking" is finite
    # Ceiling = all knowledge work tasks globally × tokens per task
    # Rough: 437M workers × 2000 hrs/yr × 50k tokens/hr = ~44,000T tokens/yr ceiling
    # But that ceiling itself rises as agents consume more tokens per task

    if scenario == 'decelerate':
        # Conservative ceiling, moderate saturation
        L = 500_000
        k = 0.50
        t0 = 2029.5
    elif scenario == 'steady':
        # Higher ceiling (agents consume more), moderate pace
        L = 600_000
        k = 0.50
        t0 = 2030.0
    elif scenario == 'explosive':
        # Agents spawn agents, much higher ceiling
        L = 1_500_000
        k = 0.50
        t0 = 2031.0

    v_now_actual = iv_v[-1]  # ~11,500 T
    # Keep the scenario shape anchored to the observed current volume.
    # Here L is a pre-anchor saturation parameter, not the final asymptote after scaling.
    raw = L / (1 + np.exp(-k * (t - t0)))
    raw_at_now = L / (1 + np.exp(-k * (NOW - t0)))
    scale = v_now_actual / raw_at_now
    return raw * scale

# ── Combine: 9 scenario matrix (3 price × 3 volume) ──
# But focus on 3 coherent narratives:

narratives = {
    'bear': {
        'label': 'Bear: price war + volume deceleration',
        'price': 'price_war',
        'volume': 'decelerate',
        'color': '#f97583',
    },
    'base': {
        'label': 'Base: tiered pricing + steady volume',
        'price': 'tiered',
        'volume': 'steady',
        'color': '#58a6ff',
    },
    'bull': {
        'label': 'Bull: premium pricing + explosive volume',
        'price': 'premium',
        'volume': 'explosive',
        'color': '#3fb950',
    },
}

# Compute revenue curves
rev_curves = {}
for name, cfg in narratives.items():
    rev = np.zeros_like(years)
    for i, t in enumerate(years):
        p = blended_price_fwd(t, cfg['price'])
        v = volume_fwd(t, cfg['volume'])
        rev[i] = p * v / 1e3  # $/Mtok × T tokens / 1e3 = $B
    rev_curves[name] = rev

consumer = np.array([consumer_sub(t) for t in years])

# Total = token revenue + consumer subscription
total_curves = {}
for name in narratives:
    total_curves[name] = rev_curves[name] + consumer


def smooth_series(values, window=20):
    """Simple moving average smoothing without SciPy."""
    if window <= 1 or len(values) < 3:
        return values
    half = window // 2
    padded = np.pad(values, (half, window - 1 - half), mode='edge')
    kernel = np.ones(window) / window
    return np.convolve(padded, kernel, mode='valid')

# ══════════════════════════════════════════════════════════
# PRINT
# ══════════════════════════════════════════════════════════
print("="*95)
print("HONEST MODEL: Revenue = Blended Price × Volume + Consumer Subscription")
print("="*95)

print(f"\n── Observable Decomposition (historical) ──")
print(f"  {'Year':<6} {'Revenue':>8} {'Blended $/M':>12} {'Volume(T tok)':>14} {'Consumer':>10}")
print(f"  {'-'*54}")
for t, rev, bp, vol in zip(data_t, data_rev, bp_p, iv_v):
    cons = consumer_sub(t)
    token_rev = rev - cons
    print(f"  {t:<6.1f} ${rev:>6.1f}B {bp:>10.1f} {vol:>13.1f}T ${cons:>8.1f}B")

print(f"\n── Forward Projections ──")
print(f"  {'Year':<6}", end="")
for name in narratives:
    print(f"  {name:>12}", end="")
print()
print(f"  {'-'*50}")

for ky in [2026, 2027, 2028, 2029, 2030, 2032, 2035]:
    idx = np.argmin(np.abs(years - ky))
    line = f"  {ky:<6}"
    for name in narratives:
        line += f"  ${total_curves[name][idx]:>10,.0f}B"
    print(line)

print(f"\n── Revenue Peaks ──")
for name, cfg in narratives.items():
    curve = total_curves[name]
    peak_idx = np.argmax(curve)
    idx_35 = np.argmin(np.abs(years - 2035))
    print(f"  {name:<6}: Peak ${curve[peak_idx]:,.0f}B at {years[peak_idx]:.1f} | "
          f"2035: ${curve[idx_35]:,.0f}B ({curve[idx_35]/curve[peak_idx]*100:.0f}%)")

# ══════════════════════════════════════════════════════════
# VISUALIZATION
# ══════════════════════════════════════════════════════════
fig = plt.figure(figsize=(22, 32))
fig.patch.set_facecolor('#0d1117')
fig.suptitle('Provider Revenue — Built From Observables Only\n'
             '(No fake displacement denominators)',
             fontsize=22, fontweight='bold', color='white', y=0.99)

# ── Panel 1: Price Trajectories ──
ax1 = fig.add_subplot(4, 1, 1)
ax1.set_facecolor('#161b22')

# Historical prices
fp_t = [x[0] for x in frontier_price]
fp_p = [x[1] for x in frontier_price]
fp_l = [x[2] for x in frontier_price]
ax1.semilogy(fp_t, fp_p, 's-', color='#3fb950', linewidth=2, markersize=7,
             label='Frontier model price', alpha=0.8)
for t, p, l in frontier_price:
    ax1.annotate(l, xy=(t, p), xytext=(5, 5), textcoords='offset points',
                color='#3fb950', fontsize=7, rotation=20)

ep_t = [x[0] for x in equiv_price]
ep_p = [x[1] for x in equiv_price]
ax1.semilogy(ep_t, ep_p, 'o-', color='#f97583', linewidth=2, markersize=7,
             label='GPT-4 equivalent (cheapest)', alpha=0.8)

# Blended
ax1.semilogy(bp_t, bp_p, 'D-', color='#ffd33d', linewidth=2.5, markersize=8,
             label='Enterprise blended price')

# Forward blended
for name, cfg in narratives.items():
    fwd_p = [blended_price_fwd(t, cfg['price']) for t in years[years >= NOW]]
    ax1.semilogy(years[years >= NOW], fwd_p, color=cfg['color'],
                 linewidth=2, linestyle='--', label=f'Fwd: {name}')

ax1.axvline(x=NOW, color='white', linestyle='--', alpha=0.5)
ax1.set_ylabel('$/M Output Tokens (log)', color='white', fontsize=13)
ax1.set_title('Token Pricing: Frontier Holds, Commodity Crashes',
              color='white', fontsize=16, pad=10)
ax1.set_xlim(2023, 2036)
ax1.set_ylim(0.05, 100)
ax1.legend(loc='lower left', fontsize=9, ncol=2, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax1.tick_params(colors='#8b949e')
ax1.grid(True, alpha=0.15, color='#8b949e', which='both')
for spine in ax1.spines.values():
    spine.set_color('#30363d')

# ── Panel 2: Volume Trajectories ──
ax2 = fig.add_subplot(4, 1, 2)
ax2.set_facecolor('#161b22')

# Historical volume
ax2.semilogy(iv_t, iv_v, 'o-', color='#ffd33d', linewidth=2.5, markersize=10,
             label='Implied token volume (from rev/price)', zorder=10)
for t, v in zip(iv_t, iv_v):
    ax2.annotate(f'{v:.0f}T', xy=(t, v), xytext=(0.2, 0),
                textcoords='offset points', color='#ffd33d',
                fontsize=10, fontweight='bold')

# Forward
for name, cfg in narratives.items():
    fwd_v = [volume_fwd(t, cfg['volume']) for t in years[years >= NOW]]
    ax2.semilogy(years[years >= NOW], fwd_v, color=cfg['color'],
                 linewidth=2.5, label=f'{cfg["label"]}')

ax2.axvline(x=NOW, color='white', linestyle='--', alpha=0.5)
ax2.set_ylabel('Trillions of Output Tokens / Year (log)', color='white', fontsize=13)
ax2.set_title('Token Volume: The Real Growth Driver',
              color='white', fontsize=16, pad=10)
ax2.set_xlim(2023, 2036)
ax2.legend(loc='upper left', fontsize=10, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax2.tick_params(colors='#8b949e')
ax2.grid(True, alpha=0.15, color='#8b949e', which='both')
for spine in ax2.spines.values():
    spine.set_color('#30363d')

# ── Panel 3: REVENUE (the answer) ──
ax3 = fig.add_subplot(4, 1, 3)
ax3.set_facecolor('#161b22')

# Real data
ax3.scatter(data_t, data_rev, color='#ffd33d', s=200, zorder=10,
            edgecolors='white', linewidth=2, label='Real data')
for t, r in zip(data_t, data_rev):
    lbl = f'{t:.0f}' if t == int(t) else 'Now'
    ax3.annotate(f'{lbl}: ${r:.0f}B', xy=(t, r),
                xytext=(t-0.9, r + 20),
                color='#ffd33d', fontsize=11, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color='#ffd33d', lw=1))

# Scenarios
for name, cfg in narratives.items():
    curve = total_curves[name]
    # Historical part (shared)
    hist_mask = years <= NOW
    ax3.plot(years[hist_mask], curve[hist_mask], color='#ffd33d',
             linewidth=2, alpha=0.5)
    # Forward
    fwd_mask = years >= NOW
    ax3.plot(years[fwd_mask], curve[fwd_mask], color=cfg['color'],
             linewidth=3, label=cfg['label'])
    ax3.fill_between(years[fwd_mask], curve[fwd_mask], alpha=0.06,
                     color=cfg['color'])

    # Peak
    peak_idx = np.argmax(curve)
    peak_val = curve[peak_idx]
    peak_yr = years[peak_idx]
    idx_35 = np.argmin(np.abs(years - 2035))

    y_off = {'bear': -35, 'base': 15, 'bull': 40}
    ax3.plot(peak_yr, peak_val, 'o', color=cfg['color'], markersize=10, zorder=5)
    ax3.annotate(f'Peak ${peak_val:.0f}B ({peak_yr:.0f})\n'
                 f'2035: ${curve[idx_35]:.0f}B',
                xy=(peak_yr, peak_val),
                xytext=(min(peak_yr+0.5, 2033), peak_val + y_off[name]),
                color=cfg['color'], fontsize=10.5, fontweight='bold',
                arrowprops=dict(arrowstyle='->', color=cfg['color'], lw=1.5))

# OpenAI implied
oai_pts = [(2027, 177), (2029, 286)]
ax3.scatter([x[0] for x in oai_pts], [x[1] for x in oai_pts],
            marker='D', color='white', s=80, zorder=8,
            edgecolors='#3fb950', linewidth=2,
            label="OpenAI implies (÷0.35)")
for t, v in oai_pts:
    ax3.annotate(f'${v}B', xy=(t, v), xytext=(t+0.3, v+10),
                color='white', fontsize=9)

ax3.axvline(x=NOW, color='white', linestyle='--', alpha=0.5, linewidth=1.5)
ax3.set_ylabel('Total Provider Revenue ($B/yr)', color='white', fontsize=14)
ax3.set_title('THE CURVE: Revenue = Price × Volume + Subscription',
              color='white', fontsize=16, pad=10)
ax3.set_xlim(2023, 2036)
ax3.legend(loc='upper left', fontsize=10, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax3.tick_params(colors='#8b949e')
ax3.grid(True, alpha=0.15, color='#8b949e')
for spine in ax3.spines.values():
    spine.set_color('#30363d')

# ── Panel 4: YoY Growth ──
ax4 = fig.add_subplot(4, 1, 4)
ax4.set_facecolor('#161b22')

# Real growth
real_g = []
for i in range(1, len(data_t)):
    dt = data_t[i] - data_t[i-1]
    g = (data_rev[i] / data_rev[i-1]) ** (1/dt) - 1
    real_g.append(g * 100)
rg_t = [(data_t[i]+data_t[i+1])/2 for i in range(len(data_t)-1)]

ax4.scatter(rg_t, real_g, color='#ffd33d', s=150, zorder=10,
            edgecolors='white', linewidth=1.5, label='Real growth')
for t, g in zip(rg_t, real_g):
    ax4.annotate(f'{g:.0f}%', xy=(t, g), xytext=(t+0.15, g+5),
                color='#ffd33d', fontsize=11, fontweight='bold')

# Forward growth
for name, cfg in narratives.items():
    curve = total_curves[name]
    dt = years[1] - years[0]
    growth = np.gradient(curve, dt) / curve * 100
    growth_s = smooth_series(growth, window=20)
    fwd_mask = years >= NOW
    ax4.plot(years[fwd_mask], growth_s[fwd_mask], color=cfg['color'],
             linewidth=2.5, label=cfg['label'])

ax4.axhline(y=0, color='#f97583', linewidth=2, linestyle='--', alpha=0.7,
            label='Zero growth')
ax4.axvline(x=NOW, color='white', linestyle='--', alpha=0.5)

# Find bear zero crossing
bear_curve = total_curves['bear']
dt = years[1] - years[0]
bear_g = smooth_series(np.gradient(bear_curve, dt) / bear_curve * 100, window=20)
for i in range(len(years)-1):
    if years[i] >= NOW and bear_g[i] > 0 and bear_g[i+1] <= 0:
        ax4.plot(years[i], 0, 'o', color='#f97583', markersize=12, zorder=5)
        ax4.annotate(f'Bear peaks: {years[i]:.0f}',
                    xy=(years[i], 0), xytext=(years[i]+0.5, 20),
                    color='#f97583', fontsize=12, fontweight='bold',
                    arrowprops=dict(arrowstyle='->', color='#f97583', lw=2))
        break

ax4.set_xlabel('Year', color='white', fontsize=14)
ax4.set_ylabel('Revenue Growth (%/yr)', color='white', fontsize=14)
ax4.set_title('Growth Deceleration',
              color='white', fontsize=16, pad=10)
ax4.set_xlim(2023, 2036)
ax4.set_ylim(-30, 200)
ax4.legend(loc='upper right', fontsize=10, facecolor='#21262d',
           edgecolor='#30363d', labelcolor='white')
ax4.tick_params(colors='#8b949e')
ax4.grid(True, alpha=0.15, color='#8b949e')
for spine in ax4.spines.values():
    spine.set_color('#30363d')

plt.tight_layout(rect=[0, 0, 1, 0.96])
plt.savefig(OUTPUT_DIR / 'honest_model.png', dpi=140,
            facecolor='#0d1117', bbox_inches='tight')
print("\nHonest model chart saved.")
