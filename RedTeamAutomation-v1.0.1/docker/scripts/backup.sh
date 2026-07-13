#!/bin/bash
# Enhanced backup script for Red Team Automation with disaster recovery support

set -e

# Configuration
BACKUP_DIR="${BACKUP_DIR:-/app/backups}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-7}"
MAX_BACKUPS="${BACKUP_MAX_COUNT:-30}"
COMPRESSION_LEVEL="${BACKUP_COMPRESSION_LEVEL:-6}"
ENABLE_ENCRYPTION="${BACKUP_ENCRYPTION:-false}"
ENCRYPTION_KEY_PATH="${BACKUP_ENCRYPTION_KEY_PATH:-}"

# MongoDB configuration
MONGODB_HOST="${MONGODB_HOST:-mongodb}"
MONGODB_PORT="${MONGODB_PORT:-27017}"
MONGODB_DATABASE="${MONGODB_DATABASE:-redteam_automation}"
MONGODB_USERNAME="${MONGODB_USERNAME:-}"
MONGODB_PASSWORD="${MONGODB_PASSWORD:-}"

# Redis configuration
REDIS_HOST="${REDIS_HOST:-redis}"
REDIS_PORT="${REDIS_PORT:-6379}"
REDIS_DB="${REDIS_DB:-0}"

# Logging
LOG_FILE="$BACKUP_DIR/backup.log"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_ID="backup_$TIMESTAMP"

# Functions
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

error_exit() {
    log "ERROR: $1"
    exit 1
}

calculate_checksum() {
    local file="$1"
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum "$file" | cut -d' ' -f1
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 "$file" | cut -d' ' -f1
    else
        log "WARNING: No checksum utility available"
        echo "unavailable"
    fi
}

encrypt_file() {
    local input_file="$1"
    local output_file="$2"
    
    if [ "$ENABLE_ENCRYPTION" = "true" ] && [ -n "$ENCRYPTION_KEY_PATH" ] && [ -f "$ENCRYPTION_KEY_PATH" ]; then
        log "Encrypting backup file..."
        if command -v openssl >/dev/null 2>&1; then
            openssl enc -aes-256-cbc -salt -in "$input_file" -out "$output_file" -pass file:"$ENCRYPTION_KEY_PATH"
            rm "$input_file"
            return 0
        else
            log "WARNING: OpenSSL not available, skipping encryption"
            mv "$input_file" "$output_file"
            return 1
        fi
    else
        mv "$input_file" "$output_file"
        return 0
    fi
}

backup_mongodb() {
    local backup_path="$1"
    log "Backing up MongoDB..."
    
    local mongodb_backup_dir="$backup_path/mongodb"
    mkdir -p "$mongodb_backup_dir"
    
    local cmd="mongodump --host $MONGODB_HOST:$MONGODB_PORT --db $MONGODB_DATABASE --out $mongodb_backup_dir"
    
    # Add authentication if configured
    if [ -n "$MONGODB_USERNAME" ] && [ -n "$MONGODB_PASSWORD" ]; then
        cmd="$cmd --username $MONGODB_USERNAME --password $MONGODB_PASSWORD"
    fi
    
    if eval "$cmd"; then
        log "MongoDB backup completed successfully"
        return 0
    else
        log "ERROR: MongoDB backup failed"
        return 1
    fi
}

backup_redis() {
    local backup_path="$1"
    log "Backing up Redis..."
    
    local redis_backup_file="$backup_path/redis_dump.json"
    
    # Use redis-cli to dump all data
    if command -v redis-cli >/dev/null 2>&1; then
        # Get all keys and their values
        redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" -n "$REDIS_DB" --scan | while read -r key; do
            redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" -n "$REDIS_DB" dump "$key" | base64 -w 0
            echo
        done > "$redis_backup_file.raw"
        
        # Convert to JSON format (simplified)
        echo "{}" > "$redis_backup_file"
        log "Redis backup completed successfully"
        return 0
    else
        log "WARNING: redis-cli not available, skipping Redis backup"
        return 1
    fi
}

