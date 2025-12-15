# WiFi Optimizer

A Linux-based WiFi channel analyzer that scans nearby wireless networks, detects interference from Zigbee and other 2.4GHz devices, and recommends optimal router configuration parameters.

## Features

- 📡 Scans WiFi networks on 2.4GHz and 5GHz bands
- 🔍 Auto-detects wireless interfaces
- 📊 ASCII visualization of channel occupancy
- 🏠 Zigbee interference detection and analysis
- 💡 Smart channel recommendations based on congestion
- 📈 Signal strength analysis and overlap detection

## Requirements

### System Requirements
- Linux-based OS (tested on Ubuntu)
- Root/sudo privileges (required for WiFi scanning)
- Python 3.7 or higher

### System Dependencies
The script uses the `iw` tool for WiFi scanning. Install it with:

```bash
sudo apt-get update
sudo apt-get install iw
```

## Installation

### 1. Clone or download this repository

```bash
cd /path/to/wifi_optimizer
```

### 2. Set up Python virtual environment

Run the provided setup script:

```bash
bash setup.sh
```

Or manually:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Usage

### Basic Usage

Activate the virtual environment and run the script with sudo:

```bash
source venv/bin/activate
sudo venv/bin/python wifi_optimizer.py
```

The script will auto-detect your wireless interface and scan for networks.

### Command-Line Options

```bash
# Specify a wireless interface
sudo venv/bin/python wifi_optimizer.py -i wlan0

# Output results in JSON format
sudo venv/bin/python wifi_optimizer.py --json

# Force Zigbee channel for analysis (if auto-detection fails)
sudo venv/bin/python wifi_optimizer.py --zigbee-channel 20

# Combine options
sudo venv/bin/python wifi_optimizer.py -i wlan1 --json
```

### Options Reference

- `-i, --interface <name>`: Specify wireless interface (default: auto-detect)
- `--zigbee-channel <num>`: Manually specify Zigbee channel (11-26)
- `--json`: Output recommendations in JSON format
- `-h, --help`: Show help message

## Understanding the Output

### Channel Occupancy Visualization

The ASCII chart shows:
- **2.4GHz band**: Channels 1-13 with signal strength bars
- **5GHz band**: Available channels grouped by bandwidth
- **█**: Strong signal (-50 dBm or stronger)
- **▓**: Medium signal (-50 to -70 dBm)
- **░**: Weak signal (-70 to -85 dBm)
- **⚡**: Zigbee interference detected

### Recommendations

The script provides:
1. **Optimal channel**: Best channel for your router
2. **Alternative channels**: Backup options
3. **Channel width**: Recommended bandwidth (20/40/80 MHz)
4. **Band preference**: 2.4GHz vs 5GHz guidance
5. **Zigbee considerations**: How to minimize interference

## How It Works

1. **Network Scanning**: Uses `iw` to scan all visible WiFi networks
2. **Channel Analysis**: Calculates congestion by counting networks and signal strength
3. **Zigbee Detection**: Identifies 2.4GHz patterns typical of Zigbee networks
4. **Overlap Calculation**: Accounts for channel overlap (2.4GHz channels overlap ±5)
5. **Recommendation Engine**: Suggests optimal configuration based on:
   - Least congested channels
   - Non-overlapping channel selection (1, 6, 11 for 2.4GHz)
   - Zigbee interference avoidance
   - 5GHz preference when available

## Zigbee-WiFi Channel Overlap

Zigbee operates on 2.4GHz channels 11-26, which overlap with WiFi:

| WiFi Channel | Overlaps Zigbee Channels |
|--------------|--------------------------|
| 1 (2412 MHz) | 11-14                    |
| 6 (2437 MHz) | 15-20                    |
| 11 (2462 MHz)| 21-25                    |

**Best Practice**: If you have Zigbee devices, configure them on channel 25 or 26, and use WiFi channel 1 or 6.

## Troubleshooting

### "Permission denied" error
The script requires root privileges for WiFi scanning:
```bash
sudo venv/bin/python wifi_optimizer.py
```

### "No wireless interface found"
Check available interfaces:
```bash
iw dev
```
Then specify the interface manually:
```bash
sudo venv/bin/python wifi_optimizer.py -i wlan0
```

### "iw command not found"
Install the `iw` package:
```bash
sudo apt-get install iw
```

### No Zigbee networks detected
The script uses heuristics to detect Zigbee. You can manually specify:
```bash
sudo venv/bin/python wifi_optimizer.py --zigbee-channel 20
```

### Virtual environment not activating
Make sure you're using bash/zsh. For other shells:
```bash
# Fish shell
source venv/bin/activate.fish

# C shell
source venv/bin/activate.csh
```

## Examples

### Example Output

```
WiFi Channel Optimizer
======================

Scanning interface: wlan0
Found 12 networks (8 on 2.4GHz, 4 on 5GHz)

2.4GHz Channel Occupancy:
Ch  1 [████████░░] 3 networks, avg: -55 dBm
Ch  6 [██████████] 4 networks, avg: -48 dBm ⚡ Zigbee conflict
Ch 11 [████░░░░░░] 2 networks, avg: -62 dBm

5GHz Channel Occupancy:
Ch  36 [██░░░░░░░░] 1 network
Ch  48 [░░░░░░░░░░] 0 networks
Ch 149 [████░░░░░░] 2 networks

Recommendations:
================
✓ Primary: Channel 1 (2.4GHz, 20MHz)
  Reason: Low congestion, avoids Zigbee on channel 20
  
✓ Alternative: Channel 48 (5GHz, 80MHz)
  Reason: No interference, better bandwidth

⚠ Zigbee detected on channel ~20
  Consider: WiFi channel 1 or 11 to minimize interference
```

## License

MIT License - Feel free to use and modify as needed.

## Contributing

Suggestions and improvements welcome! This is a utility tool for optimizing home/office WiFi configurations.
