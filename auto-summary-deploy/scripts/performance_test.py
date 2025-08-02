#!/usr/bin/env python3
import asyncio
import aiohttp
import time
import statistics
import json
import argparse
from concurrent.futures import ThreadPoolExecutor
import sys

class PerformanceTester:
    def __init__(self, base_url="http://localhost:1201"):
        self.base_url = base_url
        self.results = {
            "health_check": [],
            "text_analysis": [],
            "summary_generation": [],
            "full_analysis": [],
            "pdf_processing": []
        }
        
    async def test_health_endpoint(self, session):
        """Test health endpoint performance"""
        start_time = time.time()
        try:
            async with session.get(f"{self.base_url}/health") as response:
                await response.json()
                elapsed = time.time() - start_time
                return {
                    "success": response.status == 200,
                    "response_time": elapsed,
                    "status_code": response.status
                }
        except Exception as e:
            return {
                "success": False,
                "response_time": time.time() - start_time,
                "error": str(e)
            }
    
    async def test_text_analysis(self, session, text_samples):
        """Test text analysis performance"""
        results = []
        
        for i, text in enumerate(text_samples):
            start_time = time.time()
            try:
                payload = {"text": text, "language": "auto"}
                async with session.post(
                    f"{self.base_url}/analyze-text",
                    json=payload
                ) as response:
                    data = await response.json()
                    elapsed = time.time() - start_time
                    
                    results.append({
                        "sample": i + 1,
                        "success": response.status == 200,
                        "response_time": elapsed,
                        "word_count": len(text.split()),
                        "status_code": response.status
                    })
            except Exception as e:
                results.append({
                    "sample": i + 1,
                    "success": False,
                    "response_time": time.time() - start_time,
                    "error": str(e)
                })
        
        return results
    
    async def test_summary_generation(self, session, text_samples):
        """Test summary generation performance"""
        results = []
        
        for i, text in enumerate(text_samples):
            start_time = time.time()
            try:
                payload = {"text": text, "options": {}}
                async with session.post(
                    f"{self.base_url}/generate-summary",
                    json=payload
                ) as response:
                    data = await response.json()
                    elapsed = time.time() - start_time
                    
                    results.append({
                        "sample": i + 1,
                        "success": response.status == 200,
                        "response_time": elapsed,
                        "word_count": len(text.split()),
                        "status_code": response.status,
                        "llm_used": data.get("summary", {}).get("llm_used", "unknown") if response.status == 200 else None
                    })
            except Exception as e:
                results.append({
                    "sample": i + 1,
                    "success": False,
                    "response_time": time.time() - start_time,
                    "error": str(e)
                })
        
        return results
    
    async def test_concurrent_requests(self, session, endpoint, payload, concurrent_users=5):
        """Test concurrent request handling"""
        async def single_request():
            start_time = time.time()
            try:
                async with session.post(f"{self.base_url}{endpoint}", json=payload) as response:
                    await response.json()
                    return {
                        "success": response.status == 200,
                        "response_time": time.time() - start_time,
                        "status_code": response.status
                    }
            except Exception as e:
                return {
                    "success": False,
                    "response_time": time.time() - start_time,
                    "error": str(e)
                }
        
        # Launch concurrent requests
        tasks = [single_request() for _ in range(concurrent_users)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        return [r for r in results if isinstance(r, dict)]
    
    def get_text_samples(self):
        """Get test text samples of various sizes"""
        return [
            # Short text
            "This is a short research abstract about machine learning algorithms.",
            
            # Medium text
            """This research paper investigates the application of deep learning methods in natural language processing tasks. 
            We propose a novel transformer-based architecture that incorporates attention mechanisms and positional encoding 
            to improve text understanding capabilities. The model was trained on a large corpus of scientific literature 
            and evaluated on multiple benchmark datasets. Results show significant improvements in text classification, 
            sentiment analysis, and document summarization tasks compared to baseline models.""",
            
            # Long text
            """Artificial Intelligence (AI) has revolutionized numerous fields, from healthcare to finance, transportation to education. 
            Machine learning, a subset of AI, focuses on the development of algorithms that can learn and make decisions from data without 
            being explicitly programmed for every scenario. Deep learning, a further subset of machine learning, utilizes artificial 
            neural networks with multiple layers to model and understand complex patterns in data.
            
            Natural Language Processing (NLP) represents one of the most challenging and exciting applications of AI technology. 
            It involves the interaction between computers and human language, enabling machines to read, understand, interpret, 
            and generate human language in a valuable way. Recent advances in transformer architectures, such as BERT, GPT, and T5, 
            have dramatically improved the performance of NLP systems across a wide range of tasks.
            
            The transformer architecture, introduced in the "Attention is All You Need" paper, revolutionized the field by replacing 
            recurrent and convolutional layers with self-attention mechanisms. This approach allows models to process sequences in 
            parallel, leading to significant improvements in both training efficiency and model performance. The key innovation lies 
            in the multi-head attention mechanism, which allows the model to jointly attend to information from different representation 
            subspaces at different positions.
            
            Pre-trained language models have become the foundation of modern NLP systems. These models are first trained on large 
            amounts of unlabeled text data to learn general language representations, and then fine-tuned on specific downstream tasks. 
            This transfer learning approach has proven highly effective, allowing smaller datasets to benefit from the knowledge 
            acquired during pre-training on massive corpora."""
        ]
    
    async def run_performance_tests(self, concurrent_users=5, iterations=3):
        """Run comprehensive performance tests"""
        print("🚀 Starting Performance Tests...")
        print(f"Concurrent Users: {concurrent_users}")
        print(f"Iterations per test: {iterations}")
        print("=" * 60)
        
        text_samples = self.get_text_samples()
        
        timeout = aiohttp.ClientTimeout(total=300)  # 5 minutes timeout
        async with aiohttp.ClientSession(timeout=timeout) as session:
            
            # Test 1: Health Check Performance
            print("\n🏥 Testing Health Endpoint...")
            health_results = []
            for _ in range(iterations * 3):  # More iterations for health check
                result = await self.test_health_endpoint(session)
                health_results.append(result)
            
            self.results["health_check"] = health_results
            self.print_test_results("Health Check", health_results)
            
            # Test 2: Text Analysis Performance
            print("\n📊 Testing Text Analysis...")
            analysis_results = []
            for _ in range(iterations):
                results = await self.test_text_analysis(session, text_samples)
                analysis_results.extend(results)
            
            self.results["text_analysis"] = analysis_results
            self.print_test_results("Text Analysis", analysis_results)
            
            # Test 3: Summary Generation Performance
            print("\n📝 Testing Summary Generation...")
            summary_results = []
            for _ in range(iterations):
                results = await self.test_summary_generation(session, text_samples[:2])  # Use shorter samples
                summary_results.extend(results)
            
            self.results["summary_generation"] = summary_results
            self.print_test_results("Summary Generation", summary_results)
            
            # Test 4: Concurrent Request Handling
            print(f"\n🔄 Testing Concurrent Requests ({concurrent_users} users)...")
            concurrent_payload = {"text": text_samples[1], "language": "auto"}
            concurrent_results = await self.test_concurrent_requests(
                session, "/analyze-text", concurrent_payload, concurrent_users
            )
            
            self.results["concurrent"] = concurrent_results
            self.print_test_results("Concurrent Requests", concurrent_results)
            
            # Test 5: Load Test
            print(f"\n⚡ Running Load Test...")
            load_test_results = []
            for batch in range(3):  # 3 batches of concurrent requests
                print(f"   Batch {batch + 1}/3...")
                batch_results = await self.test_concurrent_requests(
                    session, "/analyze-text", concurrent_payload, concurrent_users
                )
                load_test_results.extend(batch_results)
                await asyncio.sleep(2)  # Brief pause between batches
            
            self.results["load_test"] = load_test_results
            self.print_test_results("Load Test", load_test_results)
    
    def print_test_results(self, test_name, results):
        """Print formatted test results"""
        if not results:
            print(f"   ❌ No results for {test_name}")
            return
        
        successful = [r for r in results if r.get("success", False)]
        failed = [r for r in results if not r.get("success", False)]
        
        if successful:
            response_times = [r["response_time"] for r in successful]
            avg_time = statistics.mean(response_times)
            median_time = statistics.median(response_times)
            min_time = min(response_times)
            max_time = max(response_times)
            
            print(f"   ✅ Success Rate: {len(successful)}/{len(results)} ({len(successful)/len(results)*100:.1f}%)")
            print(f"   ⏱️  Response Time - Avg: {avg_time:.3f}s, Median: {median_time:.3f}s")
            print(f"   📈 Range: {min_time:.3f}s - {max_time:.3f}s")
            
            if len(response_times) > 1:
                std_dev = statistics.stdev(response_times)
                print(f"   📊 Std Dev: {std_dev:.3f}s")
        
        if failed:
            print(f"   ❌ Failed: {len(failed)} requests")
            error_types = {}
            for f in failed:
                error = f.get("error", "Unknown error")
                error_types[error] = error_types.get(error, 0) + 1
            
            for error, count in error_types.items():
                print(f"      • {error}: {count} times")
    
    def generate_report(self, output_file=None):
        """Generate detailed performance report"""
        report = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "summary": {},
            "detailed_results": self.results
        }
        
        # Generate summary statistics
        for test_name, results in self.results.items():
            if results:
                successful = [r for r in results if r.get("success", False)]
                if successful:
                    response_times = [r["response_time"] for r in successful]
                    report["summary"][test_name] = {
                        "total_requests": len(results),
                        "successful_requests": len(successful),
                        "success_rate": len(successful) / len(results) * 100,
                        "avg_response_time": statistics.mean(response_times),
                        "median_response_time": statistics.median(response_times),
                        "min_response_time": min(response_times),
                        "max_response_time": max(response_times)
                    }
        
        if output_file:
            with open(output_file, 'w') as f:
                json.dump(report, f, indent=2)
            print(f"\n📄 Detailed report saved to: {output_file}")
        
        return report

