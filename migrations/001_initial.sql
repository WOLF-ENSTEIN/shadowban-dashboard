-- Shiori Tamano Shadowban Dashboard Schema
-- PostgreSQL Migration 001

CREATE TABLE IF NOT EXISTS competitors (
  id SERIAL PRIMARY KEY,
  number INTEGER UNIQUE,
  name VARCHAR(255) NOT NULL,
  house_classification VARCHAR(100),
  google_stars DECIMAL(2,1),
  baseline_price_jpy INTEGER,
  address TEXT,
  telephone VARCHAR(50),
  has_direct_booking BOOLEAN DEFAULT FALSE,
  primary_website VARCHAR(255),
  primary_ota VARCHAR(100),
  other_channels TEXT[],
  amenities TEXT,
  details TEXT,
  parking VARCHAR(200),
  check_in_time TIME,
  check_out_time TIME,
  sleep_capacity INTEGER,
  bedrooms INTEGER,
  beds INTEGER,
  bathrooms INTEGER,
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS shadowban_list (
  id SERIAL PRIMARY KEY,
  competitor_id INTEGER REFERENCES competitors(id) ON DELETE CASCADE,
  ip_address INET,
  browser_fingerprint VARCHAR(255),
  email VARCHAR(255),
  reason TEXT,
  ban_tier VARCHAR(20) DEFAULT 'AMBER' CHECK (ban_tier IN ('GREEN', 'AMBER', 'RED', 'BLACK')),
  banned_at TIMESTAMP DEFAULT NOW(),
  last_attempt TIMESTAMP,
  attempt_count INTEGER DEFAULT 0,
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ban_events (
  id SERIAL PRIMARY KEY,
  shadowban_id INTEGER REFERENCES shadowban_list(id) ON DELETE CASCADE,
  event_type VARCHAR(50) NOT NULL CHECK (event_type IN ('BAN_CREATED', 'ACCESS_ATTEMPT', 'OTA_INTERCEPT', 'BAN_REMOVED', 'TIER_UPGRADE')),
  ip_used INET,
  details JSONB DEFAULT '{}',
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS notification_log (
  id SERIAL PRIMARY KEY,
  event_id INTEGER REFERENCES ban_events(id) ON DELETE SET NULL,
  email_sent_to VARCHAR(255),
  subject TEXT,
  sent_at TIMESTAMP DEFAULT NOW(),
  status VARCHAR(20) DEFAULT 'SENT' CHECK (status IN ('SENT', 'FAILED', 'PENDING'))
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_shadowban_ip ON shadowban_list(ip_address);
CREATE INDEX IF NOT EXISTS idx_shadowban_fingerprint ON shadowban_list(browser_fingerprint);
CREATE INDEX IF NOT EXISTS idx_shadowban_email ON shadowban_list(email);
CREATE INDEX IF NOT EXISTS idx_shadowban_competitor ON shadowban_list(competitor_id);
CREATE INDEX IF NOT EXISTS idx_shadowban_active ON shadowban_list(is_active);
CREATE INDEX IF NOT EXISTS idx_ban_events_shadowban ON ban_events(shadowban_id);
CREATE INDEX IF NOT EXISTS idx_ban_events_type ON ban_events(event_type);
CREATE INDEX IF NOT EXISTS idx_ban_events_created ON ban_events(created_at);
CREATE INDEX IF NOT EXISTS idx_notification_event ON notification_log(event_id);
