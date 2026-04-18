// MongoDB init script — runs on first container start
// Creates default indexes for performance

db = db.getSiblingDB('scaffold_db');

// Menu items indexes
db.menu_items.createIndex({ tenant_id: 1, order: 1 });
db.menu_items.createIndex({ tenant_id: 1, permissions: 1 });

// Schemas indexes
db.schemas.createIndex({ tenant_id: 1, name: 1 }, { unique: true });

// Agents indexes
db.agents.createIndex({ tenant_id: 1, name: 1 });
db.agents.createIndex({ tenant_id: 1, supervisor_id: 1 });

// Documents indexes
db.documents.createIndex({ tenant_id: 1, project_id: 1 });
db.documents.createIndex({ tenant_id: 1, status: 1 });

// Chunks indexes
db.chunks.createIndex({ document_id: 1, index: 1 });
db.chunks.createIndex({ tenant_id: 1, project_id: 1 });

print('MongoDB indexes created successfully.');
