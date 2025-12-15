#!/usr/bin/env python3
"""
WiFi Optimizer - Analyze WiFi networks and recommend optimal router settings
Detects interference from Zigbee and other 2.4GHz devices
"""

import re
import subprocess
import sys
import argparse
import json
from collections import defaultdict
from typing import List, Dict, Tuple, Optional


class WiFiNetwork:
    """Represents a scanned WiFi network"""
    
    def __init__(self, bssid: str, ssid: str, frequency: int, signal: float, channel: int):
        self.bssid = bssid
        self.ssid = ssid
        self.frequency = frequency  # MHz
        self.signal = signal  # dBm
        self.channel = channel
        self.band = "2.4GHz" if frequency < 3000 else "5GHz"
        self.channel_width = 20  # Default, can be updated by parsing HT/VHT info
    
    def __repr__(self):
        return f"WiFiNetwork({self.ssid}, ch={self.channel}, {self.signal}dBm)"


class WiFiScanner:
    """Scans WiFi networks using the iw command"""
    
    # 2.4GHz channels mapping (channel: frequency in MHz)
    CHANNELS_24GHZ = {i: 2407 + (i * 5) for i in range(1, 14)}
    
    # 5GHz channels mapping (common channels)
    CHANNELS_5GHZ = {
        36: 5180, 40: 5200, 44: 5220, 48: 5240,
        52: 5260, 56: 5280, 60: 5300, 64: 5320,
        100: 5500, 104: 5520, 108: 5540, 112: 5560, 116: 5580, 120: 5600, 124: 5620, 128: 5640,
        132: 5660, 136: 5680, 140: 5700, 144: 5720,
        149: 5745, 153: 5765, 157: 5785, 161: 5805, 165: 5825
    }
    
    def __init__(self, interface: Optional[str] = None):
        self.interface = interface or self._auto_detect_interface()
        if not self.interface:
            raise RuntimeError("No wireless interface found. Use -i to specify one.")
    
    def _auto_detect_interface(self) -> Optional[str]:
        """Auto-detect wireless interface using 'iw dev'"""
        try:
            result = subprocess.run(['iw', 'dev'], capture_output=True, text=True, check=True)
            # Parse output to find interface name
            match = re.search(r'Interface\s+(\w+)', result.stdout)
            if match:
                return match.group(1)
        except (subprocess.CalledProcessError, FileNotFoundError):
            pass
        return None
    
    def scan(self) -> List[WiFiNetwork]:
        """Scan for WiFi networks"""
        try:
            result = subprocess.run(
                ['iw', 'dev', self.interface, 'scan'],
                capture_output=True,
                text=True,
                check=True
            )
            return self._parse_scan_output(result.stdout)
        except subprocess.CalledProcessError as e:
            if 'Operation not permitted' in e.stderr:
                raise RuntimeError("Permission denied. Run with sudo.")
            raise RuntimeError(f"Scan failed: {e.stderr}")
        except FileNotFoundError:
            raise RuntimeError("'iw' command not found. Install with: sudo apt-get install iw")
    
    def _parse_scan_output(self, output: str) -> List[WiFiNetwork]:
        """Parse iw scan output"""
        networks = []
        current_network = {}
        
        for line in output.split('\n'):
            # New BSS entry
            bss_match = re.match(r'^BSS\s+([0-9a-f:]+)', line)
            if bss_match:
                if current_network:
                    network = self._create_network(current_network)
                    if network:
                        networks.append(network)
                current_network = {'bssid': bss_match.group(1)}
                continue
            
            # Extract fields
            if 'freq:' in line:
                freq_match = re.search(r'freq:\s+(\d+)', line)
                if freq_match:
                    current_network['frequency'] = int(freq_match.group(1))
            
            elif 'signal:' in line:
                signal_match = re.search(r'signal:\s+([-\d.]+)', line)
                if signal_match:
                    current_network['signal'] = float(signal_match.group(1))
            
            elif 'SSID:' in line:
                ssid_match = re.search(r'SSID:\s+(.+)$', line)
                if ssid_match:
                    current_network['ssid'] = ssid_match.group(1).strip()
            
            elif 'DS Parameter set: channel' in line:
                channel_match = re.search(r'channel\s+(\d+)', line)
                if channel_match:
                    current_network['channel'] = int(channel_match.group(1))
            
            elif re.search(r'HT40|VHT80|VHT160', line):
                if 'VHT160' in line:
                    current_network['channel_width'] = 160
                elif 'VHT80' in line or 'HE80' in line:
                    current_network['channel_width'] = 80
                elif 'HT40' in line or 'HE40' in line:
                    current_network['channel_width'] = 40
        
        # Add last network
        if current_network:
            network = self._create_network(current_network)
            if network:
                networks.append(network)
        
        return networks
    
    def _create_network(self, data: dict) -> Optional[WiFiNetwork]:
        """Create WiFiNetwork object from parsed data"""
        if 'frequency' not in data or 'signal' not in data:
            return None
        
        frequency = data['frequency']
        
        # Determine channel from frequency if not provided
        if 'channel' not in data:
            channel = self._frequency_to_channel(frequency)
        else:
            channel = data['channel']
        
        if channel is None:
            return None
        
        network = WiFiNetwork(
            bssid=data.get('bssid', 'unknown'),
            ssid=data.get('ssid', '<hidden>'),
            frequency=frequency,
            signal=data['signal'],
            channel=channel
        )
        
        if 'channel_width' in data:
            network.channel_width = data['channel_width']
        
        return network
    
    def _frequency_to_channel(self, frequency: int) -> Optional[int]:
        """Convert frequency (MHz) to channel number"""
        # 2.4GHz band
        if 2400 <= frequency <= 2500:
            return (frequency - 2407) // 5
        
        # 5GHz band - find closest channel
        for channel, freq in self.CHANNELS_5GHZ.items():
            if freq == frequency:
                return channel
        
        return None


