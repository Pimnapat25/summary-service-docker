import json
import logging
from typing import Dict, Any, List
import re

class MindmapGenerator:
    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def generate_mindmap(self, summary_data: Dict[str, Any], analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """Generate mindmap structure from summary and analysis data"""
        try:
            # Extract core information
            summary = summary_data.get("summary", "")
            key_points = summary_data.get("key_points", [])
            methodology = summary_data.get("methodology", "")
            contributions = summary_data.get("contributions", "")
            topics = analysis_data.get("topics", [])
            
            # Create mindmap structure
            mindmap = {
                "id": "root",
                "topic": "Research Summary",
                "children": []
            }
            
            # Add summary branch
            if summary:
                summary_node = {
                    "id": "summary",
                    "topic": "Summary",
                    "children": [
                        {
                            "id": "summary_content",
                            "topic": self._truncate_text(summary, 100),
                            "children": []
                        }
                    ]
                }
                mindmap["children"].append(summary_node)
            
            # Add key points branch
            if key_points:
                key_points_node = {
                    "id": "key_points",
                    "topic": "Key Points",
                    "children": []
                }
                
                for i, point in enumerate(key_points[:8]):  # Limit to 8 points
                    point_node = {
                        "id": f"point_{i}",
                        "topic": self._truncate_text(point, 60),
                        "children": []
                    }
                    key_points_node["children"].append(point_node)
                
                mindmap["children"].append(key_points_node)
            
            # Add methodology branch
            if methodology:
                method_node = {
                    "id": "methodology",
                    "topic": "Methodology",
                    "children": [
                        {
                            "id": "method_content",
                            "topic": self._truncate_text(methodology, 80),
                            "children": []
                        }
                    ]
                }
                mindmap["children"].append(method_node)
            
            # Add contributions branch
            if contributions:
                contrib_node = {
                    "id": "contributions",
                    "topic": "Contributions",
                    "children": [
                        {
                            "id": "contrib_content", 
                            "topic": self._truncate_text(contributions, 80),
                            "children": []
                        }
                    ]
                }
                mindmap["children"].append(contrib_node)
            
            # Add topics branch
            if topics:
                topics_node = {
                    "id": "topics",
                    "topic": "Key Topics",
                    "children": []
                }
                
                for i, topic in enumerate(topics[:6]):  # Limit to 6 topics
                    topic_node = {
                        "id": f"topic_{i}",
                        "topic": topic.capitalize(),
                        "children": []
                    }
                    topics_node["children"].append(topic_node)
                
                mindmap["children"].append(topics_node)
            
            # Add metadata
            metadata = {
                "generated_at": self._get_current_timestamp(),
                "word_count": analysis_data.get("word_count", 0),
                "complexity": analysis_data.get("complexity_score", 0),
                "language": analysis_data.get("language", "unknown"),
                "confidence": summary_data.get("confidence_score", 0.8)
            }
            
            result = {
                "mindmap": mindmap,
                "metadata": metadata,
                "format": "jsmind",
                "version": "1.0"
            }
            
            self.logger.info("Mindmap generated successfully")
            return result
            
        except Exception as e:
            self.logger.error(f"Mindmap generation error: {str(e)}")
            return {
                "error": f"Mindmap generation failed: {str(e)}",
                "mindmap": self._create_fallback_mindmap(),
                "metadata": {"error": True}
            }

    def _truncate_text(self, text: str, max_length: int) -> str:
        """Truncate text to specified length"""
        if len(text) <= max_length:
            return text
        return text[:max_length-3] + "..."

    def _create_fallback_mindmap(self) -> Dict[str, Any]:
        """Create a basic fallback mindmap"""
        return {
            "id": "root",
            "topic": "Analysis Failed",
            "children": [
                {
                    "id": "error",
                    "topic": "Unable to generate mindmap",
                    "children": []
                }
            ]
        }

    def _get_current_timestamp(self) -> str:
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()

    def export_mindmap(self, mindmap_data: Dict[str, Any], format_type: str = "json") -> str:
        """Export mindmap in different formats"""
        try:
            if format_type.lower() == "json":
                return json.dumps(mindmap_data, indent=2, ensure_ascii=False)
            elif format_type.lower() == "mermaid":
                return self._convert_to_mermaid(mindmap_data.get("mindmap", {}))
            else:
                raise ValueError(f"Unsupported export format: {format_type}")
                
        except Exception as e:
            self.logger.error(f"Export error: {str(e)}")
            return f"Export failed: {str(e)}"

    def _convert_to_mermaid(self, mindmap: Dict[str, Any]) -> str:
        """Convert mindmap to Mermaid format"""
        mermaid_lines = ["mindmap"]
        
        def process_node(node, level=1):
            indent = "  " * level
            topic = node.get("topic", "Unknown")
            # Clean topic for Mermaid
            clean_topic = re.sub(r'[^\w\s-]', '', topic)[:50]
            mermaid_lines.append(f"{indent}{clean_topic}")
            
            for child in node.get("children", []):
                process_node(child, level + 1)
        
        if mindmap:
            process_node(mindmap)
        
        return "\n".join(mermaid_lines)
