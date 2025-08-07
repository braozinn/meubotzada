import json
import os
import shutil
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class DataManager:
    """Manages data persistence and operations"""
    
    def __init__(self, data_file='data.json', backup_dir='data/backups'):
        self.data_file = data_file
        self.backup_dir = backup_dir
        os.makedirs(backup_dir, exist_ok=True)
        self._ensure_data_file()
    
    def _ensure_data_file(self):
        """Ensure data file exists with default structure"""
        if not os.path.exists(self.data_file):
            default_data = {
                "taxa": 10,
                "saldos": {},
                "transactions": [],
                "stats": {
                    "total_loots": 0,
                    "total_value": 0,
                    "total_participants": 0,
                    "last_reset": None
                },
                "settings": {
                    "auto_backup": True,
                    "max_transaction_history": 1000
                }
            }
            self.save_data(default_data)
    
    def load_data(self):
        """Load data from JSON file"""
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Ensure all required fields exist
            if 'transactions' not in data:
                data['transactions'] = []
            if 'stats' not in data:
                data['stats'] = {
                    "total_loots": 0,
                    "total_value": 0,
                    "total_participants": 0,
                    "last_reset": None
                }
            if 'settings' not in data:
                data['settings'] = {
                    "auto_backup": True,
                    "max_transaction_history": 1000
                }
            
            return data
        except FileNotFoundError:
            logger.error(f"Data file {self.data_file} not found")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding JSON: {e}")
            raise
    
    def save_data(self, data):
        """Save data to JSON file"""
        try:
            # Create backup if auto_backup is enabled
            if data.get('settings', {}).get('auto_backup', True):
                self._create_backup()
            
            # Limit transaction history
            max_transactions = data.get('settings', {}).get('max_transaction_history', 1000)
            if len(data.get('transactions', [])) > max_transactions:
                data['transactions'] = data['transactions'][-max_transactions:]
            
            with open(self.data_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            
            logger.info("Data saved successfully")
        except Exception as e:
            logger.error(f"Error saving data: {e}")
            raise
    
    def add_transaction(self, transaction_type, user_id, amount, description=""):
        """Add a transaction to the history"""
        data = self.load_data()
        
        transaction = {
            "id": len(data['transactions']) + 1,
            "type": transaction_type,
            "user_id": str(user_id),
            "amount": amount,
            "description": description,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        data['transactions'].append(transaction)
        self.save_data(data)
        
        logger.info(f"Transaction added: {transaction}")
        return transaction
    
    def update_stats(self, loot_value=0, participants=0):
        """Update guild statistics"""
        data = self.load_data()
        
        if loot_value > 0:
            data['stats']['total_loots'] += 1
            data['stats']['total_value'] += loot_value
        
        if participants > 0:
            data['stats']['total_participants'] += participants
        
        self.save_data(data)
    
    def _create_backup(self):
        """Create a backup of the current data file"""
        try:
            if os.path.exists(self.data_file):
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_path = os.path.join(self.backup_dir, f"data_backup_{timestamp}.json")
                shutil.copy2(self.data_file, backup_path)
                
                # Keep only last 10 backups
                backups = sorted([f for f in os.listdir(self.backup_dir) if f.startswith('data_backup_')])
                while len(backups) > 10:
                    oldest = backups.pop(0)
                    os.remove(os.path.join(self.backup_dir, oldest))
                
                logger.info(f"Backup created: {backup_path}")
        except Exception as e:
            logger.error(f"Error creating backup: {e}")
    
    def restore_backup(self, backup_filename):
        """Restore data from a backup file"""
        backup_path = os.path.join(self.backup_dir, backup_filename)
        
        if not os.path.exists(backup_path):
            raise FileNotFoundError(f"Backup file not found: {backup_filename}")
        
        try:
            # Validate backup file
            with open(backup_path, 'r', encoding='utf-8') as f:
                backup_data = json.load(f)
            
            # Create backup of current data before restore
            self._create_backup()
            
            # Restore the backup
            shutil.copy2(backup_path, self.data_file)
            
            logger.info(f"Data restored from backup: {backup_filename}")
            return True
        except Exception as e:
            logger.error(f"Error restoring backup: {e}")
            raise
    
    def list_backups(self):
        """List available backup files"""
        try:
            backups = [f for f in os.listdir(self.backup_dir) if f.startswith('data_backup_')]
            backups.sort(reverse=True)  # Most recent first
            return backups
        except Exception as e:
            logger.error(f"Error listing backups: {e}")
            return []
