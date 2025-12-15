#!/usr/bin/env python3
"""
Demo script showing WiFi Optimizer in action with simulated data
"""

import sys
sys.path.insert(0, '/mnt/d/src/private/wifi_optimizer')
from wifi_optimizer import WiFiNetwork, ChannelAnalyzer, ChannelVisualizer, RecommendationEngine

# Simulate a realistic WiFi environment
print("Simulating WiFi environment scan...")
print("=" * 70)

networks = [
    # 2.4GHz networks on channel 1
    WiFiNetwork('aa:bb:cc:dd:ee:01', 'HomeNetwork', 2412, -42.0, 1),
    WiFiNetwork('aa:bb:cc:dd:ee:02', 'Guest', 2412, -65.0, 1),
    
    # 2.4GHz networks on channel 6 (congested)
    WiFiNetwork('aa:bb:cc:dd:ee:03', 'Neighbor1', 2437, -50.0, 6),
    WiFiNetwork('aa:bb:cc:dd:ee:04', 'Neighbor2', 2437, -55.0, 6),
    WiFiNetwork('aa:bb:cc:dd:ee:05', 'Neighbor3', 2437, -72.0, 6),
    
    # 2.4GHz networks on channel 11
    WiFiNetwork('aa:bb:cc:dd:ee:06', 'Office', 2462, -48.0, 11),
    
    # Hidden Zigbee networks (weak signals)
    WiFiNetwork('aa:bb:cc:dd:ee:07', '<hidden>', 2442, -78.0, 7),
    WiFiNetwork('aa:bb:cc:dd:ee:08', '<hidden>', 2447, -82.0, 8),
    
    # 5GHz networks
    WiFiNetwork('aa:bb:cc:dd:ee:09', 'HomeNetwork5G', 5180, -45.0, 36),
    WiFiNetwork('aa:bb:cc:dd:ee:0a', 'Neighbor5G', 5745, -60.0, 149),
]

print(f"Scanned {len(networks)} networks\n")

# Analyze
analyzer = ChannelAnalyzer(networks)
congestion = analyzer.analyze_congestion()
zigbee_ch = analyzer.detect_zigbee()

print(f"Detected Zigbee activity on channel ~{zigbee_ch}\n")

# Visualize
visualizer = ChannelVisualizer(congestion, zigbee_ch)
print(visualizer.visualize())

# Recommend
engine = RecommendationEngine(congestion, zigbee_ch)
recommendations = engine.generate_recommendations()

print("\n" + "=" * 70)
print("RECOMMENDATIONS")
print("=" * 70)

if recommendations['primary']:
    rec = recommendations['primary']
    print(f"\n✓ PRIMARY RECOMMENDATION: Channel {rec['channel']} ({rec['band']}, {rec['width']} MHz)")
    print(f"  Reason: {rec['reason']}")

if recommendations['alternatives']:
    print(f"\n✓ ALTERNATIVES:")
    for i, alt in enumerate(recommendations['alternatives'], 1):
        print(f"  {i}. Channel {alt['channel']} ({alt['band']}, {alt['width']} MHz)")
        print(f"     {alt['reason']}")

if recommendations['zigbee_advice']:
    print(f"\n⚠ ZIGBEE NOTICE:")
    print(f"  {recommendations['zigbee_advice']}")

print("\n" + "=" * 70)
print("Demo completed successfully!")
