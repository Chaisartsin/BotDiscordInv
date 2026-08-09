# Phase 2 Automated Test Report

Status: **PASS**  
Release: **v0.25.0-beta — Server-Safe Learning Data**  
Test date: **2026-08-01**

## What was tested

- Migration of an existing user CSV into SQLite schema version 2 while preserving the
  original CSV
- Independent balances and lesson progress for the same Discord user in two servers
- 80 concurrent administrator-style balance changes with no lost update
- 20 concurrent fractional portfolio buys with matching trade count, journal count,
  and final quantity
- Persistent rejection of the same Discord interaction ID on its second delivery
- Rolling rate limits and recovery after the configured window
- Verified SQLite backup, state mutation, restore, and exact balance recovery
- Current-server personal export and deletion while another server remains untouched
- Retention of current records and removal of expired learner, feedback, error, admin
  audit, and backup data
- Forced failure halfway through schema migration 2, followed by rollback verification
  and a successful retry

## Flaws discovered and fixed

1. Buy and sell calculations originally occurred before the storage lock was acquired
   for saving. Each trade is now calculated, journaled, and persisted as one serialized
   operation.
2. A forced schema failure showed that the first table in a migration could remain even
   though the migration version was not recorded. Every schema version now uses an
   explicit `BEGIN IMMEDIATE`, commit, and rollback.
3. Four older regression tests still asserted CSV headers. They now verify the migrated
   SQLite database and stored JSON state instead.
4. The administrator audit log now uses a shared lock and atomic retention rewrite, with
   its previous `Main.ADMIN_AUDIT_PATH` testing hook preserved.

## Results

- Phase 2 data-safety suite: **PASS**
- Existing product regression suite: **PASS**
- Beginner personas: **10/10 PASS**
- RAG checks: **35/35 PASS** across 96 approved knowledge rows

## Remaining limitation

These tests model Discord interactions, concurrent workers, storage failures, and
recovery locally. They do not replace a live deployment check for Discord permissions,
network interruptions, or human comprehension. The bot should be restarted with
v0.25.0-beta and one private command from each major hub should be smoke-tested in a
non-production Discord server.
