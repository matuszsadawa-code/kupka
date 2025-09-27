# Installation and Setup Guide

## System Requirements

### Minimum Requirements

- **Operating System**: Windows 10/11, macOS 10.15+, or Linux (Ubuntu 18.04+)
- **Python**: 3.11 or higher
- **Memory**: 4GB RAM minimum, 8GB recommended
- **Storage**: 2GB free space for application and data
- **Network**: Stable internet connection for exchange API access

### Recommended Requirements

- **Python**: 3.12 (latest stable)
- **Memory**: 16GB RAM for multiple strategies
- **Storage**: SSD with 10GB free space
- **CPU**: Multi-core processor for concurrent strategy execution

## Installation Methods

### Method 1: Quick Setup (Recommended)

1. **Clone the Repository**
   ```bash
   git clone https://github.com/your-username/grid-futures-trader.git
   cd grid-futures-trader
   ```

2. **Run Setup Script**
   ```bash
   # Windows (PowerShell)
   .\scripts\setup.ps1
   
   # macOS/Linux
   chmod +x scripts/setup.sh
   ./scripts/setup.sh
   ```

3. **Configure Environment**
   ```bash
   cp .env.example .env
   # Edit .env file with your settings
   ```

4. **Start Application**
   ```bash
   python -m app.main
   ```

### Method 2: Manual Installation

#### Step 1: Python Environment Setup

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

# Upgrade pip
python -m pip install --upgrade pip
```

#### Step 2: Install Dependencies

```bash
# Install production dependencies
pip install -e .

# Install development dependencies (optional)
pip install -e ".[dev]"

# Install testing dependencies (optional)
pip install -e ".[test]"
```

#### Step 3: Database Setup

```bash
# Initialize database
python -m alembic upgrade head

# Create initial data (optional)
python scripts/init_db.py
```

#### Step 4: Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit configuration file
# Use your preferred text editor
notepad .env  # Windows
nano .env     # Linux/macOS
```

## Configuration

### Environment Variables

Create a `.env` file in the project root with the following configuration:

```bash
# Application Configuration
APP_NAME="Grid Futures Trader"
APP_VERSION="1.0.0"
APP_ENV=development
APP_DEBUG=true
APP_HOST=0.0.0.0
APP_PORT=8000

# Database Configuration
DATABASE_URL=sqlite:///./data/grid_trader.db

# Gate.io API Configuration
GATEIO_API_KEY=your_api_key_here
GATEIO_SECRET_KEY=your_secret_key_here
GATEIO_PASSPHRASE=your_passphrase_here
GATEIO_SANDBOX=true  # Set to false for live trading

# Security Configuration
SECRET_KEY=your_secret_key_here_minimum_32_characters
CORS_ORIGINS=http://localhost:3000,http://localhost:8000

# Logging Configuration
LOG_LEVEL=INFO
LOG_FORMAT=json
LOG_FILE=logs/app.log

# Trading Configuration
MAX_STRATEGIES_PER_SYMBOL=5
MAX_GRID_LEVELS=50
MIN_CAPITAL_USDT=10.0
DEFAULT_LEVERAGE=1

# Redis Configuration (Optional)
REDIS_URL=redis://localhost:6379/0
REDIS_PASSWORD=

# Monitoring Configuration (Optional)
PROMETHEUS_PORT=9090
METRICS_ENABLED=true

# Notification Configuration (Optional)
EMAIL_SMTP_HOST=smtp.gmail.com
EMAIL_SMTP_PORT=587
EMAIL_USERNAME=your_email@gmail.com
EMAIL_PASSWORD=your_app_password
EMAIL_FROM=your_email@gmail.com

# Webhook Configuration (Optional)
WEBHOOK_URL=https://your-webhook-url.com/alerts
WEBHOOK_SECRET=your_webhook_secret
```

### Gate.io API Setup

