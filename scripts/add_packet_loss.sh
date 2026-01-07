#!/bin/bash

# Usage: ./add_packet_loss.sh 5

LOSS_PERCENT=$1

if [ -z "$LOSS_PERCENT" ]; then
    echo "Usage: ./add_packet_loss.sh <loss_percent>"
    echo "Example: ./add_packet_loss.sh 5"
    exit 1
fi

echo "🌐 Adding ${LOSS_PERCENT}% packet loss to WiFi (en0)..."

# Calculate packet loss ratio
PLR=$(echo "scale=4; $LOSS_PERCENT/100" | bc)

# Enable packet filtering first (required before applying rules)
sudo pfctl -e 2>/dev/null

# Create dummynet pipe with packet loss
sudo dnctl pipe 1 config plr $PLR

# Apply to WiFi interface (en0) using dummynet syntax
echo "dummynet out on en0 all pipe 1" | sudo pfctl -f -

echo "✓ ${LOSS_PERCENT}% packet loss applied!"
echo "To check: sudo pfctl -s rules"
echo "To remove: sudo pfctl -d && sudo dnctl -q flush"