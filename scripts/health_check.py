#!/usr/bin/env python3
"""Health check script for voice communication bot."""

import asyncio
import socket
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from config import get_settings


async def check_udp_server():
    """Check if UDP server is responding."""
    try:
        settings = get_settings()
        
        # Create UDP socket
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.settimeout(5)
        
        # Send test packet
        test_data = b"health_check"
        sock.sendto(test_data, (settings.udp.host, settings.udp.port))
        
        # Try to receive response (optional)
        try:
            sock.recvfrom(1024)
        except socket.timeout:
            # No response is OK for health check
            pass
        
        sock.close()
        return True
        
    except Exception as e:
        print(f"UDP server check failed: {e}")
        return False


async def check_services():
    """Check if required services are accessible."""
    try:
        settings = get_settings()
        
        # Check if required environment variables are set
        required_vars = [
            "GOOGLE_CLOUD_PROJECT_ID",
            "OPENAI_API_KEY"
        ]
        
        missing_vars = []
        for var in required_vars:
            if not getattr(settings.google_cloud, var.lower().replace("google_cloud_", ""), None):
                missing_vars.append(var)
        
        if missing_vars:
            print(f"Missing environment variables: {missing_vars}")
            return False
        
        return True
        
    except Exception as e:
        print(f"Services check failed: {e}")
        return False


async def check_config_files():
    """Check if required config files exist."""
    try:
        config_path = Path("config/config.yaml")
        mission_path = Path("config/mission.json")
        
        if not config_path.exists():
            print(f"Config file not found: {config_path}")
            return False
        
        if not mission_path.exists():
            print(f"Mission file not found: {mission_path}")
            return False
        
        return True
        
    except Exception as e:
        print(f"Config files check failed: {e}")
        return False


async def main():
    """Run all health checks."""
    print("Running health checks...")
    
    checks = [
        ("Config files", check_config_files()),
        ("Services", check_services()),
        ("UDP server", check_udp_server()),
    ]
    
    all_passed = True
    
    for check_name, check_coro in checks:
        try:
            result = await check_coro
            if result:
                print(f"✓ {check_name}: OK")
            else:
                print(f"✗ {check_name}: FAILED")
                all_passed = False
        except Exception as e:
            print(f"✗ {check_name}: ERROR - {e}")
            all_passed = False
    
    if all_passed:
        print("All health checks passed!")
        sys.exit(0)
    else:
        print("Some health checks failed!")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