1. **Create Gate.io Account**
   - Visit [Gate.io](https://www.gate.io) and create an account
   - Complete KYC verification for futures trading
   - Enable futures trading in your account settings

2. **Generate API Keys**
   - Go to Account Settings → API Management
   - Create new API key with the following permissions:
     - Futures Trading
     - Read Account Information
     - Read Trading History
   - **Important**: Restrict API access to your IP address for security

3. **Configure API Credentials**
   ```bash
   # In your .env file
   GATEIO_API_KEY=your_actual_api_key
   GATEIO_SECRET_KEY=your_actual_secret_key
   GATEIO_PASSPHRASE=your_actual_passphrase
   
   # For testing, use sandbox
   GATEIO_SANDBOX=true
   
   # For live trading, set to false
   GATEIO_SANDBOX=false
   ```

### Database Configuration

#### SQLite (Default - Recommended for Development)

```bash
# In .env file
DATABASE_URL=sqlite:///./data/grid_trader.db
```

#### PostgreSQL (Recommended for Production)

```bash
# Install PostgreSQL driver
pip install psycopg2-binary

# In .env file
DATABASE_URL=postgresql://username:password@localhost:5432/grid_trader
```

#### MySQL (Alternative)

```bash
# Install MySQL driver
pip install pymysql

# In .env file
DATABASE_URL=mysql+pymysql://username:password@localhost:3306/grid_trader
```

## Running the Application

### Development Mode

```bash
# Activate virtual environment
source .venv/bin/activate  # Linux/macOS
.venv\Scripts\activate     # Windows

# Start development server
python -m app.main

# Or use uvicorn directly
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Production Mode

```bash
# Install production server
pip install gunicorn

# Start production server
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

# Or use uvicorn for production
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Using Docker (Optional)

```bash
# Build Docker image
docker build -t grid-futures-trader .

# Run container
docker run -d \
  --name grid-trader \
  -p 8000:8000 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/.env:/app/.env \
  grid-futures-trader

# View logs
docker logs -f grid-trader
```

### Using Docker Compose (Recommended for Production)

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Verification

### 1. Health Check

Visit `http://localhost:8000/health` to verify the application is running:

```json
{
  "status": "healthy",
  "version": "1.0.0",
  "database": "connected",
  "exchange": "connected"
}
```

### 2. API Documentation

Visit `http://localhost:8000/docs` to access the interactive API documentation.

### 3. Web Interface

Visit `http://localhost:8000` to access the trading dashboard.

### 4. Test Exchange Connection

```bash
# Run connection test
python scripts/test_exchange.py

# Expected output:
# ✓ API credentials valid
# ✓ Futures account accessible
# ✓ WebSocket connection established
# ✓ Market data streaming
```

## Troubleshooting

### Common Issues

#### 1. Import Errors

```bash
# Error: ModuleNotFoundError
# Solution: Ensure virtual environment is activated and dependencies installed
source .venv/bin/activate
pip install -e .
```

#### 2. Database Connection Issues

```bash
# Error: Database connection failed
# Solution: Check database URL and permissions
python scripts/test_db.py
```

#### 3. Exchange API Errors

```bash
# Error: Authentication failed
# Solution: Verify API credentials and permissions
python scripts/test_exchange.py
```

#### 4. Port Already in Use

```bash
# Error: Port 8000 already in use
# Solution: Use different port or kill existing process
uvicorn app.main:app --port 8001

# Or find and kill process using port 8000
# Windows
netstat -ano | findstr :8000
taskkill /PID <process_id> /F

# Linux/macOS
lsof -ti:8000 | xargs kill -9
```

### Log Analysis

```bash
# View application logs
tail -f logs/app.log

# View error logs only
grep "ERROR" logs/app.log

# View trading activity
grep "TRADE" logs/app.log
```

### Performance Monitoring

```bash
# Check system resources
python scripts/system_check.py

# Monitor database performance
python scripts/db_stats.py

# Check exchange API latency
python scripts/latency_test.py
```

## Security Considerations

### 1. API Key Security

- Never commit API keys to version control
- Use environment variables for sensitive data
- Restrict API key permissions to minimum required
- Regularly rotate API keys
- Monitor API key usage for suspicious activity

### 2. Network Security

- Use HTTPS in production
- Configure firewall rules
- Restrict database access
- Use VPN for remote access

### 3. Application Security

- Keep dependencies updated
- Regular security audits
- Monitor for vulnerabilities
- Use strong passwords and 2FA

## Backup and Recovery

### 1. Database Backup

```bash
# SQLite backup
cp data/grid_trader.db data/backup/grid_trader_$(date +%Y%m%d).db

# PostgreSQL backup
pg_dump grid_trader > backup/grid_trader_$(date +%Y%m%d).sql
```

### 2. Configuration Backup

```bash
# Backup configuration (without secrets)
cp .env.example backup/.env.template
```

### 3. Strategy Export

```bash
# Export strategy configurations
python scripts/export_strategies.py --output backup/strategies.json
```

## Updates and Maintenance

### 1. Application Updates

```bash
# Pull latest changes
git pull origin main

# Update dependencies
pip install -e . --upgrade

# Run database migrations
python -m alembic upgrade head

# Restart application
```

### 2. Dependency Updates

```bash
# Check for outdated packages
pip list --outdated

# Update specific package
pip install --upgrade package_name

# Update all packages (use with caution)
pip install --upgrade -r requirements.txt
```

### 3. Database Maintenance

```bash
# Vacuum SQLite database
python scripts/vacuum_db.py

# Analyze database performance
python scripts/analyze_db.py

# Clean old logs
python scripts/cleanup_logs.py --days 30
```

## Support and Resources

### Documentation

- [API Documentation](./API.md)
- [Trading Logic](./TRADING_LOGIC.md)
- [Architecture Overview](./ARCHITECTURE.md)
- [Development Guide](./DEVELOPMENT.md)

### Community

- GitHub Issues: Report bugs and feature requests
- Discord Server: Real-time community support
- Documentation Wiki: Community-maintained guides

### Professional Support

- Email: support@grid-futures-trader.com
- Priority Support: Available for enterprise users
- Custom Development: Contact for custom features

## Next Steps

After successful installation:

1. **Read the Trading Logic Documentation** to understand how grid trading works
2. **Start with Sandbox Mode** to test strategies without real money
3. **Create Your First Strategy** using the web interface
4. **Monitor Performance** and adjust parameters as needed
5. **Join the Community** for tips and best practices

Remember: Always start with small amounts and thoroughly test your strategies before deploying significant capital.