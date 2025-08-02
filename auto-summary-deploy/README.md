# Research AI Backend

AI-powered research paper analysis service with multi-language support, featuring vLLM for English text processing and Pathumma API for Thai language support.

## 🚀 Features

- **Multi-language Support**: English (vLLM) and Thai (Pathumma API)
- **Content Analysis**: Automatic text analysis with complexity scoring
- **AI Summarization**: Intelligent document summarization
- **Mindmap Generation**: Visual knowledge mapping
- **PDF Processing**: Extract and analyze PDF documents
- **Real-time Processing**: Async pipeline with status tracking
- **Scalable Architecture**: Docker containerized with monitoring

## 🏗️ Architecture

- **Research AI Service**: Main FastAPI application
- **vLLM Service**: Qwen 3 8B model inference
- **Redis**: Task status and caching
- **Docker Compose**: Orchestrated deployment

## 🛠️ Quick Start

### Prerequisites

- Docker & Docker Compose
- NVIDIA GPU (for vLLM)
- Python 3.10+
- Pathumma API key

### Installation

1. **Clone and setup**:
```bash
git clone <repository>
cd research-ai-backend
cp .env.example .env
# Edit .env with your Pathumma API key
