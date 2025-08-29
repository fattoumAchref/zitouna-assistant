# Production Deployment Guide - Zitouna Bank AI Assistant

## 🖥️ System Requirements

### Hardware Specifications
- **CPU**: 8+ cores recommended for banking environments
- **RAM**: 32GB minimum for production, 64GB recommended
- **Storage**: 
  - 25GB+ for models and system components
  - SSD recommended for optimal ChromaDB performance
  - Additional storage for compliance document repository
- **GPU**: Optional NVIDIA GPU for acceleration (Tesla T4+ recommended)
- **Network**: Gigabit Ethernet for internal banking network

### Software Requirements
- **OS**: Windows Server 2019+, Ubuntu 20.04+, RHEL 8+
- **Python**: 3.9-3.11 (3.10 recommended for stability)
- **Ollama**: Latest stable version (1.0+)
- **Git**: Version control and deployment management

## 📦 Production Installation

### 1. Environment Preparation
```bash
# Create production directory
sudo mkdir -p /opt/zitouna-ai-assistant
cd /opt/zitouna-ai-assistant

# Clone repository
git clone [repository-url] .

# Set appropriate permissions
sudo chown -R app:app /opt/zitouna-ai-assistant
```

### 2. Python Environment Setup
```bash
# Create production virtual environment
python3.10 -m venv venv

# Activate environment
source venv/bin/activate

# Upgrade pip and install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Verify installation
pip list | grep -E "(streamlit|chromadb|ollama)"
```

### 3. Ollama Production Setup
```bash
# Install Ollama for production
curl -fsSL https://ollama.ai/install.sh | sh

# Configure Ollama service
sudo systemctl enable ollama
sudo systemctl start ollama

# Download required models for banking environment
ollama pull deepseek-r1        # Primary reasoning model (8GB)
ollama pull llama3.2:3b        # Conversation AI (2GB)
ollama pull nomic-embed-text   # French banking embeddings (1GB)

# Verify model installation
ollama list
```

### 4. Document Repository Setup
```bash
# Create secure document structure
sudo mkdir -p /data/compliance/{documents,processed,backups}
sudo mkdir -p /data/chroma
sudo mkdir -p /var/log/zitouna-ai

# Set secure permissions
sudo chown -R app:app /data/
sudo chmod 750 /data/compliance/

# Copy compliance documents
# Ensure documents are properly organized by category
```

### 5. Configuration Management
```bash
# Copy production configuration
cp config/documents.json.production config/documents.json

# Configure for banking environment
cat > config/production.env << EOF
OLLAMA_HOST=localhost:11434
CHROMA_HOST=localhost:8000
LOG_LEVEL=INFO
MAX_CONCURRENT_USERS=50
BANKING_MODE=true
AUDIT_LOGGING=true
EOF
```

### 6. Document Processing and Database Initialization
```bash
# Process compliance documents
python src/document_processing/load_docs.py --reset --production

# Warm up system for optimal performance
python src/utils/warmup.py --production

# Verify system health
python src/utils/benchmark.py --health --production
```

## 🚀 Production Deployment

### Systemd Service Configuration
```bash
# Create systemd service file
sudo cat > /etc/systemd/system/zitouna-ai-assistant.service << EOF
[Unit]
Description=Zitouna Bank AI Compliance Assistant
After=network.target ollama.service
Requires=ollama.service

[Service]
Type=simple
User=app
Group=app
WorkingDirectory=/opt/zitouna-ai-assistant
Environment=PATH=/opt/zitouna-ai-assistant/venv/bin
ExecStart=/opt/zitouna-ai-assistant/venv/bin/streamlit run src/main.py --server.port=8501 --server.address=0.0.0.0
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable zitouna-ai-assistant
sudo systemctl start zitouna-ai-assistant
```

### Reverse Proxy Configuration (Nginx)
```nginx
# /etc/nginx/sites-available/zitouna-ai-assistant
server {
    listen 443 ssl http2;
    server_name ai-compliance.zitouna.internal;

    ssl_certificate /etc/ssl/certs/zitouna-internal.crt;
    ssl_certificate_key /etc/ssl/private/zitouna-internal.key;

    location / {
        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 📊 Monitoring & Health Checks

### Automated Health Monitoring
```bash
# Create health check script
cat > /opt/zitouna-ai-assistant/scripts/health_check.sh << 'EOF'
#!/bin/bash

# Check Ollama service
if ! curl -s http://localhost:11434/api/version > /dev/null; then
    echo "ERROR: Ollama service not responding"
    exit 1
fi

# Check models availability
if ! ollama list | grep -q "deepseek-r1"; then
    echo "ERROR: DeepSeek-R1 model not available"
    exit 1
fi

# Check application health
if ! python src/utils/benchmark.py --health --quiet; then
    echo "ERROR: Application health check failed"
    exit 1
fi

echo "OK: All systems operational"
EOF

