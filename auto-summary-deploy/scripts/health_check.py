#!/usr/bin/env python3
import requests
import sys
import time
import argparse

def check_service_health(url, service_name, timeout=30):
    """Check if a service is healthy"""
    try:
        print(f"Checking {service_name} at {url}...")
        response = requests.get(f"{url}/health", timeout=timeout)
        
        if response.status_code == 200:
            print(f"✅ {service_name} is healthy")
            return True
        else:
            print(f"❌ {service_name} returned status {response.status_code}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"❌ {service_name} health check failed: {str(e)}")
        return False

def wait_for_service(url, service_name, max_attempts=30, delay=10):
    """Wait for a service to become healthy"""
    print(f"Waiting for {service_name} to become ready...")
    
    for attempt in range(max_attempts):
        if check_service_health(url, service_name, timeout=5):
            return True
        
        if attempt < max_attempts - 1:
            print(f"Attempt {attempt + 1}/{max_attempts} failed, waiting {delay}s...")
            time.sleep(delay)
    
    return False

def main():
    parser = argparse.ArgumentParser(description="Health check for Research AI services")
    parser.add_argument("--wait", action="store_true", help="Wait for services to become ready")
    parser.add_argument("--timeout", type=int, default=300, help="Total timeout in seconds")
    args = parser.parse_args()
    
    services = [
        ("http://localhost:1201", "Research AI Backend"),
        ("http://localhost:8000", "vLLM Service"),
        ("http://localhost:6379", "Redis")  # Note: Redis needs different health check
    ]
    
    all_healthy = True
    
    for url, name in services:
        if name == "Redis":
            # Special handling for Redis
            try:
                import redis
                r = redis.Redis(host='localhost', port=6379, decode_responses=True)
                r.ping()
                print(f"✅ {name} is healthy")
            except Exception as e:
                print(f"❌ {name} health check failed: {str(e)}")
                all_healthy = False
        else:
            if args.wait:
                if not wait_for_service(url, name, max_attempts=args.timeout//10):
                    all_healthy = False
            else:
                if not check_service_health(url, name):
                    all_healthy = False
    
    if all_healthy:
        print("\n🎉 All services are healthy!")
        sys.exit(0)
    else:
        print("\n💥 Some services are not healthy!")
        sys.exit(1)

if __name__ == "__main__":
    main()
