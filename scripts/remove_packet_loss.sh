#!/bin/bash

echo "🌐 Removing packet loss..."

# Disable packet filtering
sudo pfctl -d 2>/dev/null

# Flush dummynet pipes
sudo dnctl -q flush

echo "✓ Packet loss removed!"
echo "Network back to normal."