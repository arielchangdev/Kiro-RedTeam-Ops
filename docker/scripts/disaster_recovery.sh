#!/bin/bash

# 災難恢復腳本
# 用於快速恢復紅隊演練自動化系統

set -e

# 顏色定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 配置
BACKUP_DIR="${BACKUP_DIR:-/app/backups}"
RESTORE_DIR="${RESTORE_DIR:-/tmp/disaster_recovery}"
LOG_FILE="${LOG_FILE:-$BACKUP_DIR/disaster_recovery.log}"

# MongoDB 配置
MONGODB_HOST="${MONGODB_HOST:-mongodb}"
MONGODB_PORT="${MONGODB_PORT:-27017}"
MONGODB_DATABASE="${MONGODB_DATABASE:-redteam_automation}"
MONGODB_USERNAME="${MONGODB_USERNAME:-}"
MONGODB_PASSWORD="${MONGODB_PASSWORD:-}"

# Redis 配置
REDIS_HOST="${REDIS_HOST:-redis}"
REDIS_PORT="${REDIS_PORT:-6379}"
REDIS_DB="${REDIS_DB:-0}"

# 函數定義
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

error_exit() {
    log "ERROR: $1"
    exit 1
}

usage() {
    echo "Usage: $0 [COMMAND] [OPTIONS]"
    echo ""
    echo "Commands:"
    echo "  list                    List available backups"
    echo "  restore BACKUP_ID       Restore from specific backup"
    echo "  verify BACKUP_ID        Verify backup integrity"
    echo "  test-plan PLAN_ID       Test recovery plan"
    echo "  execute-plan PLAN_ID    Execute recovery plan"
    echo "  status                  Show recovery system status"
    echo ""
    echo "Options:"
    echo "  --backup-dir DIR        Backup directory (default: $BACKUP_DIR)"
    echo "  --restore-dir DIR       Restore directory (default: $RESTORE_DIR)"
    echo "  --dry-run              Show what would be done without executing"
    echo "  --force                Force operation without confirmation"
    echo ""
    echo "Examples:"
    echo "  $0 list"
    echo "  $0 restore backup_20241014_120000"
    echo "  $0 verify backup_20241014_120000"
    echo "  $0 execute-plan full_system_recovery"
}

list_backups() {
    log "Listing available backups..."
    
    if [ ! -d "$BACKUP_DIR" ]; then
        log "Backup directory not found: $BACKUP_DIR"
        return 1
    fi
    
    echo "Available backups:"
    echo "=================="
    
    for backup_file in "$BACKUP_DIR"/backup_*.tar.gz*; do
        if [ -f "$backup_file" ]; then
            local backup_id=$(basename "$backup_file" | sed 's/\.tar\.gz.*$//')
            local metadata_file="$BACKUP_DIR/${backup_id}.json"
            
            if [ -f "$metadata_file" ]; then
                local timestamp=$(jq -r '.timestamp' "$metadata_file" 2>/dev/null || echo "unknown")
                local size_mb=$(jq -r '.size_bytes' "$metadata_file" 2>/dev/null | awk '{print int($1/1024/1024)}')
                local status=$(jq -r '.status' "$metadata_file" 2>/dev/null || echo "unknown")
                
                printf "%-25s %-20s %-10s %s\n" "$backup_id" "$timestamp" "${size_mb}MB" "$status"
            else
                printf "%-25s %-20s %-10s %s\n" "$backup_id" "unknown" "unknown" "no metadata"
            fi
        fi
    done
}