class ChannelAnalyzer:
    """Analyzes channel congestion and interference"""
    
    # Zigbee channel to frequency mapping
    ZIGBEE_CHANNELS = {i: 2405 + (i - 11) * 5 for i in range(11, 27)}
    
    def __init__(self, networks: List[WiFiNetwork]):
        self.networks = networks
        self.networks_24ghz = [n for n in networks if n.band == "2.4GHz"]
        self.networks_5ghz = [n for n in networks if n.band == "5GHz"]
    
    def analyze_congestion(self) -> Dict:
        """Analyze channel congestion for both bands"""
        congestion_24 = self._analyze_band(self.networks_24ghz, range(1, 14))
        congestion_5 = self._analyze_band(self.networks_5ghz, WiFiScanner.CHANNELS_5GHZ.keys())
        
        return {
            '2.4GHz': congestion_24,
            '5GHz': congestion_5
        }
    
    def _analyze_band(self, networks: List[WiFiNetwork], channels) -> Dict:
        """Analyze congestion for a specific band"""
        channel_data = defaultdict(lambda: {'count': 0, 'signals': [], 'networks': []})
        
        for network in networks:
            channel_data[network.channel]['count'] += 1
            channel_data[network.channel]['signals'].append(network.signal)
            channel_data[network.channel]['networks'].append(network)
        
        # Calculate average signal and congestion score
        result = {}
        for channel in channels:
            data = channel_data[channel]
            if data['count'] > 0:
                avg_signal = sum(data['signals']) / len(data['signals'])
                # Congestion score: weighted by count and signal strength
                # Stronger signals contribute more to congestion
                score = sum(max(0, sig + 100) for sig in data['signals']) * data['count']
            else:
                avg_signal = -100
                score = 0
            
            result[channel] = {
                'count': data['count'],
                'avg_signal': avg_signal,
                'score': score,
                'networks': data['networks']
            }
        
        return result
    
    def detect_zigbee(self) -> Optional[int]:
        """Attempt to detect Zigbee channel based on network patterns"""
        # Heuristic: Look for weak, hidden networks on typical Zigbee channels
        # Zigbee networks often appear as weak signals without SSID
        
        zigbee_candidates = []
        
        for network in self.networks_24ghz:
            # Zigbee characteristics:
            # - Weak signal (usually -70 to -90 dBm)
            # - Often hidden SSID or short SSID
            # - Operates on channels corresponding to Zigbee 11-26
            if (network.signal < -60 and 
                (network.ssid == '<hidden>' or len(network.ssid) < 4)):
                
                # Convert WiFi channel back to potential Zigbee channel
                freq = network.frequency
                for zigbee_ch, zigbee_freq in self.ZIGBEE_CHANNELS.items():
                    if abs(freq - zigbee_freq) < 10:  # Within 10 MHz
                        zigbee_candidates.append(zigbee_ch)
        
        if zigbee_candidates:
            # Return most common detected Zigbee channel
            return max(set(zigbee_candidates), key=zigbee_candidates.count)
        
        # Alternative: Look for pattern of regular weak signals across channels
        # Zigbee coordinator and devices create a mesh network
        weak_signals_by_channel = defaultdict(int)
        for network in self.networks_24ghz:
            if -90 < network.signal < -60:
                weak_signals_by_channel[network.channel] += 1
        
        # If we see multiple weak signals on a specific channel, might be Zigbee
        for channel, count in weak_signals_by_channel.items():
            if count >= 2:  # At least 2 weak signals
                # Map WiFi channel to Zigbee channel range
                if channel <= 3:
                    return 15  # Likely Zigbee 11-14 range
                elif channel <= 8:
                    return 20  # Likely Zigbee 15-20 range
                else:
                    return 25  # Likely Zigbee 21-26 range
        
        return None
    
    def get_zigbee_wifi_overlap(self, zigbee_channel: int) -> List[int]:
        """Get WiFi channels that overlap with given Zigbee channel"""
        if zigbee_channel not in self.ZIGBEE_CHANNELS:
            return []
        
        zigbee_freq = self.ZIGBEE_CHANNELS[zigbee_channel]
        overlapping_wifi = []
        
        # Zigbee bandwidth is ~2 MHz, WiFi is 20-22 MHz
        # Check which WiFi channels overlap
        for wifi_ch, wifi_freq in WiFiScanner.CHANNELS_24GHZ.items():
            # WiFi channel spans wifi_freq ± 11 MHz
            if abs(wifi_freq - zigbee_freq) < 15:  # Overlap threshold
                overlapping_wifi.append(wifi_ch)
        
        return overlapping_wifi


