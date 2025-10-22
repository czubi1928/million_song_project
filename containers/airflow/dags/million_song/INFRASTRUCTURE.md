# Infrastructure as Code Guide

## Overview

This guide covers deploying the Million Song project to various cloud platforms using Infrastructure as Code (IaC).

## Deployment Options

### 1. AWS Deployment

#### Using Terraform

```hcl
# main.tf
provider "aws" {
  region = "us-east-1"
}

# S3 Bucket (alternative to MinIO)
resource "aws_s3_bucket" "million_song" {
  bucket = "million-song-data-${var.environment}"
  
  tags = {
    Name        = "Million Song Data"
    Environment = var.environment
  }
}

# RDS for DuckDB alternative (PostgreSQL)
resource "aws_db_instance" "analytics" {
  identifier        = "million-song-analytics"
  engine            = "postgres"
  engine_version    = "14.7"
  instance_class    = "db.t3.medium"
  allocated_storage = 100
  
  username = var.db_username
  password = var.db_password
  
  vpc_security_group_ids = [aws_security_group.db.id]
  db_subnet_group_name   = aws_db_subnet_group.main.name
  
  backup_retention_period = 7
  skip_final_snapshot    = false
  
  tags = {
    Name = "Million Song Analytics DB"
  }
}

# ECS for Airflow
resource "aws_ecs_cluster" "airflow" {
  name = "million-song-airflow"
}

# IAM Role for ECS
resource "aws_iam_role" "ecs_task" {
  name = "million-song-ecs-task"
  
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action = "sts:AssumeRole"
      Effect = "Allow"
      Principal = {
        Service = "ecs-tasks.amazonaws.com"
      }
    }]
  })
}
```

#### Using AWS CDK (Python)

```python
# app.py
from aws_cdk import (
    Stack,
    aws_s3 as s3,
    aws_ecs as ecs,
    aws_ec2 as ec2,
)
from constructs import Construct

class MillionSongStack(Stack):
    def __init__(self, scope: Construct, id: str, **kwargs):
        super().__init__(scope, id, **kwargs)
        
        # VPC
        vpc = ec2.Vpc(self, "VPC", max_azs=2)
        
        # S3 Buckets
        raw_bucket = s3.Bucket(
            self, "RawBucket",
            bucket_name="million-song-raw",
            versioned=True
        )
        
        staging_bucket = s3.Bucket(
            self, "StagingBucket",
            bucket_name="million-song-staging"
        )
        
        # ECS Cluster for Airflow
        cluster = ecs.Cluster(
            self, "AirflowCluster",
            vpc=vpc,
            cluster_name="million-song-airflow"
        )
```

### 2. Google Cloud Platform

#### Using Terraform

```hcl
# main.tf
provider "google" {
  project = var.project_id
  region  = "us-central1"
}

# GCS Buckets
resource "google_storage_bucket" "raw" {
  name     = "${var.project_id}-million-song-raw"
  location = "US"
  
  lifecycle_rule {
    condition {
      age = 90
    }
    action {
      type = "Delete"
    }
  }
}

# Cloud Composer (Managed Airflow)
resource "google_composer_environment" "airflow" {
  name   = "million-song-airflow"
  region = "us-central1"
  
  config {
    software_config {
      airflow_config_overrides = {
        core-dags_are_paused_at_creation = "True"
      }
      
      pypi_packages = {
        pandas    = ">=2.0.0"
        duckdb    = ">=0.8.0"
        pyarrow   = ">=12.0.0"
      }
    }
    
    node_config {
      network    = google_compute_network.composer.id
      subnetwork = google_compute_subnetwork.composer.id
    }
  }
}

# BigQuery as alternative to DuckDB
resource "google_bigquery_dataset" "analytics" {
  dataset_id = "million_song"
  location   = "US"
  
  labels = {
    env = var.environment
  }
}
```

### 3. Azure Deployment

#### Using Terraform

```hcl
# main.tf
provider "azurerm" {
  features {}
}

# Resource Group
resource "azurerm_resource_group" "main" {
  name     = "million-song-rg"
  location = "East US"
}

# Storage Account (Blob Storage)
resource "azurerm_storage_account" "data" {
  name                     = "millionsongdata"
  resource_group_name      = azurerm_resource_group.main.name
  location                 = azurerm_resource_group.main.location
  account_tier             = "Standard"
  account_replication_type = "LRS"
}

# Data Factory for orchestration
resource "azurerm_data_factory" "main" {
  name                = "million-song-df"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
}

# Container Instances for processing
resource "azurerm_container_group" "airflow" {
  name                = "million-song-airflow"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  os_type             = "Linux"
  
  container {
    name   = "airflow"
    image  = "apache/airflow:2.7.0"
    cpu    = "2"
    memory = "4"
    
    ports {
      port     = 8080
      protocol = "TCP"
    }
  }
}
```

### 4. Kubernetes (Cloud-Agnostic)

#### Helm Chart

```yaml
# values.yaml
replicaCount: 1

image:
  repository: million-song
  tag: latest
  pullPolicy: IfNotPresent

service:
  type: LoadBalancer
  port: 8080

ingress:
  enabled: true
  className: nginx
  hosts:
    - host: million-song.example.com
      paths:
        - path: /
          pathType: Prefix

resources:
  limits:
    cpu: 2000m
    memory: 4Gi
  requests:
    cpu: 1000m
    memory: 2Gi

autoscaling:
  enabled: true
  minReplicas: 1
  maxReplicas: 10
  targetCPUUtilizationPercentage: 80

persistence:
  enabled: true
  storageClass: standard
  accessMode: ReadWriteOnce
  size: 100Gi

minio:
  enabled: true
  mode: standalone
  replicas: 1
  persistence:
    enabled: true
    size: 500Gi
  
airflow:
  enabled: true
  executor: KubernetesExecutor
  webserver:
    replicas: 1
  scheduler:
    replicas: 1
  workers:
    replicas: 3
```

