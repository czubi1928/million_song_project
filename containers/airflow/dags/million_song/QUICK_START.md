# Quick Start Guide

## ⚡ 5-Minute Setup

### 1. Prerequisites Check

```bash
# Check Python version (need 3.10+)
python --version

# Check Docker (need 20.10+)
docker --version

# Check Git (need 2.30+)
git --version
```

### 2. Clone & Setup

```bash
# Clone repository
git clone <your-repo-url>
cd million_song_project/containers/airflow/dags/million_song

# Setup environment
make init
# or manually:
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

### 3. Run Tests

```bash
# Run all tests
make test

# Check code quality
make check
```

### 4. Start Services

```bash
# Start Docker services
make docker-up

# Access services:
# - Airflow: http://localhost:8080
# - MinIO: http://localhost:9001
# - API: http://localhost:8000
```

### 5. Run Pipeline

```bash
# Trigger Airflow DAG
make run-dag

# Or via Airflow UI:
# 1. Visit http://localhost:8080
# 2. Login (admin/admin)
# 3. Enable "million_song_dag"
# 4. Trigger manually
```

## 🎯 Common Commands

```bash
# Development
make init          # Setup everything
make test          # Run tests
make format        # Format code
make lint          # Lint code
make typecheck     # Type check
make check         # All quality checks

# Docker
make docker-up     # Start services
make docker-down   # Stop services
make docker-logs   # View logs
make docker-clean  # Clean everything

# Pipeline
make run-dag       # Run Airflow DAG
make dbt-run       # Run dbt models
make dbt-test      # Test dbt models

# Help
make help          # Show all commands
```

## 📋 Prerequisites

### Required
- **Python 3.10+** - [Download](https://www.python.org/downloads/)
- **Docker 20.10+** - [Download](https://docs.docker.com/get-docker/)
- **Git 2.30+** - [Download](https://git-scm.com/downloads)

### Recommended
- **Make** - Task automation
- **VS Code** - IDE with Python extension

### System Requirements
- **Minimum**: 2 CPU cores, 4GB RAM, 10GB disk
- **Recommended**: 4+ CPU cores, 8GB RAM, 20GB disk

## 🚀 Next Steps

1. **Read Documentation**
   - README.md - Project overview
   - WORKFLOWS.md - CI/CD setup
   - CONTRIBUTING.md - How to contribute

2. **Setup GitHub Actions**
   - Push code to GitHub
   - Enable Actions in settings
   - Watch workflows run

3. **Deploy to Cloud** (Optional)
   - See INFRASTRUCTURE.md
   - Choose platform (AWS/GCP/Azure)
   - Follow deployment guide

4. **Enable Monitoring**
   - Check monitoring.py
   - Setup dashboards
   - Configure alerts

## 🆘 Troubleshooting

### Docker Issues
```bash
# Check if Docker is running
docker ps

# Restart Docker Desktop
# Then: make docker-up
```

### Python Issues
```bash
# Check Python version
python --version

# Recreate virtual environment
rm -rf venv
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Test Failures
```bash
# Run specific test
pytest tests/test_extract.py -v

# Clear pytest cache
rm -rf .pytest_cache
pytest --cache-clear
```

### Port Conflicts
```bash
# Check what's using port 8080
netstat -ano | findstr :8080  # Windows
lsof -i :8080                 # macOS/Linux

# Kill process or change port in docker-compose.yaml
```

## 📚 Key Files

- `README.md` - Main documentation
- `WORKFLOWS.md` - GitHub Actions guide
- `Makefile` - Command shortcuts
- `docker-compose.yaml` - Service definitions
- `requirements.txt` - Python dependencies
- `config.yaml` - Application configuration

## 💡 Tips

1. **Use Make commands** - They handle everything
2. **Check logs** - `make docker-logs` for debugging
3. **Read docs** - All questions answered in docs/
4. **Run tests** - Before committing changes
5. **Format code** - `make format` before commits

## 🎓 Learning Path

1. ✅ Setup environment
2. ✅ Run tests
3. ✅ Start services
4. ✅ Explore Airflow UI
5. ✅ Check MinIO buckets
6. ✅ Query API endpoints
7. ✅ Modify pipeline
8. ✅ Add tests
9. ✅ Deploy to cloud

## 🔗 Useful Links

- [Project README](README.md)
- [Workflows Guide](WORKFLOWS.md)
- [Contributing](CONTRIBUTING.md)
- [Secrets Management](SECRETS.md)
- [Infrastructure](INFRASTRUCTURE.md)

## ✅ Checklist

Before starting:
- [ ] Python 3.10+ installed
- [ ] Docker installed and running
- [ ] Git installed
- [ ] Repository cloned
- [ ] Virtual environment created
- [ ] Dependencies installed

First run:
- [ ] Tests passing (`make test`)
- [ ] Docker services started (`make docker-up`)
- [ ] Airflow accessible (http://localhost:8080)
- [ ] MinIO accessible (http://localhost:9001)

## 🎉 You're Ready!

Now you can:
- ✨ Develop features
- 🧪 Write tests
- 🚀 Deploy to production
- 📊 Monitor performance
- 🔒 Manage secrets securely

**Happy coding!** 🎯

---

Need help? Check documentation or open an issue!