class ChannelVisualizer:
    """Creates ASCII visualization of channel occupancy"""
    
    def __init__(self, congestion_data: Dict, zigbee_channel: Optional[int] = None):
        self.congestion_24 = congestion_data.get('2.4GHz', {})
        self.congestion_5 = congestion_data.get('5GHz', {})
        self.zigbee_channel = zigbee_channel
    
    def visualize(self) -> str:
        """Generate ASCII visualization"""
        output = []
        output.append("\n" + "="*60)
        output.append("2.4GHz Channel Occupancy")
        output.append("="*60)
        
        # Visualize 2.4GHz
        for channel in range(1, 14):
            if channel in self.congestion_24:
                data = self.congestion_24[channel]
                bar = self._create_bar(data['avg_signal'], data['count'])
                zigbee_marker = ""
                
                # Mark Zigbee interference
                if self.zigbee_channel:
                    zigbee_wifi_overlap = self._get_zigbee_overlap(self.zigbee_channel)
                    if channel in zigbee_wifi_overlap:
                        zigbee_marker = " ⚡ Zigbee"
                
                output.append(
                    f"Ch {channel:2d} {bar} "
                    f"{data['count']} net(s), avg: {data['avg_signal']:.0f} dBm{zigbee_marker}"
                )
            else:
                output.append(f"Ch {channel:2d} {'░'*10} 0 networks")
        
        output.append("\n" + "="*60)
        output.append("5GHz Channel Occupancy (Selected Channels)")
        output.append("="*60)
        
        # Visualize 5GHz (show commonly used channels)
        common_5ghz = [36, 40, 44, 48, 52, 56, 60, 64, 100, 104, 108, 112, 
                       116, 120, 124, 128, 132, 136, 140, 149, 153, 157, 161, 165]
        
        for channel in common_5ghz:
            if channel in self.congestion_5:
                data = self.congestion_5[channel]
                bar = self._create_bar(data['avg_signal'], data['count'])
                output.append(
                    f"Ch {channel:3d} {bar} "
                    f"{data['count']} net(s), avg: {data['avg_signal']:.0f} dBm"
                )
        
        return "\n".join(output)
    
    def _create_bar(self, avg_signal: float, count: int) -> str:
        """Create signal strength bar"""
        # Normalize signal to 0-10 scale
        # -40 dBm (strong) = 10, -90 dBm (weak) = 0
        normalized = max(0, min(10, int((avg_signal + 90) / 5)))
        
        bar = ""
        for i in range(10):
            if i < normalized:
                if avg_signal > -50:
                    bar += "█"  # Strong
                elif avg_signal > -70:
                    bar += "▓"  # Medium
                else:
                    bar += "░"  # Weak
            else:
                bar += "░"
        
        return f"[{bar}]"
    
    def _get_zigbee_overlap(self, zigbee_channel: int) -> List[int]:
        """Determine which WiFi channels overlap with Zigbee channel"""
        # Simplified mapping
        if 11 <= zigbee_channel <= 14:
            return [1]
        elif 15 <= zigbee_channel <= 20:
            return [6]
        elif 21 <= zigbee_channel <= 26:
            return [11]
        return []


