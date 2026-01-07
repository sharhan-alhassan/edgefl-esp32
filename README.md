# EdgeFL: Real-World Federated Learning on ESP32

**Measuring WiFi packet loss impact on federated learning—extending Marco Canini's REFL (EuroSys'23)**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 🎯 Motivation

Existing federated learning research simulates network heterogeneity. This project measures **real** FL performance under **real** WiFi packet loss using an ESP32 microcontroller.

**Key Question:** How does realistic packet loss affect FL convergence time in resource-constrained IoT deployments?

## 🔬 Key Findings

| Packet Loss | Median | Mean | Std Dev | Max | Variance Growth |
|-------------|--------|------|---------|-----|-----------------|
| 0% (baseline) | 450ms | 483ms | ±303ms | 1.3s | 1.0× |
| 5% (typical) | 350ms | 724ms | ±810ms | 2.4s | 2.7× |
| 10% (congested) | 400ms | 885ms | ±1414ms | 4.8s | 4.7× |

**Critical Insight:** Bimodal distribution—70% of rounds complete faster under packet loss (median improves), but 10% catastrophically stall (tail latency explodes).

![Results](results/packet_loss_chart.png)

### Implications for Canini's Research

1. **REFL's adaptive timeout validated:** Early detection saves 3-4s per stalled round
2. **Participant selection must use P95/P99:** Mean latency is misleading (724ms vs 350ms median)
3. **Simulations miss non-monotonic effects:** Fixed slowdown models can't capture bimodal behavior

## 🛠️ Setup

**Hardware:**
- ESP32-DevKit-V1 (240MHz, 520KB RAM)
- MacBook Pro M4 (parameter server)
- Home WiFi with controlled packet loss (macOS dnctl + pfctl)

**Model:**
- Binary logistic regression (MNIST 0 vs 1)
- 785 parameters, ~3KB per round
- SGD optimizer (lr=0.01)

## 🚀 Quick Start
```bash
# 1. Server
pip install flask numpy
python3 server.py

# 2. ESP32
# Upload EdgeFL_ESP32.ino via Arduino IDE
# Configure WiFi credentials + server IP

# 3. Automated testing
pip install pyserial
sudo python3 data/collect_fl_data.py

# 4. Analysis
python3 results/extract_csv_from_timestamps.py
python3 results/analysis.py
```

## 📊 Repository Structure
```
EdgeFL/
├── README.md (this file)
├── server.py (Flask parameter server)
├── EdgeFL_ESP32/
│   └── EdgeFL_ESP32.ino (ESP32 client code)
├── data/
│   └── collect_fl_data.py (Automated testing script)
├── results/
│   ├── packet_loss_results.csv (Aggregated results)
│   └── raw_logs/
│       ├── loss_0pct_010850.txt
│       ├── loss_5pct_XXXXXX.txt
│       └── loss_10pct_XXXXXX.txt
└── photos/
    ├── setup.jpg
    ├── esp32_serial.png
    └── packet_loss_config.png
```

## 🔮 Future Work

- Deploy to 5+ heterogeneous devices (ESP32, RPi Zero, RPi 4)
- Implement REFL's participant selection algorithm
- Test GRACE gradient compression under packet loss
- Measure energy consumption with INA219 sensor
- Real MNIST training with accuracy convergence

## 📚 Related Work

- **REFL** (Canini et al., EuroSys'23): Resource-efficient FL with participant selection
- **GRACE** (Xu et al., ICDCS'21): Gradient compression framework
- **Heterogeneous FL** (Abdelmoniem et al., EuroMLSys'22): Impact of device heterogeneity
- **AppListener** (Ni et al., USENIX Security'23): RF side-channel attacks

## 📧 Contact

Built by Sharhan for KAUST PhD application (Fall 2026)  
Targeting: Prof. Marco Canini (SANDS Lab) + Prof. Tao Ni (IoT Security)

**Timeline:** Prototype built in 3 days (Jan 7-9, 2026) to demonstrate execution speed

## 📄 License

MIT License
