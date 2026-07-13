// MongoDB initialization script
db = db.getSiblingDB('redteam_automation');

// Create application user
db.createUser({
  user: 'redteam_user',
  pwd: 'redteam_password_change_in_production',
  roles: [
    {
      role: 'readWrite',
      db: 'redteam_automation'
    }
  ]
});

// Create indexes for better performance
db.exercises.createIndex({ "created_at": -1 });
db.exercises.createIndex({ "status": 1 });
db.exercises.createIndex({ "target_config.domain": 1 });

db.findings.createIndex({ "exercise_id": 1 });
db.findings.createIndex({ "severity": 1 });
db.findings.createIndex({ "created_at": -1 });

db.audit_logs.createIndex({ "timestamp": -1 });
db.audit_logs.createIndex({ "exercise_id": 1 });
db.audit_logs.createIndex({ "user_id": 1 });

print('Database initialization completed successfully');