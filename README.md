# GitHub OmniScan

🚀 **Advanced GitHub Repository Analysis Tool**

A comprehensive web application that analyzes GitHub repositories for security vulnerabilities, code quality, community health, and development activity patterns.

## ✨ Features

- **🔍 Multi-Module Analysis**: Choose from 6 different analysis modules
- **🔒 Security Scanning**: Detect secrets, vulnerabilities, and security patterns
- **📊 Metadata Analysis**: Repository stats, language breakdown, health metrics
- **📈 Activity Analysis**: Commit patterns, contributor analysis, bus factor calculation
- **👥 Community Health**: Engagement metrics, issue analysis, maintenance status
- **⚡ Real-time Progress**: Live updates during analysis
- **📱 Responsive Design**: Works on desktop and mobile devices
- **📤 Export Results**: Download analysis results as JSON

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend API   │    │   GitHub API    │
│   (HTML/JS)     │◄──►│   (FastAPI)     │◄──►│   (REST API)    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   Git Operations│
                       │   (GitPython)   │
                       └─────────────────┘
```

## 🛠️ Tech Stack

### Backend
- **FastAPI** - Modern, fast web framework for building APIs
- **Uvicorn** - ASGI server
- **GitPython** - Git repository operations
- **httpx** - Async HTTP client for GitHub API
- **Pydantic** - Data validation and settings management
- **Redis** - Caching and job queue (optional)

### Frontend
- **HTML5/CSS3/JavaScript** - Modern web standards
- **Tailwind CSS** - Utility-first CSS framework
- **Font Awesome** - Icon library

### DevOps
- **Docker** - Containerization
- **Docker Compose** - Multi-container orchestration

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- Git
- GitHub API Token (recommended)

### 1. Clone the Repository
```bash
git clone <repository-url>
cd GitTool
```

### 2. Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env

# Edit .env file and add your GitHub token
# GITHUB_TOKEN=ghp_your_token_here
```

### 3. Start the Backend Server

```bash
# Development mode with hot reload
uvicorn app.main:app --reload --port 8000

# Or use Docker Compose (includes Redis)
docker-compose up backend
```

### 4. Frontend Setup

```bash
# Navigate to frontend directory
cd ../frontend

# Start a simple HTTP server
python -m http.server 3000

# Or use any static file server
# The frontend will be available at http://localhost:3000
```

### 5. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## 📖 Usage Guide

### 1. Analyze a Repository

1. Enter a GitHub repository URL (e.g., `https://github.com/owner/repo`)
2. Select analysis modules:
   - **📊 Metadata**: Basic repository information and health metrics
   - **🔒 Security**: Secret scanning and vulnerability detection
   - **📈 Activity**: Commit patterns and contributor analysis
   - **👥 Community**: Community health and engagement metrics
   - **✨ Quality**: Code quality and maintainability (coming soon)
   - **📦 Dependencies**: Dependency analysis and security checks (coming soon)
3. Click "Start Analysis"
4. Monitor real-time progress
5. View detailed results

### 2. Analysis Modules Explained

#### 📊 Metadata Analysis
- Repository statistics (stars, forks, issues)
- Language breakdown and usage percentages
- Health score calculation
- Maintenance status assessment

#### 🔒 Security Analysis
- Secret detection (API keys, passwords, tokens)
- Security file presence (.gitignore, LICENSE, SECURITY.md)
- Code pattern analysis (hardcoded URLs, debug statements)
- Security recommendations

#### 📈 Activity Analysis
- Commit frequency and patterns
- Contributor diversity and distribution
- Bus factor calculation
- Community health assessment

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the backend directory:

```env
# Required
GITHUB_TOKEN=ghp_your_github_token_here

# Optional
REDIS_URL=redis://localhost:6379
GITHUB_API_RATE_LIMIT=5000
MAX_CLONE_SIZE_MB=100
CLONE_TIMEOUT_SECONDS=30
HOST=0.0.0.0
PORT=8000
DEBUG=false
LOG_LEVEL=INFO
```

### GitHub API Token

1. Go to [GitHub Settings > Developer settings > Personal access tokens](https://github.com/settings/tokens)
2. Click "Generate new token"
3. Select scopes: `repo`, `read:org`
4. Copy the token and add it to your `.env` file

## 📊 API Endpoints

### Core Endpoints

- `POST /api/analyze` - Start repository analysis
- `GET /api/status/{job_id}` - Check analysis status
- `GET /api/result/{job_id}` - Get analysis results
- `GET /api/health` - Health check
- `GET /docs` - Auto-generated API documentation

### Example Usage

```bash
# Start analysis
curl -X POST "http://localhost:8000/api/analyze" \
     -H "Content-Type: application/json" \
     -d '{
       "url": "https://github.com/owner/repo",
       "modules": ["metadata", "security", "activity"]
     }'

# Check status
curl "http://localhost:8000/api/status/{job_id}"

# Get results
curl "http://localhost:8000/api/result/{job_id}"
```

## 🐳 Docker Deployment

### Using Docker Compose (Recommended)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Individual Services

```bash
# Build backend image
cd backend
docker build -t github-omniscan-backend .

# Run backend
docker run -p 8000:8000 \
  -e GITHUB_TOKEN=your_token_here \
  github-omniscan-backend
```

## 🚀 Production Deployment

### Railway

1. Connect your GitHub repository to Railway
2. Set environment variables in Railway dashboard
3. Deploy automatically

### Render

1. Create a new Web Service on Render
2. Connect your GitHub repository
3. Set build command: `pip install -r requirements.txt`
4. Set start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables

### DigitalOcean

1. Create a Droplet with Docker
2. Clone repository
3. Run with Docker Compose
4. Set up Nginx reverse proxy (optional)

## 🔒 Security Considerations

- **GitHub Token**: Store securely, never commit to version control
- **Temporary Files**: Repository clones are automatically cleaned up
- **Rate Limiting**: Respects GitHub API rate limits
- **Input Validation**: All inputs are validated before processing
- **Error Handling**: Sensitive information is not exposed in error messages

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'Add amazing feature'`
4. Push to the branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

## 📝 Development Roadmap

- [ ] AI-powered code insights
- [ ] Compare two repositories
- [ ] Export to PDF reports
- [ ] User authentication and history
- [ ] Real-time WebSocket updates
- [ ] Advanced code quality metrics
- [ ] Integration with more Git providers

## 🐛 Troubleshooting

### Common Issues

**"Failed to clone repository"**
- Check if the repository is public or if you have access
- Verify the GitHub URL format
- Check your internet connection

**"GitHub API rate limit exceeded"**
- Add a GitHub API token to your `.env` file
- Wait for the rate limit to reset (typically 1 hour)

**"Analysis failed"**
- Check the backend logs for detailed error messages
- Ensure all dependencies are installed
- Verify the repository exists and is accessible

### Debug Mode

Enable debug logging by setting `DEBUG=true` and `LOG_LEVEL=DEBUG` in your `.env` file.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - Modern Python web framework
- [Tailwind CSS](https://tailwindcss.com/) - Utility-first CSS framework
- [GitPython](https://gitpython.readthedocs.io/) - Git library for Python
- [GitHub API](https://docs.github.com/en/rest) - GitHub REST API

## 📞 Support

If you encounter any issues or have questions:

1. Check the [Troubleshooting](#-troubleshooting) section
2. Search existing [Issues](../../issues)
3. Create a new issue with detailed information
4. Join our community discussions

---

**Built with ❤️ by the GitHub OmniScan (Rishi Patel)**
