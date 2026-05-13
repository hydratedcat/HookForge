-- HookForge Database Schema
-- Events table tracks every async GenAI task through its full lifecycle

CREATE TABLE events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    text_input TEXT NOT NULL,
    webhook_url TEXT NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    -- status values: PENDING, PROCESSING, SUCCESS, FAILED
    result JSONB,                    -- LLM extracted output stored here
    retry_count INT NOT NULL DEFAULT 0,
    last_error TEXT,                 -- stores error message if failed
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Index for fast status-based lookups (worker polls, ops queries)
CREATE INDEX idx_events_status ON events(status);

-- Index for time-range queries and audit log ordering
CREATE INDEX idx_events_created_at ON events(created_at);
