import asyncio
import httpx
import json
import logging
import os
from typing import Dict, Any, List
import time

class SummaryGenerator:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Local vLLM endpoint for qwen3-8b
        self.vllm_url = os.getenv("VLLM_URL", "http://vllm-service:8000")
        
        # Pathumma API settings
        self.pathumma_api_key = os.getenv("PATHUMMA_API_KEY", "RZh9HK18P8V3LbHAqSmwfPxGKRlA2yxb")
        
        # Model selection based on language
        self.models = {
            "qwen3-8b": {
                "name": "Qwen 3 8B (vLLM)",
                "endpoint": f"{self.vllm_url}/v1/completions",
                "language": "english",
                "max_tokens": 8192
            },
            "pathumma": {
                "name": "Pathumma LLM",
                "endpoint": "pathumma_api",
                "language": "thai", 
                "max_tokens": 4096
            }
        }
        
        self.system_prompt_en = """You are an expert research paper analyzer. Provide comprehensive, structured summaries of academic papers.

Focus on:
1. Main research question and objectives
2. Methodology and approach used  
3. Key findings and results
4. Contributions to the field
5. Practical applications
6. Limitations and future work

Provide clear, concise, and well-structured summaries."""

        self.system_prompt_th = """คุณเป็นผู้เชี่ยวชาญในการวิเคราะห์เอกสารงานวิจัย จัดทำสรุปที่ครอบคลุมและมีโครงสร้างของเอกสารทางวิชาการ

เน้นไปที่:
1. คำถามการวิจัยหลักและวัตถุประสงค์
2. วิธีการและแนวทางที่ใช้
3. ผลการค้นพบและผลลัพธ์หลัก
4. การสนับสนุนต่อสาขาวิชา
5. การประยุกต์ใช้ในทางปฏิบัติ
6. ข้อจำกัดและงานในอนาคต

จัดทำสรุปที่ชัดเจน กระชับ และมีโครงสร้างที่ดี"""

    def detect_language(self, text: str) -> str:
        """Detect if text is primarily Thai or English"""
        thai_chars = len([c for c in text if '\u0e00' <= c <= '\u0e7f'])
        total_chars = len([c for c in text if c.isalpha()])
        
        if total_chars == 0:
            return "english"  # Default to English
            
        thai_ratio = thai_chars / total_chars
        return "thai" if thai_ratio > 0.3 else "english"

    async def generate_summary_vllm(self, text: str, language: str) -> Dict[str, Any]:
        """Generate summary using local vLLM endpoint"""
        try:
            system_prompt = self.system_prompt_th if language == "thai" else self.system_prompt_en
            
            prompt = f"""<|im_start|>system
{system_prompt}<|im_end|>
<|im_start|>user
Please analyze this research paper and provide a comprehensive summary:

Text: {text[:8000]}

Please respond with:
## Summary
[Comprehensive summary in 300-500 words]

## Key Points  
[5-8 key bullet points]

## Methodology
[Research methodology in 2-3 sentences]

## Contributions
[Main contributions in 2-3 sentences]
<|im_end|>
<|im_start|>assistant"""

            payload = {
                "prompt": prompt,
                "max_tokens": 2048,
                "temperature": 0.3,
                "top_p": 0.9,
                "stop": ["<|im_end|>"]
            }
            
            timeout = httpx.Timeout(120.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{self.vllm_url}/v1/completions",
                    json=payload,
                    headers={"Content-Type": "application/json"}
                )
                
                if response.status_code != 200:
                    return {"error": f"vLLM API error: {response.status_code}"}
                
                result = response.json()
                content = result["choices"][0]["text"].strip()
                
                return self._parse_summary_response(content, "qwen3-8b")
                
        except Exception as e:
            self.logger.error(f"vLLM generation error: {str(e)}")
            return {"error": f"vLLM error: {str(e)}"}

    async def generate_summary_pathumma(self, text: str) -> Dict[str, Any]:
        """Generate summary using Pathumma API"""
        try:
            from aift.multimodal import textqa
            from aift import setting
            
            setting.set_api_key(self.pathumma_api_key)
            
            context = f"เอกสารงานวิจัย: {text[:6000]}"
            
            # Generate summary
            summary_response = textqa.chat(
                'กรุณาสร้างสรุปงานวิจัยนี้อย่างครอบคลุม ประกอบด้วย วัตถุประสงค์ วิธีการ ผลลัพธ์ และข้อสรุป',
                sessionid='summary_session',
                context=context,
                temperature=0.2,
                return_json=False
            )
            
            # Generate key points
            keypoints_response = textqa.chat(
                'ระบุประเด็นสำคัญ 5-8 ข้อของงานวิจัยนี้',
                sessionid='keypoints_session', 
                context=context,
                temperature=0.2,
                return_json=False
            )
            
            return {
                "summary": summary_response,
                "key_points": keypoints_response.split('\n') if keypoints_response else [],
                "methodology": "วิเคราะห์วิธีการด้วย Pathumma API",
                "contributions": "วิเคราะห์การมีส่วนร่วมด้วย Pathumma API",
                "confidence_score": 0.85,
                "llm_used": "Pathumma LLM",
                "language": "thai"
            }
            
        except Exception as e:
            self.logger.error(f"Pathumma API error: {str(e)}")
            return {"error": f"Pathumma error: {str(e)}"}

    async def generate_summary(self, text: str, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Main summary generation method"""
        start_time = time.time()
        
        # Detect language
        language = self.detect_language(text)
        self.logger.info(f"Detected language: {language}")
        
        try:
            if language == "thai":
                result = await self.generate_summary_pathumma(text)
            else:
                result = await self.generate_summary_vllm(text, language)
            
            # Add metadata
            result.update({
                "generation_time": round(time.time() - start_time, 2),
                "language_detected": language,
                "analysis_data": analysis_data
            })
            
            return result
            
        except Exception as e:
            self.logger.error(f"Summary generation failed: {str(e)}")
            return {"error": f"Generation failed: {str(e)}"}

    def _parse_summary_response(self, response_text: str, model_name: str) -> Dict[str, Any]:
        """Parse structured response from LLM"""
        result = {
            "summary": "",
            "key_points": [],
            "methodology": "",
            "contributions": "",
            "confidence_score": 0.8,
            "llm_used": model_name
        }
        
        try:
            current_section = ""
            content_lines = []
            
            for line in response_text.split('\n'):
                line = line.strip()
                
                if line.startswith('## Summary') or line.startswith('##Summary'):
                    if current_section and content_lines:
                        self._process_section(result, current_section, content_lines)
                    current_section = "summary"
                    content_lines = []
                elif line.startswith('## Key Points') or line.startswith('##Key Points'):
                    if current_section and content_lines:
                        self._process_section(result, current_section, content_lines)
                    current_section = "key_points"
                    content_lines = []
                elif line.startswith('## Methodology') or line.startswith('##Methodology'):
                    if current_section and content_lines:
                        self._process_section(result, current_section, content_lines)
                    current_section = "methodology"
                    content_lines = []
                elif line.startswith('## Contributions') or line.startswith('##Contributions'):
                    if current_section and content_lines:
                        self._process_section(result, current_section, content_lines)
                    current_section = "contributions"
                    content_lines = []
                elif line and not line.startswith('##'):
                    content_lines.append(line)
            
            # Process final section
            if current_section and content_lines:
                self._process_section(result, current_section, content_lines)
            
            # Fallback if parsing fails
            if not result["summary"]:
                result["summary"] = response_text[:1000]
            
            return result
            
        except Exception as e:
            self.logger.error(f"Response parsing error: {str(e)}")
            return {
                "summary": response_text[:500],
                "key_points": ["Parsing failed"],
                "methodology": "Could not extract",
                "contributions": "Could not extract", 
                "confidence_score": 0.5,
                "llm_used": model_name,
                "error": f"Parsing error: {str(e)}"
            }

    def _process_section(self, result: Dict, section: str, lines: List[str]):
        """Process a section of the parsed response"""
        content = '\n'.join(lines).strip()
        
        if section == "summary":
            result["summary"] = content
        elif section == "key_points":
            points = []
            for line in lines:
                if line.startswith('-') or line.startswith('•') or line.startswith('*'):
                    point = line[1:].strip()
                    if point:
                        points.append(point)
            result["key_points"] = points
        elif section == "methodology":
            result["methodology"] = content
        elif section == "contributions":
            result["contributions"] = content
