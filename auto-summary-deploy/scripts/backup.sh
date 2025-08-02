#!/bin/bash

set -e

# Configuration
BACKUP_DIR="./backups"
DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_NAME="research_ai_backup_$DATE"
COMPOSE_FILE="docker-compose.yml"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

backup_data() {
    print_status "🗄️  Starting backup process..."
    
    # Create backup directory
    mkdir -p "$BACKUP_DIR/$BACKUP_NAME"
    
    # Backup configuration files
    print_status "Backing up configuration files..."
    cp -r *.yml *.yaml *.env requirements.txt "$BACKUP_DIR/$BACKUP_NAME/" 2>/dev/null || true
    cp -r scripts/ "$BACKUP_DIR/$BACKUP_NAME/" 2>/dev/null || true
    cp -r backend/ "$BACKUP_DIR/$BACKUP_NAME/" 2>/dev/null || true
    
    # Backup Docker volumes
    print_status "Backing up Docker volumes..."
    
    # Redis data
    if docker volume inspect redis_data >/dev/null 2>&1; then
        print_status "Backing up Redis data..."
        docker run --rm -v redis_data:/source -v "$PWD/$BACKUP_DIR/$BACKUP_NAME":/backup alpine \
            tar czf /backup/redis_data.tar.gz -C /source .
    fi
    
    # Models cache (if exists)
    if docker volume inspect models >/dev/null 2>&1; then
        print_status "Backing up model cache..."
        docker run --rm -v models:/source -v "$PWD/$BACKUP_DIR/$BACKUP_NAME":/backup alpine \
            tar czf /backup/models.tar.gz -C /source .
    fi
    
    # Logs
    if [ -d "./logs" ]; then
        print_status "Backing up logs..."
        tar czf "$BACKUP_DIR/$BACKUP_NAME/logs.tar.gz" logs/
    fi
    
    # Create backup metadata
    cat > "$BACKUP_DIR/$BACKUP_NAME/backup_info.json" << EOF
{
    "backup_date": "$(date -Iseconds)",
    "backup_name": "$BACKUP_NAME",
    "services_backed_up": [
        "research-ai-backend",
        "vllm-qwen-service", 
        "research-ai-redis"
    ],
    "docker_compose_version": "$(docker-compose version --short)",
    "docker_version": "$(docker version --format '{{.Client.Version}}')"
}
EOF
    
    # Create archive
    print_status "Creating backup archive..."
    cd "$BACKUP_DIR"
    tar czf "${BACKUP_NAME}.tar.gz" "$BACKUP_NAME"
    rm -rf "$BACKUP_NAME"
    cd ..
    
    print_success "✅ Backup completed: $BACKUP_DIR/${BACKUP_NAME}.tar.gz"
    
    # Cleanup old backups (keep last 5)
    print_status "Cleaning up old backups..."
    cd "$BACKUP_DIR"
    ls -t research_ai_backup_*.tar.gz | tail -n +6 | xargs rm -f 2>/dev/null || true
    cd ..
    
    print_status "📦 Available backups:"
    ls -lah "$BACKUP_DIR"/research_ai_backup_*.tar.gz 2>/dev/null || print_warning "No backup files found"
}

restore_data() {
    local backup_file="$1"
    
    if [ -z "$backup_file" ]; then
        print_error "Please specify backup file to restore"
        print_status "Available backups:"
        ls -lah "$BACKUP_DIR"/research_ai_backup_*.tar.gz 2>/dev/null || print_warning "No backup files found"
        exit 1
    fi
    
    if [ ! -f "$backup_file" ]; then
        print_error "Backup file not found: $backup_file"
        exit 1
    fi
    
    print_status "🔄 Starting restore process from: $backup_file"
    
    # Stop services
    print_status "Stopping services..."
    docker-compose down --remove-orphans || true
    
    # Extract backup
    print_status "Extracting backup..."
    TEMP_DIR=$(mktemp -d)
    tar xzf "$backup_file" -C "$TEMP_DIR"
    EXTRACTED_DIR="$TEMP_DIR/$(basename "$backup_file" .tar.gz)"
    
    # Restore configuration files
    print_status "Restoring configuration files..."
    cp -r "$EXTRACTED_DIR"/*.yml "$EXTRACTED_DIR"/*.yaml "$EXTRACTED_DIR"/*.env . 2>/dev/null || true
    cp -r "$EXTRACTED_DIR"/requirements.txt . 2>/dev/null || true
    cp -r "$EXTRACTED_DIR"/scripts/ . 2>/dev/null || true
    cp -r "$EXTRACTED_DIR"/backend/ . 2>/dev/null || true
    
    # Restore volumes
    if [ -f "$EXTRACTED_DIR/redis_data.tar.gz" ]; then
        print_status "Restoring Redis data..."
        docker volume create redis_data 2>/dev/null || true
        docker run --rm -v redis_data:/target -v "$EXTRACTED_DIR":/backup alpine \
            tar xzf /backup/redis_data.tar.gz -C /target
    fi
    
    if [ -f "$EXTRACTED_DIR/models.tar.gz" ]; then
        print_status "Restoring model cache..."
        docker volume create models 2>/dev/null || true
        docker run --rm -v models:/target -v "$EXTRACTED_DIR":/backup alpine \
            tar xzf /backup/models.tar.gz -C /target
    fi
    
    if [ -f "$EXTRACTED_DIR/logs.tar.gz" ]; then
        print_status "Restoring logs..."
        tar xzf "$EXTRACTED_DIR/logs.tar.gz"
    fi
    
    # Cleanup
    rm -rf "$TEMP_DIR"
    
    print_success "✅ Restore completed!"
    print_status "You can now start the services with: ./scripts/deploy.sh"
}

list_backups() {
    print_status "📋 Available backups:"
    
    if [ -d "$BACKUP_DIR" ]; then
        for backup in "$BACKUP_DIR"/research_ai_backup_*.tar.gz; do
            if [ -f "$backup" ]; then
                size=$(du -h "$backup" | cut -f1)
                date=$(basename "$backup" .tar.gz | sed 's/research_ai_backup_//' | sed 's/_/ /')
                echo "   📦 $(basename "$backup") (${size}) - $date"
            fi
        done
    else
        print_warning "No backup directory found"
    fi
}

show_help() {
    echo "Research AI Backup & Restore Tool"
    echo ""
    echo "Usage: $0 [command] [options]"
    echo ""
    echo "Commands:"
    echo "  backup                    Create a new backup"
    echo "  restore <backup_file>     Restore from backup file"
    echo "  list                      List available backups"
    echo "  help                      Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 backup"
    echo "  $0 restore ./backups/research_ai_backup_20241203_143022.tar.gz"
    echo "  $0 list"
}

# Main script logic
case "${1:-backup}" in
    "backup")
        backup_data
        ;;
    "restore")
        restore_data "$2"
        ;;
    "list")
        list_backups
        ;;
    "help"|"-h"|"--help")
        show_help
        ;;
    *)
        print_error "Unknown command: $1"
        show_help
        exit 1
        ;;
esac