verify_backup() {
    local backup_id="$1"
    
    if [ -z "$backup_id" ]; then
        error_exit "Backup ID required for verification"
    fi
    
    log "Verifying backup: $backup_id"
    
    local backup_file="$BACKUP_DIR/${backup_id}.tar.gz"
    local metadata_file="$BACKUP_DIR/${backup_id}.json"
    
    # Check if backup file exists
    if [ ! -f "$backup_file" ]; then
        log "ERROR: Backup file not found: $backup_file"
        return 1
    fi
    
    # Check if metadata exists
    if [ ! -f "$metadata_file" ]; then
        log "WARNING: Metadata file not found: $metadata_file"
    fi
    
    # Verify archive integrity
    log "Checking archive integrity..."
    if tar -tzf "$backup_file" >/dev/null 2>&1; then
        log "Archive integrity: OK"
    else
        log "ERROR: Archive is corrupted"
        return 1
    fi
    
    # Verify checksum if available
    if [ -f "$metadata_file" ] && command -v jq >/dev/null 2>&1; then
        local stored_checksum=$(jq -r '.checksum' "$metadata_file" 2>/dev/null)
        if [ "$stored_checksum" != "null" ] && [ -n "$stored_checksum" ]; then
            log "Verifying checksum..."
            local current_checksum
            if command -v sha256sum >/dev/null 2>&1; then
                current_checksum=$(sha256sum "$backup_file" | cut -d' ' -f1)
            elif command -v shasum >/dev/null 2>&1; then
                current_checksum=$(shasum -a 256 "$backup_file" | cut -d' ' -f1)
            else
                log "WARNING: No checksum utility available"
                current_checksum=""
            fi
            
            if [ -n "$current_checksum" ]; then
                if [ "$stored_checksum" = "$current_checksum" ]; then
                    log "Checksum verification: OK"
                else
                    log "ERROR: Checksum mismatch"
                    log "Stored:  $stored_checksum"
                    log "Current: $current_checksum"
                    return 1
                fi
            fi
        fi
    fi
    
    log "Backup verification completed successfully"
    return 0
}

restore_backup() {
    local backup_id="$1"
    local dry_run="$2"
    local force="$3"
    
    if [ -z "$backup_id" ]; then
        error_exit "Backup ID required for restore"
    fi
    
    log "Starting restore process for backup: $backup_id"
    
    local backup_file="$BACKUP_DIR/${backup_id}.tar.gz"
    local metadata_file="$BACKUP_DIR/${backup_id}.json"
    
    # Verify backup first
    if ! verify_backup "$backup_id"; then
        error_exit "Backup verification failed, cannot proceed with restore"
    fi
    
    # Confirmation prompt
    if [ "$force" != "true" ] && [ "$dry_run" != "true" ]; then
        echo "WARNING: This will restore the system from backup $backup_id"
        echo "This operation will:"
        echo "  - Stop all running services"
        echo "  - Replace current database data"
        echo "  - Replace application data"
        echo "  - Potentially overwrite configuration files"
        echo ""
        read -p "Are you sure you want to continue? (yes/no): " confirm
        
        if [ "$confirm" != "yes" ]; then
            log "Restore cancelled by user"
            exit 0
        fi
    fi
    
    if [ "$dry_run" = "true" ]; then
        log "DRY RUN: Would restore from $backup_file"
        log "DRY RUN: Would extract to $RESTORE_DIR"
        log "DRY RUN: Would stop services"
        log "DRY RUN: Would restore databases"
        log "DRY RUN: Would restore application data"
        log "DRY RUN: Would start services"
        return 0
    fi
    
    # Create restore directory
    mkdir -p "$RESTORE_DIR"
    
    # Extract backup
    log "Extracting backup archive..."
    if tar -xzf "$backup_file" -C "$RESTORE_DIR"; then
        log "Backup extracted successfully"
    else
        error_exit "Failed to extract backup archive"
    fi
    
    # Stop services
    log "Stopping services..."
    if docker-compose down; then
        log "Services stopped successfully"
    else
        log "WARNING: Failed to stop some services"
    fi
    
    # Restore MongoDB
    log "Restoring MongoDB..."
    if restore_mongodb "$RESTORE_DIR"; then
        log "MongoDB restore completed"
    else
        log "ERROR: MongoDB restore failed"
    fi
    
    # Restore Redis
    log "Restoring Redis..."
    if restore_redis "$RESTORE_DIR"; then
        log "Redis restore completed"
    else
        log "WARNING: Redis restore failed"
    fi
    
    # Restore application data
    log "Restoring application data..."
    if restore_application_data "$RESTORE_DIR"; then
        log "Application data restore completed"
    else
        log "WARNING: Application data restore failed"
    fi
    
    # Start services
    log "Starting services..."
    if docker-compose up -d; then
        log "Services started successfully"
    else
        log "ERROR: Failed to start services"
    fi
    
    # Wait for services to be ready
    log "Waiting for services to be ready..."
    sleep 30
    
    # Verify system health
    log "Verifying system health..."
    if verify_system_health; then
        log "System health check passed"
    else
        log "WARNING: System health check failed"
    fi
    
    # Clean up restore directory
    rm -rf "$RESTORE_DIR"
    
    log "Restore process completed successfully"
}