class RecommendationEngine:
    """Generates WiFi configuration recommendations"""
    
    def __init__(self, congestion_data: Dict, zigbee_channel: Optional[int] = None):
        self.congestion_24 = congestion_data.get('2.4GHz', {})
        self.congestion_5 = congestion_data.get('5GHz', {})
        self.zigbee_channel = zigbee_channel
    
    def generate_recommendations(self) -> Dict:
        """Generate channel recommendations"""
        recommendations = {
            'primary': None,
            'alternatives': [],
            'zigbee_advice': None,
            'reasoning': []
        }
        
        # Determine Zigbee-safe channels for 2.4GHz
        zigbee_conflict_channels = []
        if self.zigbee_channel:
            if 11 <= self.zigbee_channel <= 14:
                zigbee_conflict_channels = [1]
            elif 15 <= self.zigbee_channel <= 20:
                zigbee_conflict_channels = [6]
            elif 21 <= self.zigbee_channel <= 26:
                zigbee_conflict_channels = [11]
        
        # Find best 2.4GHz channel (1, 6, or 11)
        best_24_channels = self._find_best_channels_24ghz(avoid=zigbee_conflict_channels)
        
        # Find best 5GHz channel
        best_5_channels = self._find_best_channels_5ghz()
        
        # Decide primary recommendation
        if best_5_channels and best_5_channels[0]['score'] < best_24_channels[0]['score'] * 0.5:
            # 5GHz is significantly better
            primary = best_5_channels[0]
            recommendations['primary'] = {
                'channel': primary['channel'],
                'band': '5GHz',
                'width': self._recommend_width(primary['channel'], '5GHz'),
                'reason': f"Low congestion on 5GHz (score: {primary['score']:.0f})"
            }
            
            if best_24_channels:
                recommendations['alternatives'].append({
                    'channel': best_24_channels[0]['channel'],
                    'band': '2.4GHz',
                    'width': 20,
                    'reason': f"Best 2.4GHz option (score: {best_24_channels[0]['score']:.0f})"
                })
        else:
            # 2.4GHz is better or 5GHz not available
            primary = best_24_channels[0]
            reason = f"Lowest congestion on 2.4GHz (score: {primary['score']:.0f})"
            if zigbee_conflict_channels and primary['channel'] not in zigbee_conflict_channels:
                reason += f", avoids Zigbee on channel {self.zigbee_channel}"
            
            recommendations['primary'] = {
                'channel': primary['channel'],
                'band': '2.4GHz',
                'width': 20,
                'reason': reason
            }
            
            if best_5_channels:
                recommendations['alternatives'].append({
                    'channel': best_5_channels[0]['channel'],
                    'band': '5GHz',
                    'width': self._recommend_width(best_5_channels[0]['channel'], '5GHz'),
                    'reason': "Better bandwidth on 5GHz if devices support it"
                })
            
            # Add alternative 2.4GHz channel
            if len(best_24_channels) > 1:
                alt = best_24_channels[1]
                recommendations['alternatives'].append({
                    'channel': alt['channel'],
                    'band': '2.4GHz',
                    'width': 20,
                    'reason': f"Alternative 2.4GHz option (score: {alt['score']:.0f})"
                })
        
        # Zigbee advice
        if self.zigbee_channel:
            recommendations['zigbee_advice'] = (
                f"Zigbee detected on channel ~{self.zigbee_channel}. "
                f"Recommended WiFi channels to minimize interference: "
                f"{', '.join(str(c) for c in [1, 6, 11] if c not in zigbee_conflict_channels)}"
            )
        
        return recommendations
    
    def _find_best_channels_24ghz(self, avoid: List[int] = None) -> List[Dict]:
        """Find best 2.4GHz channels (only 1, 6, 11 non-overlapping)"""
        avoid = avoid or []
        candidates = [1, 6, 11]
        
        results = []
        for channel in candidates:
            if channel in avoid:
                continue
            
            score = self.congestion_24.get(channel, {}).get('score', 0)
            results.append({'channel': channel, 'score': score})
        
        return sorted(results, key=lambda x: x['score'])
    
    def _find_best_channels_5ghz(self) -> List[Dict]:
        """Find best 5GHz channels"""
        results = []
        for channel, data in self.congestion_5.items():
            results.append({'channel': channel, 'score': data['score']})
        
        return sorted(results, key=lambda x: x['score'])[:3]
    
    def _recommend_width(self, channel: int, band: str) -> int:
        """Recommend channel width based on congestion"""
        if band == '2.4GHz':
            return 20  # Always use 20 MHz on 2.4GHz to avoid overlap
        
        # For 5GHz, check congestion
        data = self.congestion_5.get(channel, {})
        if data.get('count', 0) == 0:
            return 80  # No interference, use wide channel
        elif data.get('count', 0) <= 2:
            return 40
        else:
            return 20


