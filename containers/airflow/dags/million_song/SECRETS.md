# Secrets Management Guide

## Overview

This guide covers best practices for managing secrets in the Million Song project across different environments.

## Table of Contents

- [Quick Start](#quick-start)
- [Local Development](#local-development)
- [Production Deployment](#production-deployment)
- [Secrets Management Tools](#secrets-management-tools)
- [Best Practices](#best-practices)

## Quick Start

### DO's ✅
- Use environment variables for secrets
- Use secret management tools (AWS Secrets Manager, HashiCorp Vault)
- Rotate secrets regularly
- Use different secrets for each environment
- Encrypt secrets at rest and in transit

### DON'Ts ❌
- Never commit secrets to version control
- Don't hardcode credentials in code
- Don't share secrets via email/Slack
- Don't use the same secrets across environments
- Don't store secrets in plain text files

## Local Development

### Using .env Files

1. **Create `.env` file** (never commit this!):
```bash
# MinIO Configuration
MINIO_LOGIN=minioadmin
MINIO_PASSWORD=minioadmin
MINIO_ENDPOINT=http://localhost:9000

# Database
DATABASE_PASSWORD=local_dev_password

# API Keys (if needed)
EXTERNAL_API_KEY=your_dev_key_here
```

2. **Load environment variables**:
```python
from dotenv import load_dotenv
load_dotenv()

import os
minio_login = os.getenv('MINIO_LOGIN')
```

3. **Add to `.gitignore`**:
```
.env
.env.local
.env.*.local
```

### Using python-dotenv

```bash
pip install python-dotenv
```

```python
# In your code
from dotenv import load_dotenv, find_dotenv

# Load .env file
load_dotenv(find_dotenv())
```

## Production Deployment

### AWS Secrets Manager

#### Setup
```bash
# Install AWS CLI
pip install awscli boto3

# Configure AWS credentials
aws configure
```

#### Store Secrets
```bash
# Store MinIO credentials
aws secretsmanager create-secret \
    --name million-song/minio \
    --description "MinIO credentials for Million Song project" \
    --secret-string '{"login":"admin","password":"secure_password_here"}'

# Store database credentials
aws secretsmanager create-secret \
    --name million-song/database \
    --secret-string '{"password":"db_password_here"}'
```

#### Retrieve Secrets in Code
```python
import boto3
import json

def get_secret(secret_name: str) -> dict:
    """Retrieve secret from AWS Secrets Manager."""
    client = boto3.client('secretsmanager', region_name='us-east-1')
    
    try:
        response = client.get_secret_value(SecretId=secret_name)
        return json.loads(response['SecretString'])
    except Exception as e:
        logger.error(f"Failed to retrieve secret: {e}")
        raise

# Usage
minio_creds = get_secret('million-song/minio')
MINIO_LOGIN = minio_creds['login']
MINIO_PASSWORD = minio_creds['password']
```

#### Airflow Integration
```python
# In Airflow DAG
from airflow.providers.amazon.aws.hooks.secrets_manager import SecretsManagerHook

def get_minio_credentials():
    """Get MinIO credentials from AWS Secrets Manager."""
    hook = SecretsManagerHook()
    secret = hook.get_secret('million-song/minio')
    return json.loads(secret)
```

### HashiCorp Vault

#### Setup
```bash
# Install Vault
brew install vault  # macOS
# or download from https://www.vaultproject.io/downloads

# Start Vault dev server (development only!)
vault server -dev

# Set environment variable
export VAULT_ADDR='http://127.0.0.1:8200'
export VAULT_TOKEN='root_token_here'
```

#### Store Secrets
```bash
# Enable KV secrets engine
vault secrets enable -path=million-song kv-v2

# Store MinIO credentials
vault kv put million-song/minio \
    login=minioadmin \
    password=secure_password

# Store database credentials
vault kv put million-song/database \
    password=db_password
```

#### Retrieve Secrets in Code
```python
import hvac

def get_vault_secret(path: str, key: str) -> str:
    """Retrieve secret from HashiCorp Vault."""
    client = hvac.Client(
        url='http://127.0.0.1:8200',
        token=os.getenv('VAULT_TOKEN')
    )
    
    secret = client.secrets.kv.v2.read_secret_version(path=path)
    return secret['data']['data'][key]

# Usage
MINIO_LOGIN = get_vault_secret('million-song/minio', 'login')
MINIO_PASSWORD = get_vault_secret('million-song/minio', 'password')
```

### Azure Key Vault

#### Setup
```bash
# Install Azure CLI
pip install azure-cli azure-keyvault-secrets

# Login to Azure
az login
```

#### Store Secrets
```bash
# Create Key Vault
az keyvault create \
    --name million-song-vault \
    --resource-group your-resource-group \
    --location eastus

# Store secrets
az keyvault secret set \
    --vault-name million-song-vault \
    --name minio-login \
    --value "minioadmin"

az keyvault secret set \
    --vault-name million-song-vault \
    --name minio-password \
    --value "secure_password"
```

#### Retrieve Secrets in Code
```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

def get_azure_secret(vault_url: str, secret_name: str) -> str:
    """Retrieve secret from Azure Key Vault."""
    credential = DefaultAzureCredential()
    client = SecretClient(vault_url=vault_url, credential=credential)
    
    secret = client.get_secret(secret_name)
    return secret.value

# Usage
VAULT_URL = "https://million-song-vault.vault.azure.net/"
MINIO_LOGIN = get_azure_secret(VAULT_URL, "minio-login")
MINIO_PASSWORD = get_azure_secret(VAULT_URL, "minio-password")
```

### Google Cloud Secret Manager

#### Setup
```bash
# Install Google Cloud SDK
pip install google-cloud-secret-manager

# Authenticate
gcloud auth application-default login
```

#### Store Secrets
```bash
# Create secrets
echo -n "minioadmin" | gcloud secrets create minio-login \
    --data-file=- \
    --replication-policy="automatic"

echo -n "secure_password" | gcloud secrets create minio-password \
    --data-file=- \
    --replication-policy="automatic"
```

#### Retrieve Secrets in Code
```python
from google.cloud import secretmanager

def get_gcp_secret(project_id: str, secret_id: str, version_id: str = "latest") -> str:
    """Retrieve secret from Google Cloud Secret Manager."""
    client = secretmanager.SecretManagerServiceClient()
    
    name = f"projects/{project_id}/secrets/{secret_id}/versions/{version_id}"
    response = client.access_secret_version(request={"name": name})
    
    return response.payload.data.decode('UTF-8')

# Usage
PROJECT_ID = "your-gcp-project"
MINIO_LOGIN = get_gcp_secret(PROJECT_ID, "minio-login")
MINIO_PASSWORD = get_gcp_secret(PROJECT_ID, "minio-password")
```

## Kubernetes Secrets

### Create Secret
```bash
# Create secret from literals
kubectl create secret generic million-song-secrets \
    --from-literal=minio-login=minioadmin \
    --from-literal=minio-password=secure_password

# Create secret from file
kubectl create secret generic million-song-secrets \
    --from-env-file=.env
```

### Use in Deployment
```yaml
apiVersion: v1
kind: Pod
metadata:
  name: million-song-app
spec:
  containers:
  - name: app
    image: million-song:latest
    env:
    - name: MINIO_LOGIN
      valueFrom:
        secretKeyRef:
          name: million-song-secrets
          key: minio-login
    - name: MINIO_PASSWORD
      valueFrom:
        secretKeyRef:
          name: million-song-secrets
          key: minio-password
```

## Best Practices

### 1. Principle of Least Privilege
- Grant minimum permissions required
- Use role-based access control (RBAC)
- Separate secrets by environment and service

### 2. Secret Rotation
```python
# Example: Rotate MinIO password
def rotate_minio_password():
    """Rotate MinIO password in Secrets Manager."""
    new_password = generate_secure_password()
    
    # Update in secrets manager
    update_secret('million-song/minio', {'password': new_password})
    
    # Update in MinIO
    update_minio_password(new_password)
    
    # Restart services
    restart_services()
```

### 3. Audit Logging
- Enable audit logs for secret access
- Monitor for suspicious activity
- Set up alerts for unauthorized access

### 4. Encryption
- Encrypt secrets at rest
- Use TLS for transit
- Use strong encryption algorithms (AES-256)

### 5. Backup & Disaster Recovery
- Regular backups of secrets
- Test recovery procedures
- Document recovery process

## Environment-Specific Secrets

### Development
```bash
# .env.development
MINIO_LOGIN=dev_admin
MINIO_PASSWORD=dev_password_12345
MINIO_ENDPOINT=http://localhost:9000
```

### Staging
```bash
# .env.staging
MINIO_LOGIN=staging_admin
MINIO_PASSWORD=staging_secure_password
MINIO_ENDPOINT=https://staging-minio.example.com
```

### Production
```bash
# Use secrets manager - DO NOT use .env file in production!
# Retrieve from AWS Secrets Manager, Vault, etc.
```

## Testing with Secrets

### Mock Secrets in Tests
```python
# tests/conftest.py
import pytest

@pytest.fixture
def mock_secrets(monkeypatch):
    """Mock secrets for testing."""
    monkeypatch.setenv('MINIO_LOGIN', 'test_user')
    monkeypatch.setenv('MINIO_PASSWORD', 'test_password')
    monkeypatch.setenv('MINIO_ENDPOINT', 'http://localhost:9000')
```

## Troubleshooting

### Secret Not Found
1. Verify secret name is correct
2. Check IAM permissions
3. Verify region (AWS)
4. Check secret version

### Permission Denied
1. Review IAM policy
2. Check service account permissions
3. Verify API credentials
4. Check network access

### Secret Expired
1. Rotate secret
2. Update references
3. Restart services

## Additional Resources

- [AWS Secrets Manager Documentation](https://docs.aws.amazon.com/secretsmanager/)
- [HashiCorp Vault Documentation](https://www.vaultproject.io/docs)
- [Azure Key Vault Documentation](https://docs.microsoft.com/azure/key-vault/)
- [GCP Secret Manager Documentation](https://cloud.google.com/secret-manager/docs)
- [12-Factor App - Config](https://12factor.net/config)

## Security Checklist

- [ ] Secrets not committed to version control
- [ ] `.env` files in `.gitignore`
- [ ] Different secrets per environment
- [ ] Secrets encrypted at rest
- [ ] TLS/SSL for transit
- [ ] Regular secret rotation enabled
- [ ] Audit logging configured
- [ ] Least privilege access enforced
- [ ] Backup and recovery tested
- [ ] Team trained on secret management

---

**Remember**: The security of your application is only as strong as your weakest secret. Treat all credentials as highly sensitive!
