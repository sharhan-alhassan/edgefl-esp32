#!/usr/bin/env python3
import serial
import serial.tools.list_ports
import time
import subprocess
import os
import sys
from datetime import datetime
import re

class FLDataCollector:
    def __init__(self, port=None, baudrate=115200):
        if port is None:
            port = self.find_esp32_port()
        
        print(f"📡 Connecting to {port}...")
        self.ser = serial.Serial(port, baudrate, timeout=2)
        time.sleep(2)  # Wait for ESP32 to reboot
        self.ser.reset_input_buffer()
        print("✓ Connected to ESP32\n")
        
    def find_esp32_port(self):
        """Auto-detect ESP32 on macOS"""
        ports = serial.tools.list_ports.comports()
        
        # Look for common ESP32 identifiers
        for port in ports:
            desc = port.description.lower()
            device = port.device.lower()
            if 'cp2102' in desc or 'ch340' in desc or 'serial' in device or 'usb' in device:
                print(f"Found ESP32 at: {port.device}")
                return port.device
        
        # Manual selection if auto-detect fails
        print("\n⚠ Auto-detect failed. Available ports:")
        for i, port in enumerate(ports):
            print(f"  {i+1}. {port.device}: {port.description}")
        
        choice = int(input("\nSelect port number: ")) - 1
        return list(ports)[choice].device
    
    def collect_rounds(self, packet_loss_percent, num_rounds=5, output_file=None):
        """Collect FL round timing data"""
        
        if output_file is None:
            output_file = f"results/raw_logs/loss_{packet_loss_percent}pct_{datetime.now().strftime('%H%M%S')}.txt"
        
        os.makedirs(os.path.dirname(output_file), exist_ok=True)
        
        print(f"\n{'='*60}")
        print(f"📊 Collecting {num_rounds} rounds @ {packet_loss_percent}% packet loss")
        print(f"{'='*60}\n")
        
        round_times = []
        
        with open(output_file, 'w') as f:
            f.write(f"# Packet Loss: {packet_loss_percent}%\n")
            f.write(f"# Collection started: {datetime.now().isoformat()}\n")
            f.write(f"# Target rounds: {num_rounds}\n\n")
            
            rounds_collected = 0
            current_round_start = None
            download_start = None
            upload_start = None
            
            while rounds_collected < num_rounds:
                try:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    
                    if not line:
                        continue
                    
                    # Write all output to log file
                    timestamp = datetime.now().strftime('%H:%M:%S.%f')[:-3]
                    f.write(f"{timestamp} -> {line}\n")
                    f.flush()
                    
                    # Detect round start
                    if "========== NEW FL ROUND ==========" in line:
                        current_round_start = time.time()
                        print(f"Round {rounds_collected + 1}/{num_rounds} started...")
                    
                    # Detect download start
                    if "[1/3] Downloading global model..." in line:
                        download_start = time.time()
                    
                    # Detect upload start
                    if "[3/3] Uploading gradient..." in line:
                        upload_start = time.time()
                    
                    # Detect round completion
                    if "Round completed successfully!" in line and current_round_start:
                        round_duration = (time.time() - current_round_start) * 1000  # Convert to ms
                        
                        # This is the ACTUAL FL work (without the 15s delay)
                        # The delay happens AFTER this line, so we don't need to subtract
                        
                        round_times.append(round_duration)
                        rounds_collected += 1
                        
                        print(f"  ✓ Round {rounds_collected} complete: {round_duration:.0f}ms")
                        
                        current_round_start = None
                        download_start = None
                        upload_start = None
                    
                    # Print interesting lines to console
                    if any(keyword in line for keyword in ['✓', '✗', 'Round', 'downloaded', 'uploaded']):
                        print(f"  {line}")
                
                except KeyboardInterrupt:
                    print("\n\n⚠ Collection interrupted by user")
                    break
                except Exception as e:
                    print(f"⚠ Error: {e}")
                    continue
            
            # Summary
            f.write(f"\n# Collection ended: {datetime.now().isoformat()}\n")
            f.write(f"# Rounds collected: {rounds_collected}\n")
            if round_times:
                f.write(f"# Average FL time: {sum(round_times)/len(round_times):.2f}ms\n")
        
        print(f"\n✓ Data saved to: {output_file}")
        
        if round_times:
            avg = sum(round_times) / len(round_times)
            print(f"📈 Average FL round time: {avg:.0f}ms")
            return round_times, output_file
        else:
            print("⚠ No complete rounds collected")
            return [], output_file