#### Kubernetes Manifests

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: million-song-api
  labels:
    app: million-song
spec:
  replicas: 3
  selector:
    matchLabels:
      app: million-song
  template:
    metadata:
      labels:
        app: million-song
    spec:
      containers:
      - name: api
        image: million-song-api:latest
        ports:
        - containerPort: 8000
        env:
        - name: MINIO_ENDPOINT
          valueFrom:
            secretKeyRef:
              name: million-song-secrets
              key: minio-endpoint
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
        resources:
          limits:
            cpu: "1"
            memory: "2Gi"
          requests:
            cpu: "500m"
            memory: "1Gi"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
---
apiVersion: v1
kind: Service
metadata:
  name: million-song-api
spec:
  selector:
    app: million-song
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

### 5. Docker Compose (Development)

```yaml
# docker-compose.prod.yml
version: '3.8'

services:
  minio:
    image: minio/minio:latest
    command: server /data --console-address ":9001"
    environment:
      MINIO_ROOT_USER: ${MINIO_LOGIN}
      MINIO_ROOT_PASSWORD: ${MINIO_PASSWORD}
    volumes:
      - minio_data:/data
    ports:
      - "9000:9000"
      - "9001:9001"
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 30s
      timeout: 20s
      retries: 3

  postgres:
    image: postgres:14
    environment:
      POSTGRES_USER: airflow
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: airflow
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD", "pg_isready", "-U", "airflow"]
      interval: 5s
      retries: 5

  airflow-webserver:
    image: apache/airflow:2.7.0
    depends_on:
      - postgres
      - minio
    environment:
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql+psycopg2://airflow:${POSTGRES_PASSWORD}@postgres/airflow
      AIRFLOW__CORE__FERNET_KEY: ${FERNET_KEY}
      AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION: 'true'
      AIRFLOW__CORE__LOAD_EXAMPLES: 'false'
      AIRFLOW__API__AUTH_BACKENDS: 'airflow.api.auth.backend.basic_auth'
      MINIO_ENDPOINT: http://minio:9000
      MINIO_LOGIN: ${MINIO_LOGIN}
      MINIO_PASSWORD: ${MINIO_PASSWORD}
    volumes:
      - ./dags:/opt/airflow/dags
      - ./logs:/opt/airflow/logs
      - ./plugins:/opt/airflow/plugins
    ports:
      - "8080:8080"
    command: webserver

  airflow-scheduler:
    image: apache/airflow:2.7.0
    depends_on:
      - postgres
      - minio
    environment:
      AIRFLOW__CORE__EXECUTOR: LocalExecutor
      AIRFLOW__DATABASE__SQL_ALCHEMY_CONN: postgresql+psycopg2://airflow:${POSTGRES_PASSWORD}@postgres/airflow
      AIRFLOW__CORE__FERNET_KEY: ${FERNET_KEY}
      MINIO_ENDPOINT: http://minio:9000
      MINIO_LOGIN: ${MINIO_LOGIN}
      MINIO_PASSWORD: ${MINIO_PASSWORD}
    volumes:
      - ./dags:/opt/airflow/dags
      - ./logs:/opt/airflow/logs
      - ./plugins:/opt/airflow/plugins
    command: scheduler

  api:
    build: .
    depends_on:
      - minio
    environment:
      MINIO_ENDPOINT: http://minio:9000
      MINIO_LOGIN: ${MINIO_LOGIN}
      MINIO_PASSWORD: ${MINIO_PASSWORD}
    ports:
      - "8000:8000"
    command: uvicorn api:app --host 0.0.0.0 --port 8000

volumes:
  minio_data:
  postgres_data:
```

## Cost Optimization

### AWS
- Use S3 Intelligent-Tiering
- Reserved Instances for RDS
- Spot Instances for EMR processing
- Lifecycle policies for old data

### GCP
- Committed use discounts
- Preemptible VMs for processing
- Cloud Storage nearline for archives
- BigQuery flat-rate pricing for heavy usage

### Azure
- Reserved VM Instances
- Spot VMs for processing
- Cool/Archive storage tiers
- Azure Hybrid Benefit

## Monitoring & Alerting

```hcl
# CloudWatch Alarms (AWS)
resource "aws_cloudwatch_metric_alarm" "high_cpu" {
  alarm_name          = "million-song-high-cpu"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "2"
  metric_name         = "CPUUtilization"
  namespace           = "AWS/ECS"
  period              = "120"
  statistic           = "Average"
  threshold           = "80"
  alarm_description   = "This metric monitors ECS CPU utilization"
  alarm_actions       = [aws_sns_topic.alerts.arn]
}
```

## Backup & Disaster Recovery

```bash
# Backup script
#!/bin/bash
DATE=$(date +%Y%m%d)

# Backup DuckDB
aws s3 cp /path/to/million_song.db \
  s3://million-song-backups/db-$DATE.db

# Backup configurations
aws s3 sync /path/to/configs \
  s3://million-song-backups/configs-$DATE/
```

## Security Hardening

- Enable VPC endpoints
- Use private subnets
- Implement WAF rules
- Enable encryption at rest
- Use IAM roles, not keys
- Enable audit logging
- Implement network policies

---

For detailed deployment instructions, refer to the cloud provider documentation.
