# Database Schema

SignalHunt uses PostgreSQL 16 with SQLAlchemy 2 and Alembic migrations (`backend/migrations/versions/0001_initial_schema.py`). All core tables use UUID string primary keys, foreign key constraints, indexes, and UTC timestamps.

## Core Table Groups (35 Tables)
- **Identity & Access**: `roles`, `users`, `user_profiles`, `refresh_tokens`, `user_api_keys`
- **Billing**: `subscription_plans`, `subscriptions`, `usage_events`
- **Collection**: `source_registry`, `source_runs`, `raw_documents`, `extracted_entities`
- **Problems & Evidence**: `industries`, `categories`, `problem_clusters`, `problems`, `problem_evidence`
- **Intelligence**: `opportunity_analyses`, `opportunity_scores`, `trend_snapshots`
- **Competitors**: `competitors`, `competitor_products`, `competitor_observations`
- **Workspaces**: `watchlists`, `watchlist_items`, `saved_opportunities`, `validation_projects`, `validation_interviews`, `validation_responses`
- **Growth & Audit**: `notifications`, `public_reports`, `report_views`, `referral_codes`, `referral_events`, `audit_logs`