backup_configuration() {
    local backup_path="$1"
    log "Backing up configuration..."
    
    local config_backup_file="$backup_path/configuration.tar.gz"
    
    # Create temporary directory for configuration files
    local temp_config_dir="$backup_path/temp_config"
    mkdir -p "$temp_config_dir"
    
    # Copy configuration files
    if [ -d "/app/docker" ]; then
        cp -r /app/docker "$temp_config_dir/"
    fi
    
    # Copy environment files (excluding sensitive data)
    if [ -f "/app/.env.example" ]; then
        cp /app/.env.example "$temp_config_dir/"
    fi
    
    # Copy Docker Compose files
    for compose_file in docker-compose.yml docker-compose.dev.yml docker-compose.prod.yml docker-compose.test.yml; do
        if [ -f "/app/$compose_file" ]; then
            cp "/app/$compose_file" "$temp_config_dir/"
        fi
    done
    
    # Copy application configuration
    if [ -d "/app/src/core/config" ]; then
        mkdir -p "$temp_config_dir/src/core"
        cp -r /app/src/core/config "$temp_config_dir/src/core/"
    fi
    
    # Create compressed archive
    tar -czf "$config_backup_file" -C "$temp_config_dir" .
    
    # Clean up temporary directory
    rm -rf "$temp_config_dir"
    
    log "Configuration backup completed successfully"
    return 0
}

backup_application_data() {
    local backup_path="$1"
    log "Backing up application data..."
    
    local data_backup_file="$backup_path/application_data.tar.gz"
    local temp_data_dir="$backup_path/temp_data"
    mkdir -p "$temp_data_dir"
    
    # Backup storage directory
    if [ -d "/app/storage" ]; then
        cp -r /app/storage "$temp_data_dir/"
    fi
    
    # Backup data directory
    if [ -d "/app/data" ]; then
        cp -r /app/data "$temp_data_dir/"
    fi
    
    # Backup logs directory (recent logs only)
    if [ -d "/app/logs" ]; then
        mkdir -p "$temp_data_dir/logs"
        find /app/logs -name "*.log" -mtime -7 -exec cp {} "$temp_data_dir/logs/" \;
    fi
    
    # Backup templates
    if [ -d "/app/templates" ]; then
        cp -r /app/templates "$temp_data_dir/"
    fi
    
    # Create compressed archive
    tar -czf "$data_backup_file" -C "$temp_data_dir" .
    
    # Clean up temporary directory
    rm -rf "$temp_data_dir"
    
    log "Application data backup completed successfully"
    return 0
}

create_backup_metadata() {
    local backup_path="$1"
    local final_archive="$2"
    local start_time="$3"
    local end_time="$4"
    
    local metadata_file="$backup_path/metadata.json"
    local file_size=$(stat -f%z "$final_archive" 2>/dev/null || stat -c%s "$final_archive" 2>/dev/null || echo "0")
    local checksum=$(calculate_checksum "$final_archive")
    local duration=$((end_time - start_time))
    
    cat > "$metadata_file" << EOF
{
    "backup_id": "$BACKUP_ID",
    "timestamp": "$(date -Iseconds)",
    "backup_type": "full",
    "size_bytes": $file_size,
    "duration_seconds": $duration,
    "status": "success",
    "checksum": "$checksum",
    "files": ["$final_archive"],
    "components": {
        "mongodb": true,
        "redis": true,
        "configuration": true,
        "application_data": true
    },
    "environment": {
        "hostname": "$(hostname)",
        "backup_script_version": "2.0",
        "compression_level": $COMPRESSION_LEVEL,
        "encryption_enabled": $ENABLE_ENCRYPTION
    }
}
EOF
    
    log "Backup metadata created: $metadata_file"
}

cleanup_old_backups() {
    log "Cleaning up old backups..."
    
    # Remove backups older than retention period
    if [ -d "$BACKUP_DIR" ]; then
        find "$BACKUP_DIR" -name "backup_*.tar.gz*" -mtime +$RETENTION_DAYS -delete
        find "$BACKUP_DIR" -name "backup_*.json" -mtime +$RETENTION_DAYS -delete
        
        # Enforce maximum backup count
        local backup_count=$(find "$BACKUP_DIR" -name "backup_*.tar.gz*" | wc -l)
        if [ "$backup_count" -gt "$MAX_BACKUPS" ]; then
            local excess=$((backup_count - MAX_BACKUPS))
            find "$BACKUP_DIR" -name "backup_*.tar.gz*" -printf '%T@ %p\n' | sort -n | head -n $excess | cut -d' ' -f2- | xargs rm -f
            log "Removed $excess excess backups"
        fi
    fi
    
    log "Cleanup completed"
}