def main():
    parser = argparse.ArgumentParser(
        description="WiFi Channel Optimizer - Analyze and optimize router settings",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  sudo python wifi_optimizer.py                    # Auto-detect interface
  sudo python wifi_optimizer.py -i wlan0           # Specify interface
  sudo python wifi_optimizer.py --zigbee-channel 20  # Specify Zigbee channel
  sudo python wifi_optimizer.py --json             # JSON output
        """
    )
    
    parser.add_argument(
        '-i', '--interface',
        help='Wireless interface to scan (default: auto-detect)'
    )
    parser.add_argument(
        '--zigbee-channel',
        type=int,
        choices=range(11, 27),
        help='Zigbee channel number (11-26) for interference analysis'
    )
    parser.add_argument(
        '--json',
        action='store_true',
        help='Output recommendations in JSON format'
    )
    
    args = parser.parse_args()
    
    try:
        # Check for root privileges
        if subprocess.run(['id', '-u'], capture_output=True, text=True).stdout.strip() != '0':
            print("Warning: This script requires root privileges for WiFi scanning.")
            print("Please run with sudo: sudo python wifi_optimizer.py")
            sys.exit(1)
        
        # Initialize scanner
        print("WiFi Channel Optimizer")
        print("=" * 60)
        scanner = WiFiScanner(interface=args.interface)
        print(f"Scanning interface: {scanner.interface}")
        
        # Scan networks
        networks = scanner.scan()
        print(f"Found {len(networks)} networks "
              f"({len([n for n in networks if n.band == '2.4GHz'])} on 2.4GHz, "
              f"{len([n for n in networks if n.band == '5GHz'])} on 5GHz)")
        
        # Analyze channels
        analyzer = ChannelAnalyzer(networks)
        congestion = analyzer.analyze_congestion()
        
        # Detect Zigbee
        zigbee_channel = args.zigbee_channel
        if not zigbee_channel:
            zigbee_channel = analyzer.detect_zigbee()
            if zigbee_channel:
                print(f"Detected potential Zigbee activity on channel ~{zigbee_channel}")
        
        # Visualize (if not JSON mode)
        if not args.json:
            visualizer = ChannelVisualizer(congestion, zigbee_channel)
            print(visualizer.visualize())
        
        # Generate recommendations
        engine = RecommendationEngine(congestion, zigbee_channel)
        recommendations = engine.generate_recommendations()
        
        # Output recommendations
        if args.json:
            print(json.dumps(recommendations, indent=2))
        else:
            print("\n" + "="*60)
            print("RECOMMENDATIONS")
            print("="*60)
            
            if recommendations['primary']:
                rec = recommendations['primary']
                print(f"\n✓ PRIMARY: Channel {rec['channel']} ({rec['band']}, {rec['width']} MHz)")
                print(f"  Reason: {rec['reason']}")
            
            if recommendations['alternatives']:
                print("\n✓ ALTERNATIVES:")
                for i, alt in enumerate(recommendations['alternatives'], 1):
                    print(f"  {i}. Channel {alt['channel']} ({alt['band']}, {alt['width']} MHz)")
                    print(f"     Reason: {alt['reason']}")
            
            if recommendations['zigbee_advice']:
                print(f"\n⚠ ZIGBEE INTERFERENCE:")
                print(f"  {recommendations['zigbee_advice']}")
            
            print("\n" + "="*60)
        
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nScan interrupted by user")
        sys.exit(0)


if __name__ == '__main__':
    main()