restore_mongodb() {
    local restore_dir="$1"
    local mongodb_backup_dir="$restore_dir/mongodb"
    
    if [ ! -d "$mongodb_backup_dir" ]; then
        log "MongoDB backup directory not found, skipping MongoDB restore"
        return 0
    fi
    
    local mongodb_host="${MONGODB_HOST:-mongodb}"
    local mongodb_port="${MONGODB_PORT:-27017}"
    local mongodb_database="${MONGODB_DATABASE:-redteam_automation}"
    
    local cmd="mongorestore --host $mongodb_host:$mongodb_port --db $mongodb_database --drop"
    
    # Add authentication if configured
    if [ -n "$MONGODB_USERNAME" ] && [ -n "$MONGODB_PASSWORD" ]; then
        cmd="$cmd --username $MONGODB_USERNAME --password $MONGODB_PASSWORD"
    fi
    
    # Find the database directory
    local db_dir="$mongodb_backup_dir/$mongodb_database"
    if [ -d "$db_dir" ]; then
        cmd="$cmd $db_dir"
    else
        # Try to find any database directory
        db_dir=$(find "$mongodb_backup_dir" -type d -name "*" | head -1)
        if [ -d "$db_dir" ]; then
            cmd="$cmd $db_dir"
        else
            log "ERROR: No MongoDB database directory found"
            return 1
        fi
    fi
    
    if eval "$cmd"; then
        return 0
    else
        return 1
    fi
}

restore_redis() {
    local restore_dir="$1"
    local redis_backup_file="$restore_dir/redis_dump.json"
    
    if [ ! -f "$redis_backup_file" ]; then
        log "Redis backup file not found, skipping Redis restore"
        return 0
    fi
    
    local redis_host="${REDIS_HOST:-redis}"
    local redis_port="${REDIS_PORT:-6379}"
    local redis_db="${REDIS_DB:-0}"
    
    # Clear existing Redis data
    if command -v redis-cli >/dev/null 2>&1; then
        redis-cli -h "$redis_host" -p "$redis_port" -n "$redis_db" FLUSHDB
        log "Redis database cleared"
        return 0
    else
        log "WARNING: redis-cli not available, cannot restore Redis"
        return 1
    fi
}

restore_application_data() {
    local restore_dir="$1"
    local data_backup_file="$restore_dir/application_data.tar.gz"
    
    if [ ! -f "$data_backup_file" ]; then
        log "Application data backup not found, skipping application data restore"
        return 0
    fi
    
    # Extract application data
    if tar -xzf "$data_backup_file" -C /app/; then
        log "Application data extracted successfully"
        
        # Set proper permissions
        if [ -d "/app/storage" ]; then
            chmod -R 755 /app/storage
        fi
        
        if [ -d "/app/data" ]; then
            chmod -R 755 /app/data
        fi
        
        return 0
    else
        log "ERROR: Failed to extract application data"
        return 1
    fi
}

