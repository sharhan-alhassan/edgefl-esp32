#!/usr/bin/env python3
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# Load data
df = pd.read_csv('results/packet_loss_results.csv')

print("="*60)
print("EdgeFL: Packet Loss Impact Analysis")
print("="*60)
print(f"\nDataset: {len(df)} total rounds\n")

# Summary statistics
summary = df.groupby('packet_loss_percent')['total_round_time_ms'].agg([
    'count', 'mean', 'std', 'min', 'max'
]).round(2)

print("Summary Statistics:")
print(summary)
print()

# Calculate change vs baseline
baseline = summary.loc[0, 'mean']
print("Change vs Baseline:")
for loss in summary.index:
    if loss > 0:
        increase = ((summary.loc[loss, 'mean'] - baseline) / baseline) * 100
        print(f"  {loss:2d}% loss: {increase:+6.1f}% ({summary.loc[loss, 'mean']:.0f}ms vs {baseline:.0f}ms)")

# Create visualization
fig, axes = plt.subplots(1, 2, figsize=(14, 5))

# Plot 1: Bar chart with error bars
ax1 = axes[0]
losses = summary.index
means = summary['mean']
stds = summary['std']

bars = ax1.bar(losses, means, yerr=stds, capsize=5, 
               color=['#2ecc71', '#f39c12', '#e74c3c'], alpha=0.8, edgecolor='black', linewidth=1.5)
ax1.set_xlabel('Packet Loss (%)', fontsize=12, fontweight='bold')
ax1.set_ylabel('FL Round Time (ms)', fontsize=12, fontweight='bold')
ax1.set_title('Impact of WiFi Packet Loss on FL Performance', fontsize=14, fontweight='bold')
ax1.grid(axis='y', alpha=0.3, linestyle='--')
ax1.set_xticks(losses)
ax1.set_axisbelow(True)

# Add value labels on bars
for bar, mean, std in zip(bars, means, stds):
    height = bar.get_height()
    ax1.text(bar.get_x() + bar.get_width()/2., height + std + 20,
             f'{mean:.0f}ms\n±{std:.0f}',
             ha='center', va='bottom', fontsize=9, fontweight='bold')

# Plot 2: Box plot
ax2 = axes[1]
data_by_loss = [df[df['packet_loss_percent'] == loss]['total_round_time_ms'] 
                for loss in sorted(df['packet_loss_percent'].unique())]

bp = ax2.boxplot(data_by_loss, labels=sorted(df['packet_loss_percent'].unique()),
                 patch_artist=True, notch=True, widths=0.6)

# Color boxes
colors = ['#2ecc71', '#f39c12', '#e74c3c']
for patch, color in zip(bp['boxes'], colors):
    patch.set_facecolor(color)
    patch.set_alpha(0.8)
    patch.set_edgecolor('black')
    patch.set_linewidth(1.5)

# Style whiskers and caps
for whisker in bp['whiskers']:
    whisker.set(linewidth=1.5, linestyle='-', color='black')
for cap in bp['caps']:
    cap.set(linewidth=1.5, color='black')
for median in bp['medians']:
    median.set(linewidth=2, color='darkred')

ax2.set_xlabel('Packet Loss (%)', fontsize=12, fontweight='bold')
ax2.set_ylabel('FL Round Time (ms)', fontsize=12, fontweight='bold')
ax2.set_title('Distribution of Round Times', fontsize=14, fontweight='bold')
ax2.grid(axis='y', alpha=0.3, linestyle='--')
ax2.set_axisbelow(True)

plt.tight_layout()
plt.savefig('results/packet_loss_chart.png', dpi=300, bbox_inches='tight')
print("\n✓ Chart saved to: results/packet_loss_chart.png")

plt.show()

# Detailed per-round analysis
print("\n" + "="*60)
print("Per-Round Breakdown:")
print("="*60)
for loss in sorted(df['packet_loss_percent'].unique()):
    print(f"\n{loss}% Packet Loss:")
    rounds = df[df['packet_loss_percent'] == loss].sort_values('round')
    for _, row in rounds.iterrows():
        print(f"  Round {row['round']}: {row['total_round_time_ms']:.0f}ms")

# Export summary table
summary_export = summary.copy()
summary_export['change_vs_baseline_%'] = ((summary_export['mean'] - baseline) / baseline * 100).round(1)
summary_export.to_csv('results/summary_statistics.csv')
print("\n✓ Summary table saved to: results/summary_statistics.csv")