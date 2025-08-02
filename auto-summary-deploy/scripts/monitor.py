#!/usr/bin/env python3
import time
import requests
import psutil
import docker
from datetime import datetime
import json


class ServiceMonitor:
    def __init__(self):
        self.client = docker.from_env()
        self.services = [
            {"name": "research-ai-backend", "url": "http://localhost:1201"},
            {"name": "vllm-qwen-service", "url": "http://localhost:8000"},
            {"name": "research-ai-redis", "url": None}  # Redis doesn't have HTTP endpoint
        ]

    def check_container_health(self, container_name):
        """Check if container is running and healthy"""
        try:
            container = self.client.containers.get(container_name)
            return {
                "status": container.status,
                "health": container.attrs.get('State', {}).get('Health', {}).get('Status', 'unknown'),
                "uptime": self._calculate_uptime(container),
                "cpu_usage": self._get_container_stats(container)
            }
        except docker.errors.NotFound:
            return {"status": "not_found", "health": "unhealthy"}
        except Exception as e:
            return {"status": "error", "error": str(e)}

    def check_api_health(self, url, timeout=10):
        """Check API endpoint health"""
        try:
            response = requests.get(f"{url}/health", timeout=timeout)
            return {
                "status": "healthy" if response.status_code == 200 else "unhealthy",
                "status_code": response.status_code,
                "response_time": response.elapsed.total_seconds()
            }
        except requests.exceptions.RequestException as e:
            return {"status": "unhealthy", "error": str(e)}

    def _calculate_uptime(self, container):
        """Calculate container uptime"""
        started_at = container.attrs['State']['StartedAt']
        start_time = datetime.fromisoformat(started_at.replace('Z', '+00:00'))
        uptime = datetime.now(start_time.tzinfo) - start_time
        return str(uptime).split('.')[0]  # Remove microseconds

    def _get_container_stats(self, container):
        """Get container resource usage"""
        try:
            stats = container.stats(stream=False)
            # Calculate CPU percentage
            cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                        stats['precpu_stats']['cpu_usage']['total_usage']
            system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                           stats['precpu_stats']['system_cpu_usage']

            cpu_percent = (cpu_delta / system_delta) * \
                          len(stats['cpu_stats']['cpu_usage']['percpu_usage']) * 100.0

            # Memory usage
            memory_usage = stats['memory_stats']['usage'] / (1024 * 1024)  # MB
            memory_limit = stats['memory_stats']['limit'] / (1024 * 1024)  # MB

            return {
                "cpu_percent": round(cpu_percent, 2),
                "memory_usage_mb": round(memory_usage, 2),
                "memory_limit_mb": round(memory_limit, 2)
            }
        except Exception:
            return {"cpu_percent": 0, "memory_usage_mb": 0}

    def get_system_stats(self):
        """Get system-wide statistics"""
        return {
            "cpu_percent": psutil.cpu_percent(interval=1),
            "memory": {
                "total": psutil.virtual_memory().total / (1024**3),  # GB
                "used": psutil.virtual_memory().used / (1024**3),   # GB
                "percent": psutil.virtual_memory().percent
            },
            "disk": {
                "total": psutil.disk_usage('/').total / (1024**3),  # GB
                "used": psutil.disk_usage('/').used / (1024**3),    # GB
                "percent": psutil.disk_usage('/').percent
            }
        }

    def monitor(self, interval=30):
        """Main monitoring loop"""
        print("🔍 Starting Research AI monitoring...")
        print(f"Checking every {interval} seconds. Press Ctrl+C to stop.\n")

        try:
            while True:
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                print(f"\n📊 Status Report - {timestamp}")
                print("=" * 60)

                # Check containers
                for service in self.services:
                    container_health = self.check_container_health(service["name"])
                    print(f"🐳 {service['name']}:")
                    print(f"   Status: {container_health.get('status', 'unknown')}")
                    print(f"   Health: {container_health.get('health', 'unknown')}")
                    if 'uptime' in container_health:
                        print(f"   Uptime: {container_health['uptime']}")
                    if 'cpu_usage' in container_health:
                        stats = container_health['cpu_usage']
                        print(f"   CPU: {stats.get('cpu_percent', 0):.1f}%")
                        print(f"   Memory: {stats.get('memory_usage_mb', 0):.1f}MB")

                    # Check API if available
                    if service["url"]:
                        api_health = self.check_api_health(service["url"])
                        print(f"   API Status: {api_health.get('status', 'unknown')}")
                        if 'response_time' in api_health:
                            print(f"   Response Time: {api_health['response_time']:.3f}s")
                    print()

                # System stats
                system_stats = self.get_system_stats()
                print(f"🖥️  System Resources:")
                print(f"   CPU: {system_stats['cpu_percent']:.1f}%")
                print(f"   Memory: {system_stats['memory']['percent']:.1f}% "
                      f"({system_stats['memory']['used']:.1f}GB / {system_stats['memory']['total']:.1f}GB)")
                print(f"   Disk: {system_stats['disk']['percent']:.1f}% "
                      f"({system_stats['disk']['used']:.1f}GB / {system_stats['disk']['total']:.1f}GB)")

                time.sleep(interval)

        except KeyboardInterrupt:
            print("\n\n👋 Monitoring stopped by user")
        except Exception as e:
            print(f"\n❌ Monitoring error: {str(e)}")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Monitor Research AI services")
    parser.add_argument("--interval", type=int, default=30,
                        help="Monitoring interval in seconds (default: 30)")
    parser.add_argument("--once", action="store_true",
                        help="Run once and exit (no continuous monitoring)")

    args = parser.parse_args()

    monitor = ServiceMonitor()

    if args.once:
        # Run once for CI/CD or quick checks
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"📊 One-time Status Report - {timestamp}")
        print("=" * 60)

        all_healthy = True

        # Check containers
        for service in monitor.services:
            container_health = monitor.check_container_health(service["name"])
            status_emoji = "✅" if container_health.get('status') == 'running' else "❌"
            print(f"{status_emoji} {service['name']}: {container_health.get('status', 'unknown')}")

            if container_health.get('status') != 'running':
                all_healthy = False

            # Check API if available
            if service["url"]:
                api_health = monitor.check_api_health(service["url"])
                api_emoji = "✅" if api_health.get('status') == 'healthy' else "❌"
                print(f"   {api_emoji} API: {api_health.get('status', 'unknown')}")

                if api_health.get('status') != 'healthy':
                    all_healthy = False

        # System stats
        system_stats = monitor.get_system_stats()
        print(f"\n🖥️  System: CPU {system_stats['cpu_percent']:.1f}%, "
              f"RAM {system_stats['memory']['percent']:.1f}%, "
              f"Disk {system_stats['disk']['percent']:.1f}%")

        if all_healthy:
            print(f"\n🎉 All services are healthy!")
            exit(0)
        else:
            print(f"\n⚠️  Some services need attention!")
            exit(1)
    else:
        monitor.monitor(args.interval)


if __name__ == "__main__":
    main()