def apply_packet_loss(percent):
    """Apply packet loss using macOS dnctl"""
    if percent == 0:
        print(f"\n🌐 Packet loss: 0% (baseline)")
        return
    
    print(f"\n🌐 Applying {percent}% packet loss...")
    
    # Calculate packet loss ratio (5% = 0.05)
    plr = percent / 100.0
    
    try:
        # Enable packet filtering first (required before applying rules)
        subprocess.run(
            ['sudo', 'pfctl', '-e'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        
        # Create dummynet pipe
        result = subprocess.run(
            ['sudo', 'dnctl', 'pipe', '1', 'config', 'plr', str(plr)],
            capture_output=True,
            text=True
        )
        if result.returncode != 0:
            print(f"  ⚠ dnctl warning: {result.stderr}")
            raise subprocess.CalledProcessError(result.returncode, 'dnctl', result.stderr)
        
        # Apply to WiFi interface using dummynet syntax
        # Note: On macOS, use 'dummynet' keyword, not 'pass ... pipe'
        result = subprocess.run(
            ['sudo', 'pfctl', '-f', '-'],
            input='dummynet out on en0 all pipe 1\n',
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            print(f"  ⚠ pfctl error (stdin method): {result.stderr}")
            print(f"  Trying alternate method (file-based)...")
            # Try without piping - write to file first
            with open('/tmp/pf_rules.conf', 'w') as f:
                f.write('dummynet out on en0 all pipe 1\n')
            result2 = subprocess.run(
                ['sudo', 'pfctl', '-f', '/tmp/pf_rules.conf'],
                capture_output=True,
                text=True
            )
            if result2.returncode != 0:
                print(f"  ⚠ pfctl error (file method): {result2.stderr}")
                raise subprocess.CalledProcessError(result2.returncode, 'pfctl', result2.stderr)
        
        print(f"  ✓ {percent}% packet loss active")
        
    except subprocess.CalledProcessError as e:
        print(f"  ⚠ Failed to apply packet loss: {e}")
        print(f"  Continuing without packet loss modification...")
    except Exception as e:
        print(f"  ⚠ Unexpected error: {e}")

def remove_packet_loss():
    """Remove packet loss"""
    print("\n🌐 Removing packet loss...")
    
    try:
        # Flush dummynet pipes
        subprocess.run(
            ['sudo', 'dnctl', '-q', 'flush'],
            capture_output=True,
            text=True
        )
        
        # Disable packet filtering (ignore errors)
        subprocess.run(
            ['sudo', 'pfctl', '-d'],
            capture_output=True,
            text=True
        )
        
        print("  ✓ Packet loss removed")
        
    except Exception as e:
        print(f"  ⚠ Cleanup warning: {e}")

def parse_logs_to_csv(log_files, output_csv='results/packet_loss_results.csv'):
    """Parse raw logs and create CSV"""
    import csv
    
    print(f"\n📝 Parsing logs to CSV...")
    
    os.makedirs(os.path.dirname(output_csv), exist_ok=True)
    
    all_data = []
    
    for log_file in log_files:
        # Extract packet loss from filename
        match = re.search(r'loss_(\d+)pct', log_file)
        if not match:
            continue
        
        packet_loss = int(match.group(1))
        
        # Parse log file
        with open(log_file, 'r') as f:
            content = f.read()
        
        # Extract round times using regex (match positive numbers only)
        round_pattern = r'Round (\d+) complete: (\d+)ms'
        matches = re.findall(round_pattern, content)
        
        for round_num, round_time in matches:
            all_data.append({
                'packet_loss_percent': packet_loss,
                'round': int(round_num),
                'total_round_time_ms': int(round_time),
                'notes': f'{packet_loss}% loss'
            })
    
    # Write CSV
    if all_data:
        with open(output_csv, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['packet_loss_percent', 'round', 'total_round_time_ms', 'notes'])
            writer.writeheader()
            writer.writerows(all_data)
        
        print(f"✓ CSV saved to: {output_csv}")
        print(f"  Total rows: {len(all_data)}")
        
        # Print summary
        print("\n📊 Summary:")
        for loss in sorted(set(d['packet_loss_percent'] for d in all_data)):
            times = [d['total_round_time_ms'] for d in all_data if d['packet_loss_percent'] == loss]
            avg = sum(times) / len(times)
            print(f"  {loss:3d}% loss: {avg:6.0f}ms average (n={len(times)})")
    else:
        print("⚠ No data to parse")

def main():
    """Main data collection pipeline"""
    
    print("\n" + "="*60)
    print("  EdgeFL: Automated Packet Loss Testing")
    print("="*60)
    
    # Configuration
    PACKET_LOSS_LEVELS = [0, 5, 10]  # Test these packet loss percentages
    ROUNDS_PER_TEST = 5              # Collect 5 rounds per test
    STABILIZATION_TIME = 10          # Wait 10s after changing packet loss
    
    # Initialize collector
    try:
        collector = FLDataCollector()
    except Exception as e:
        print(f"❌ Failed to connect to ESP32: {e}")
        print("\nTroubleshooting:")
        print("  1. Check ESP32 is connected via USB")
        print("  2. Check Arduino code is uploaded")
        print("  3. Close Arduino IDE Serial Monitor")
        return
    
    log_files = []
    
    try:
        for packet_loss in PACKET_LOSS_LEVELS:
            # Apply packet loss
            if packet_loss > 0:
                apply_packet_loss(packet_loss)
                print(f"⏳ Waiting {STABILIZATION_TIME}s for network to stabilize...")
                time.sleep(STABILIZATION_TIME)
            
            # Collect data
            round_times, log_file = collector.collect_rounds(
                packet_loss_percent=packet_loss,
                num_rounds=ROUNDS_PER_TEST
            )
            
            log_files.append(log_file)
            
            # Remove packet loss before next test
            if packet_loss > 0:
                remove_packet_loss()
                time.sleep(3)
        
        print("\n" + "="*60)
        print("✓ All tests complete!")
        print("="*60)
        
        # Parse logs to CSV
        parse_logs_to_csv(log_files)
        
    except KeyboardInterrupt:
        print("\n\n⚠ Testing interrupted by user")
    finally:
        # Cleanup
        remove_packet_loss()
        try:
            collector.ser.close()
        except:
            pass
    
    print("\n🎉 Data collection complete!")
    print("Next steps:")
    print("  1. Review: results/packet_loss_results.csv")
    print("  2. Check raw logs: results/raw_logs/")
    print("  3. Create analysis notebook")

if __name__ == '__main__':
    main()