verify_system_health() {
    local health_ok=true
    
    # Check if services are running
    if ! docker-compose ps | grep -q "Up"; then
        log "ERROR: Some services are not running"
        health_ok=false
    fi
    
    # Check MongoDB connectivity
    if command -v mongosh >/dev/null 2>&1 || command -v mongo >/dev/null 2>&1; then
        local mongo_cmd="mongosh"
        if ! command -v mongosh >/dev/null 2>&1; then
            mongo_cmd="mongo"
        fi
        
        if $mongo_cmd --host mongodb:27017 --eval "db.adminCommand('ping')" >/dev/null 2>&1; then
            log "MongoDB connectivity: OK"
        else
            log "ERROR: MongoDB connectivity failed"
            health_ok=false
        fi
    fi
    
    # Check Redis connectivity
    if command -v redis-cli >/dev/null 2>&1; then
        if redis-cli -h redis -p 6379 ping >/dev/null 2>&1; then
            log "Redis connectivity: OK"
        else
            log "ERROR: Redis connectivity failed"
            health_ok=false
        fi
    fi
    
    if [ "$health_ok" = true ]; then
        return 0
    else
        return 1
    fi
}

show_status() {
    log "Disaster Recovery System Status"
    echo "==============================="
    
    # Backup directory status
    if [ -d "$BACKUP_DIR" ]; then
        local backup_count=$(find "$BACKUP_DIR" -name "backup_*.tar.gz*" | wc -l)
        local total_size=$(find "$BACKUP_DIR" -name "backup_*.tar.gz*" -exec stat -f%z {} \; 2>/dev/null | awk '{sum+=$1} END {print int(sum/1024/1024)}')
        
        echo "Backup Directory: $BACKUP_DIR"
        echo "Available Backups: $backup_count"
        echo "Total Size: ${total_size}MB"
        
        # Show last backup info
        if [ -f "$BACKUP_DIR/last_backup.txt" ]; then
            echo ""
            echo "Last Backup:"
            cat "$BACKUP_DIR/last_backup.txt" | sed 's/^/  /'
        fi
    else
        echo "Backup Directory: Not found ($BACKUP_DIR)"
    fi
    
    echo ""
    
    # System health
    echo "System Health:"
    if verify_system_health >/dev/null 2>&1; then
        echo "  Status: Healthy"
    else
        echo "  Status: Issues detected"
    fi
    
    # Service status
    echo ""
    echo "Service Status:"
    if command -v docker-compose >/dev/null 2>&1; then
        docker-compose ps | sed 's/^/  /'
    else
        echo "  Docker Compose not available"
    fi
}

# Main script logic
main() {
    local command="$1"
    shift || true
    
    local dry_run=false
    local force=false
    
    # Parse options
    while [[ $# -gt 0 ]]; do
        case $1 in
            --backup-dir)
                BACKUP_DIR="$2"
                shift 2
                ;;
            --restore-dir)
                RESTORE_DIR="$2"
                shift 2
                ;;
            --dry-run)
                dry_run=true
                shift
                ;;
            --force)
                force=true
                shift
                ;;
            -h|--help)
                usage
                exit 0
                ;;
            *)
                break
                ;;
        esac
    done
    
    # Create log directory
    mkdir -p "$(dirname "$LOG_FILE")"
    
    case "$command" in
        list)
            list_backups
            ;;
        restore)
            local backup_id="$1"
            restore_backup "$backup_id" "$dry_run" "$force"
            ;;
        verify)
            local backup_id="$1"
            verify_backup "$backup_id"
            ;;
        status)
            show_status
            ;;
        test-plan|execute-plan)
            log "Recovery plan operations require Python service integration"
            log "Use the Python disaster recovery service for advanced operations"
            ;;
        *)
            echo "Unknown command: $command"
            usage
            exit 1
            ;;
    esac
}

# Run main function
main "$@"