#!/usr/bin/env python3
import os
import re
import csv
from datetime import datetime

# Find all log files
log_dir = 'results/raw_logs'
log_files = [os.path.join(log_dir, f) for f in os.listdir(log_dir) if f.endswith('.txt')]

print(f"Found {len(log_files)} log files:")
for f in log_files:
    print(f"  - {f}")

all_data = []

for log_file in log_files:
    # Extract packet loss from filename
    match = re.search(r'loss_(\d+)pct', log_file)
    if not match:
        print(f"Skipping {log_file} (no packet loss info)")
        continue
    
    packet_loss = int(match.group(1))
    print(f"\nProcessing {os.path.basename(log_file)} ({packet_loss}% loss)...")
    
    # Read file
    with open(log_file, 'r') as f:
        lines = f.readlines()
    
    # Find round start/end pairs
    round_starts = []
    round_ends = []
    
    for line in lines:
        # Parse timestamp
        timestamp_match = re.match(r'(\d+:\d+:\d+\.\d+) ->', line)
        if not timestamp_match:
            continue
        
        timestamp_str = timestamp_match.group(1)
        
        # Convert to datetime (add dummy date)
        try:
            timestamp = datetime.strptime(timestamp_str, '%H:%M:%S.%f')
        except ValueError:
            continue
        
        # Check for round markers
        if "========== NEW FL ROUND ==========" in line:
            round_starts.append(timestamp)
        elif "Round completed successfully!" in line:
            round_ends.append(timestamp)
    
    print(f"  Found {len(round_starts)} round starts, {len(round_ends)} round ends")
    
    # Match starts with ends
    num_rounds = min(len(round_starts), len(round_ends))
    
    for i in range(num_rounds):
        start = round_starts[i]
        end = round_ends[i]
        
        # Calculate duration in milliseconds
        duration = (end - start).total_seconds() * 1000
        
        all_data.append({
            'packet_loss_percent': packet_loss,
            'round': i + 1,
            'total_round_time_ms': int(duration),
            'notes': f'{packet_loss}% loss'
        })
        print(f"    Round {i+1}: {int(duration)}ms")

# Sort by packet loss, then round
all_data.sort(key=lambda x: (x['packet_loss_percent'], x['round']))

# Write CSV
output_csv = 'results/packet_loss_results.csv'
os.makedirs(os.path.dirname(output_csv), exist_ok=True)

with open(output_csv, 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=['packet_loss_percent', 'round', 'total_round_time_ms', 'notes'])
    writer.writeheader()
    writer.writerows(all_data)

print(f"\n✓ CSV saved to: {output_csv}")
print(f"  Total rows: {len(all_data)}")

# Print summary
print("\n📊 Summary:")
loss_groups = {}
for d in all_data:
    loss = d['packet_loss_percent']
    if loss not in loss_groups:
        loss_groups[loss] = []
    loss_groups[loss].append(d['total_round_time_ms'])

for loss in sorted(loss_groups.keys()):
    times = loss_groups[loss]
    avg = sum(times) / len(times)
    min_t = min(times)
    max_t = max(times)
    std = (sum((t - avg)**2 for t in times) / len(times))**0.5
    print(f"  {loss:3d}% loss: {avg:6.0f}ms avg ± {std:4.0f}ms | {min_t:4d}ms min | {max_t:4d}ms max | n={len(times)}")

print("\n✅ Done! Now run: python3 results/analysis.py")