async def main():
    parser = argparse.ArgumentParser(description="Performance test for Research AI services")
    parser.add_argument("--url", default="http://localhost:1201", 
                       help="Base URL of the service (default: http://localhost:1201)")
    parser.add_argument("--users", type=int, default=5, 
                       help="Number of concurrent users (default: 5)")
    parser.add_argument("--iterations", type=int, default=3, 
                       help="Number of test iterations (default: 3)")
    parser.add_argument("--report", help="Save detailed report to file")
    
    args = parser.parse_args()
    
    tester = PerformanceTester(args.url)
    
    try:
        await tester.run_performance_tests(args.users, args.iterations)
        
        print("\n" + "=" * 60)
        print("🎯 Performance Test Summary")
        print("=" * 60)
        
        report = tester.generate_report(args.report)
        
        # Print overall summary
        for test_name, summary in report["summary"].items():
            print(f"\n{test_name.replace('_', ' ').title()}:")
            print(f"   Success Rate: {summary['success_rate']:.1f}%")
            print(f"   Avg Response: {summary['avg_response_time']:.3f}s")
        
        print(f"\n✅ Performance testing completed!")
        
    except KeyboardInterrupt:
        print(f"\n\n👋 Performance testing interrupted by user")
    except Exception as e:
        print(f"\n❌ Performance testing failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())
