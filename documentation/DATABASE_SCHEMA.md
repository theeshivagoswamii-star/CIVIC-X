# CIVIC-X Database Schema & Entity Reference

All primary keys use UUIDs (`CHAR(36)` / PostgreSQL `UUID`), UTC timestamps (`created_at`, `updated_at`), and explicit foreign key constraints.

## Entities (20 Core Tables + Integrity Extensions)

1. **`users`**: `id`, `full_name`, `email` (unique), `phone`, `password_hash` (Argon2id), `status` (`active`, `suspended`, `deleted`), `preferred_language`, `consent_accepted_at`, `is_verified`, `deleted_at`, `created_at`, `updated_at`.
2. **`roles`**: `id`, `name` (`citizen`, `department_officer`, `field_worker`, `municipal_admin`, `ngo_observer`, `researcher`, `super_admin`), `description`.
3. **`user_roles`**: `id`, `user_id` -> `users`, `role_id` -> `roles`, `organization_id` -> `organizations` (nullable for global roles), `department_id` -> `departments` (nullable). Unique `(user_id, role_id, organization_id)`.
4. **`organizations`**: `id`, `name`, `organization_type` (`municipal_corporation`, `state_agency`, `ngo`, `research_institute`, `platform`), `country_code`, `region_code`, `city`, `status`, `created_at`.
5. **`geographic_jurisdictions`**: `id`, `organization_id` -> `organizations`, `name`, `country_code`, `state_code`, `city_name`, `center_lat`, `center_lng`, `radius_km`, `boundary_geojson` (JSON/GeoJSON; PostGIS `Geometry` in Postgres migration), `created_at`.
6. **`departments`**: `id`, `organization_id` -> `organizations`, `name`, `code`, `category`, `jurisdiction_id` -> `geographic_jurisdictions`, `contact_email`, `contact_phone`, `is_active`, `created_at`.
7. **`issue_categories`** (normalized taxonomy): `id`, `slug`, `name`, `description`, `default_department_category`, `subcategories_json`.
8. **`civic_issues`**: `id`, `issue_code` (unique, e.g. `CIV-IND-UP-000142`), `title`, `description`, `category_id`, `category_name`, `subcategory_name`, `priority` (`low`, `medium`, `high`, `critical`), `status` (17-state machine), `latitude`, `longitude`, `address`, `city`, `state_code`, `country_code`, `is_anonymous_public`, `organization_id`, `jurisdiction_id`, `department_id`, `master_issue_id` -> `civic_issues`, `reported_by` -> `users`, `ai_confidence`, `ai_summary`, `ai_provider_mode`, `supporter_count`, `sla_ack_due_at`, `sla_resolve_due_at`, `acknowledged_at`, `resolved_at`, `deleted_at`, `created_at`, `updated_at`.
   - Indexes: `issue_code`, `status`, `category_name`, `(latitude, longitude)`, `department_id`, `reported_by`, `created_at`.
9. **`issue_media`**: `id`, `issue_id` -> `civic_issues`, `media_type` (`image`, `video`, `audio`, `document`), `storage_key`, `original_filename`, `mime_type`, `size_bytes`, `uploaded_by` -> `users`, `created_at`.
10. **`issue_assignments`**: `id`, `issue_id` -> `civic_issues`, `department_id` -> `departments`, `assigned_to` -> `users` (officer), `assigned_by` -> `users`, `assigned_at`, `assignment_status` (`active`, `reassigned`, `completed`).
11. **`issue_status_history`**: `id`, `issue_id` -> `civic_issues`, `previous_status`, `new_status`, `changed_by` -> `users`, `remarks`, `created_at`.
12. **`work_orders`**: `id`, `issue_id` -> `civic_issues`, `department_id` -> `departments`, `assigned_worker_id` -> `users`, `assigned_by` -> `users`, `description`, `status` (`assigned`, `in_progress`, `completed`, `cancelled`), `started_at`, `completed_at`, `created_at`.
13. **`resolution_evidence`**: `id`, `issue_id` -> `civic_issues`, `work_order_id` -> `work_orders`, `submitted_by` -> `users`, `media_id` -> `issue_media`, `evidence_type` (`before`, `during`, `after`, `document`), `notes`, `latitude`, `longitude`, `submitted_at`.
14. **`citizen_verifications`**: `id`, `issue_id` -> `civic_issues`, `citizen_id` -> `users`, `verification_status` (`confirmed`, `disputed`), `feedback`, `created_at`.
15. **`issue_supporters`**: `id`, `issue_id` -> `civic_issues`, `user_id` -> `users`, `is_following` (bool), `is_supporting` (bool), `created_at`. Unique `(issue_id, user_id)`.
16. **`issue_duplicates`**: `id`, `master_issue_id` -> `civic_issues`, `duplicate_issue_id` -> `civic_issues`, `confidence_score`, `similarity_breakdown_json`, `review_status` (`pending_review`, `confirmed`, `rejected`), `reviewed_by` -> `users`, `created_at`.
17. **`notifications`**: `id`, `user_id` -> `users`, `issue_id` -> `civic_issues` (nullable), `title`, `message`, `type`, `channel` (`in_app`, `email`, `sms`), `delivery_status` (`pending`, `sent`, `failed`), `read_at`, `created_at`.
18. **`sdg_mappings`**: `id`, `issue_category_id` -> `issue_categories` (or slug), `category_name`, `sdg_goal` (e.g., `SDG 11`), `sdg_title`, `sdg_target` (e.g., `11.2`), `explanation`, `confidence_score`, `methodology`.
19. **`audit_logs`**: `id`, `sequence_number`, `actor_id` -> `users` (nullable for system), `actor_role`, `organization_id`, `action`, `entity_type`, `entity_id`, `metadata_json`, `previous_hash`, `record_hash`, `created_at`.
20. **`service_level_agreements`**: `id`, `department_id` -> `departments`, `category_name`, `priority`, `acknowledgement_hours`, `resolution_target_hours`, `created_at`.
21. **`citizen_feedback`**: `id`, `issue_id` -> `civic_issues`, `user_id` -> `users`, `rating` (1-5), `comments`, `created_at`.
22. **`platform_settings`**: `id`, `key` (unique), `value_json`, `updated_by` -> `users`, `updated_at`.

