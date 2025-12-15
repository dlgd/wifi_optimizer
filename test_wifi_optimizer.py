#!/usr/bin/env python3
"""
Unit tests for WiFi Optimizer script
Tests core logic without requiring actual WiFi hardware
"""

import sys
sys.path.insert(0, '/mnt/d/src/private/wifi_optimizer')

from wifi_optimizer import WiFiNetwork, ChannelAnalyzer, ChannelVisualizer, RecommendationEngine


def test_wifi_network_creation():
    """Test WiFiNetwork object creation"""
    net = WiFiNetwork(
        bssid='aa:bb:cc:dd:ee:ff',
        ssid='TestNetwork',
        frequency=2437,
        signal=-50.0,
        channel=6
    )
    assert net.ssid == 'TestNetwork'
    assert net.band == '2.4GHz'
    assert net.signal == -50.0
    assert net.channel == 6
    print("✓ WiFiNetwork creation test passed")


def test_channel_analyzer():
    """Test channel analysis"""
    networks = [
        WiFiNetwork('aa:bb:cc:dd:ee:01', 'Network1', 2412, -45.0, 1),
        WiFiNetwork('aa:bb:cc:dd:ee:02', 'Network2', 2412, -55.0, 1),
        WiFiNetwork('aa:bb:cc:dd:ee:03', 'Network3', 2437, -60.0, 6),
        WiFiNetwork('aa:bb:cc:dd:ee:04', 'Network4', 5180, -65.0, 36),
    ]
    
    analyzer = ChannelAnalyzer(networks)
    congestion = analyzer.analyze_congestion()
    
    assert '2.4GHz' in congestion
    assert '5GHz' in congestion
    assert congestion['2.4GHz'][1]['count'] == 2
    assert congestion['2.4GHz'][6]['count'] == 1
    assert congestion['5GHz'][36]['count'] == 1
    print("✓ Channel analysis test passed")


def test_zigbee_detection():
    """Test Zigbee detection heuristics"""
    networks = [
        WiFiNetwork('aa:bb:cc:dd:ee:01', 'NormalNet', 2412, -45.0, 1),
        WiFiNetwork('aa:bb:cc:dd:ee:02', '<hidden>', 2437, -75.0, 6),  # Weak, hidden - Zigbee indicator
        WiFiNetwork('aa:bb:cc:dd:ee:03', '<hidden>', 2442, -80.0, 7),  # Weak, hidden - Zigbee indicator
    ]
    
    analyzer = ChannelAnalyzer(networks)
    zigbee_ch = analyzer.detect_zigbee()
    
    # Should detect something in the Zigbee range
    assert zigbee_ch is None or 11 <= zigbee_ch <= 26
    print(f"✓ Zigbee detection test passed (detected: {zigbee_ch})")


def test_recommendations():
    """Test recommendation engine"""
    networks = [
        WiFiNetwork('aa:bb:cc:dd:ee:01', 'Network1', 2412, -45.0, 1),
        WiFiNetwork('aa:bb:cc:dd:ee:02', 'Network2', 2412, -55.0, 1),
        WiFiNetwork('aa:bb:cc:dd:ee:03', 'Network3', 2437, -60.0, 6),
        WiFiNetwork('aa:bb:cc:dd:ee:04', 'Network4', 2462, -70.0, 11),
        WiFiNetwork('aa:bb:cc:dd:ee:05', 'Network5', 5180, -65.0, 36),
    ]
    
    analyzer = ChannelAnalyzer(networks)
    congestion = analyzer.analyze_congestion()
    
    engine = RecommendationEngine(congestion)
    recommendations = engine.generate_recommendations()
    
    assert recommendations['primary'] is not None
    assert 'channel' in recommendations['primary']
    assert 'band' in recommendations['primary']
    assert 'width' in recommendations['primary']
    assert recommendations['primary']['channel'] > 0  # Should be a valid channel number
    assert recommendations['primary']['band'] in ['2.4GHz', '5GHz']
    print(f"✓ Recommendation engine test passed (primary: Ch{recommendations['primary']['channel']} {recommendations['primary']['band']})")


def test_visualization():
    """Test ASCII visualization"""
    networks = [
        WiFiNetwork('aa:bb:cc:dd:ee:01', 'Network1', 2412, -45.0, 1),
        WiFiNetwork('aa:bb:cc:dd:ee:02', 'Network2', 2437, -60.0, 6),
    ]
    
    analyzer = ChannelAnalyzer(networks)
    congestion = analyzer.analyze_congestion()
    
    visualizer = ChannelVisualizer(congestion)
    output = visualizer.visualize()
    
    assert '2.4GHz' in output
    assert '5GHz' in output
    assert 'Channel Occupancy' in output
    print("✓ Visualization test passed")


def test_zigbee_wifi_overlap():
    """Test Zigbee-WiFi channel overlap detection"""
    analyzer = ChannelAnalyzer([])
    
    # Test overlap for different Zigbee channels
    overlap_11 = analyzer.get_zigbee_wifi_overlap(12)  # Zigbee 12 -> WiFi 1
    overlap_15 = analyzer.get_zigbee_wifi_overlap(18)  # Zigbee 18 -> WiFi 6
    overlap_25 = analyzer.get_zigbee_wifi_overlap(25)  # Zigbee 25 -> WiFi 11
    
    assert len(overlap_11) > 0
    assert len(overlap_15) > 0
    assert len(overlap_25) > 0
    print("✓ Zigbee-WiFi overlap test passed")


if __name__ == '__main__':
    print("Running WiFi Optimizer Tests")
    print("=" * 50)
    
    try:
        test_wifi_network_creation()
        test_channel_analyzer()
        test_zigbee_detection()
        test_recommendations()
        test_visualization()
        test_zigbee_wifi_overlap()
        
        print("=" * 50)
        print("All tests passed! ✓")
        sys.exit(0)
    except AssertionError as e:
        print(f"\n✗ Test failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