chmod +x /opt/zitouna-ai-assistant/scripts/health_check.sh
```

### Cron-based Monitoring
```bash
# Add to crontab for automated monitoring
(crontab -l 2>/dev/null; echo "*/5 * * * * /opt/zitouna-ai-assistant/scripts/health_check.sh >> /var/log/zitouna-ai/health.log 2>&1") | crontab -
```

### Log Management
```bash
# Configure log rotation
sudo cat > /etc/logrotate.d/zitouna-ai-assistant << EOF
/var/log/zitouna-ai/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    copytruncate
}
EOF
```

## 🔒 Security Configuration

### Network Security
```bash
# Configure firewall (UFW example)
sudo ufw allow from 10.0.0.0/8 to any port 8501 comment 'Zitouna AI Assistant'
sudo ufw deny 8501 comment 'Block external access to AI Assistant'

# Configure internal DNS
echo "10.x.x.x ai-compliance.zitouna.internal" >> /etc/hosts
```

### Data Protection
```bash
# Enable audit logging
cat >> config/production.env << EOF
AUDIT_LOG_ENABLED=true
AUDIT_LOG_PATH=/var/log/zitouna-ai/audit.log
DATA_ENCRYPTION=true
SESSION_TIMEOUT=3600
EOF

# Set up backup encryption
gpg --gen-key  # Generate encryption key for backups
```

### Access Control Integration
```bash
# Configure LDAP/AD integration (example)
cat > config/auth.conf << EOF
AUTH_METHOD=ldap
LDAP_SERVER=ldap://ad.zitouna.internal
LDAP_BASE_DN=ou=Banking,dc=zitouna,dc=internal
AUTHORIZED_GROUPS=Compliance,Risk,Management
EOF
```

## 📋 Backup & Recovery

### Automated Backup Strategy
```bash
# Create backup script
cat > /opt/zitouna-ai-assistant/scripts/backup.sh << 'EOF'
#!/bin/bash

BACKUP_DIR="/backup/zitouna-ai/$(date +%Y%m%d_%H%M%S)"
mkdir -p $BACKUP_DIR

# Backup vector database
cp -r /data/chroma $BACKUP_DIR/

# Backup configuration
cp -r config/ $BACKUP_DIR/

# Backup logs
cp -r /var/log/zitouna-ai/ $BACKUP_DIR/

# Encrypt backup
tar czf - $BACKUP_DIR | gpg --encrypt -r backup@zitouna.com > $BACKUP_DIR.tar.gz.gpg

echo "Backup completed: $BACKUP_DIR.tar.gz.gpg"
EOF

# Schedule daily backups
(crontab -l 2>/dev/null; echo "0 2 * * * /opt/zitouna-ai-assistant/scripts/backup.sh") | crontab -
```

## 🔧 Performance Optimization

### Production Tuning
```python
# config/production.py
class ProductionConfig:
    # Optimized for banking workload
    OLLAMA_NUM_CTX = 32768
    VECTOR_SEARCH_K = 5
    CHUNK_SIZE = 1200
    BATCH_SIZE = 100
    
    # Caching optimization
    CACHE_TTL = 3600
    MAX_CACHE_SIZE = "2GB"
    
    # Concurrency settings
    MAX_WORKERS = 8
    REQUEST_TIMEOUT = 300
    
    # Banking-specific settings
    AUDIT_RETENTION_DAYS = 2555  # 7 years
    SESSION_TIMEOUT = 3600       # 1 hour
```

### Resource Monitoring
```bash
# Install monitoring tools
pip install psutil prometheus-client

# Create monitoring dashboard
python src/utils/monitoring.py --prometheus --port 9090
```

## 🎯 Banking Environment Considerations

### Compliance Requirements
- **Audit Logging**: All queries and responses logged with timestamps
- **Data Retention**: 7-year retention policy for compliance
- **Access Control**: Role-based access for different banking functions
- **Backup Verification**: Regular backup restoration testing

### Performance Standards
- **Response Time**: < 60 seconds for RAG queries in production
- **Availability**: 99.9% uptime during banking hours
- **Concurrency**: Support for 50+ concurrent compliance officers
- **Security**: Zero external data transmission

### Regulatory Alignment
- **Data Sovereignty**: 100% local processing
- **French Regulations**: Compliance with local banking laws
- **International Standards**: Basel III and other international frameworks

## 📞 Support & Maintenance

### System Administration
```bash
# Check system status
sudo systemctl status zitouna-ai-assistant

# View real-time logs
sudo journalctl -u zitouna-ai-assistant -f

# Performance monitoring
python src/utils/benchmark.py --continuous --interval 300
```

### Troubleshooting Common Issues
```bash
# Restart services if needed
sudo systemctl restart ollama
sudo systemctl restart zitouna-ai-assistant

# Clear cache if performance degrades
python src/utils/cache_manager.py --clear

# Rebuild database if corruption detected
python src/document_processing/load_docs.py --rebuild
```