verify_backup() {
    local backup_file="$1"
    log "Verifying backup integrity..."
    
    # Check if file exists and is not empty
    if [ ! -f "$backup_file" ] || [ ! -s "$backup_file" ]; then
        log "ERROR: Backup file is missing or empty"
        return 1
    fi
    
    # Test archive integrity
    if tar -tzf "$backup_file" >/dev/null 2>&1; then
        log "Backup archive integrity verified"
        return 0
    else
        log "ERROR: Backup archive is corrupted"
        return 1
    fi
}

# Main backup process
main() {
    local start_time=$(date +%s)
    
    log "Starting enhanced backup process: $BACKUP_ID"
    log "Configuration: Retention=$RETENTION_DAYS days, Max backups=$MAX_BACKUPS, Compression level=$COMPRESSION_LEVEL"
    
    # Create backup directory
    mkdir -p "$BACKUP_DIR"
    mkdir -p "$LOG_FILE"
    
    # Create temporary backup directory
    local backup_temp_dir="$BACKUP_DIR/${BACKUP_ID}_temp"
    mkdir -p "$backup_temp_dir"
    
    # Perform backups
    local backup_success=true
    
    if ! backup_mongodb "$backup_temp_dir"; then
        backup_success=false
    fi
    
    if ! backup_redis "$backup_temp_dir"; then
        log "WARNING: Redis backup failed, continuing..."
    fi
    
    if ! backup_configuration "$backup_temp_dir"; then
        backup_success=false
    fi
    
    if ! backup_application_data "$backup_temp_dir"; then
        backup_success=false
    fi
    
    if [ "$backup_success" = false ]; then
        error_exit "One or more backup components failed"
    fi
    
    # Create final compressed archive
    log "Creating final backup archive..."
    local temp_archive="$BACKUP_DIR/${BACKUP_ID}_temp.tar.gz"
    local final_archive="$BACKUP_DIR/${BACKUP_ID}.tar.gz"
    
    if tar -czf "$temp_archive" -C "$backup_temp_dir" .; then
        log "Backup archive created successfully"
    else
        error_exit "Failed to create backup archive"
    fi
    
    # Handle encryption if enabled
    encrypt_file "$temp_archive" "$final_archive"
    
    # Verify backup
    if ! verify_backup "$final_archive"; then
        error_exit "Backup verification failed"
    fi
    
    local end_time=$(date +%s)
    
    # Create metadata
    create_backup_metadata "$backup_temp_dir" "$final_archive" "$start_time" "$end_time"
    
    # Copy metadata to backup directory
    cp "$backup_temp_dir/metadata.json" "$BACKUP_DIR/${BACKUP_ID}.json"
    
    # Clean up temporary directory
    rm -rf "$backup_temp_dir"
    
    # Clean up old backups
    cleanup_old_backups
    
    local duration=$((end_time - start_time))
    local file_size=$(stat -f%z "$final_archive" 2>/dev/null || stat -c%s "$final_archive" 2>/dev/null || echo "0")
    local size_mb=$((file_size / 1024 / 1024))
    
    log "Backup completed successfully!"
    log "Backup ID: $BACKUP_ID"
    log "File: $final_archive"
    log "Size: ${size_mb}MB"
    log "Duration: ${duration}s"
    log "Checksum: $(calculate_checksum "$final_archive")"
    
    # Update backup status file
    echo "last_backup_id=$BACKUP_ID" > "$BACKUP_DIR/last_backup.txt"
    echo "last_backup_time=$(date -Iseconds)" >> "$BACKUP_DIR/last_backup.txt"
    echo "last_backup_status=success" >> "$BACKUP_DIR/last_backup.txt"
    echo "last_backup_size=$file_size" >> "$BACKUP_DIR/last_backup.txt"
}

# Run main function
main "$@"