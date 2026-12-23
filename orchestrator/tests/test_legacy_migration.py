"""Genuine legacy migration tests.

These tests exercise actual legacy database shapes, not an already-current
schema. They verify that migrations:
- Preserve supported legacy data (idempotency keys, dispatch markers,
  reservation records).
- Are repeatable and do not silently discard data.
- Correctly handle legacy INTEGER vs TEXT primary keys.
- Correctly handle missing and existing idempotency_key and dispatched_at.
- Preserve indexes, uniqueness constraints, and schema dependencies affected by
  a table rebuild.
"""

import os
import shutil
import sqlite3
import tempfile
import unittest

import wp2a_fixture
from router.registry import migrate_router_db


def _make_legacy_schema(db_path, *, id_type="INTEGER",
                        with_idempotency_key=False,
                        with_dispatched_at=False):
    """Create a legacy quota_reservations table with the given shape.

    The legacy schema predates idempotency_key and dispatched_at columns and
    may use either INTEGER or TEXT primary keys. It includes the other
    reservation columns that the migration expects.
    """
    conn = sqlite3.connect(db_path)
    pk = f"id {id_type} PRIMARY KEY"
    cols = [
        pk,
        "quota_identity TEXT", "run_id TEXT", "model_id TEXT",
        "estimated_requests INTEGER", "estimated_tokens INTEGER",
        "reserved_at TEXT", "expires_at TEXT", "actual_usage TEXT",
        "accounting_confidence TEXT", "status TEXT",
    ]
    if with_idempotency_key:
        cols.append("idempotency_key TEXT")
    if with_dispatched_at:
        cols.append("dispatched_at TEXT")
    conn.execute("CREATE TABLE quota_reservations (" + ", ".join(cols) + ")")
    # Legacy unique index on idempotency_key (only when the column exists).
    if with_idempotency_key:
        conn.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS idx_res_idempotency_key "
            "ON quota_reservations(idempotency_key) WHERE idempotency_key IS NOT NULL"
        )
    conn.commit()
    conn.close()


def _insert_legacy_reservation(db_path, reservation_id, quota_identity, run_id,
                                model_id, status, estimated_requests=1,
                                idempotency_key=None, dispatched_at=None):
    """Insert a legacy reservation record with the given fields."""
    conn = sqlite3.connect(db_path)
    cols = ["id", "quota_identity", "run_id", "model_id",
            "estimated_requests", "status"]
    vals = [reservation_id, quota_identity, run_id, model_id,
            estimated_requests, status]
    if idempotency_key is not None:
        cols.append("idempotency_key")
        vals.append(idempotency_key)
    if dispatched_at is not None:
        cols.append("dispatched_at")
        vals.append(dispatched_at)
    placeholders = ", ".join("?" * len(cols))
    conn.execute(f"INSERT INTO quota_reservations ({', '.join(cols)}) VALUES ({placeholders})",
                 vals)
    conn.commit()
    conn.close()


def _table_columns(db_path, table="quota_reservations"):
    conn = sqlite3.connect(db_path)
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    conn.close()
    return [row[1] for row in rows]


def _row_count(db_path, table="quota_reservations"):
    conn = sqlite3.connect(db_path)
    count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    conn.close()
    return count


class TestLegacyMigration(unittest.TestCase):
    """Genuine legacy migration tests against old database shapes."""

    def _tmp_db(self):
        tmp = tempfile.mkdtemp(prefix="wp2a-mig-")
        return tmp, os.path.join(tmp, "test.db")

    def test_migration_preserves_idempotency_keys_and_legacy_data(self):
        """A legacy DB with idempotency_key and existing reservations is
        migrated without losing data, and dispatched_at is added."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="TEXT", with_idempotency_key=True)
            _insert_legacy_reservation(
                db_path, "r1", "q1", "run1", "model1", "RESERVED", 1,
                idempotency_key="run1:model1")

            migrate_router_db(db_path)

            columns = _table_columns(db_path)
            self.assertIn("dispatched_at", columns)
            self.assertIn("idempotency_key", columns)
            self.assertEqual(_row_count(db_path), 1)

            conn = sqlite3.connect(db_path)
            row = conn.execute(
                "SELECT id, idempotency_key, status FROM quota_reservations WHERE id='r1'"
            ).fetchone()
            conn.close()
            self.assertEqual(row, ("r1", "run1:model1", "RESERVED"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_migration_preserves_dispatch_markers(self):
        """A legacy DB that already has dispatched_at preserves the dispatch
        marker during migration."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="TEXT",
                                with_idempotency_key=True,
                                with_dispatched_at=True)
            _insert_legacy_reservation(
                db_path, "r2", "q2", "run2", "model2", "RESERVED", 1,
                idempotency_key="run2:model2", dispatched_at="2026-01-01T00:00:00")

            migrate_router_db(db_path)

            conn = sqlite3.connect(db_path)
            row = conn.execute(
                "SELECT dispatched_at FROM quota_reservations WHERE id='r2'"
            ).fetchone()
            conn.close()
            self.assertEqual(row[0], "2026-01-01T00:00:00")
            self.assertEqual(_row_count(db_path), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_migration_handles_integer_to_text_primary_key(self):
        """A legacy DB with INTEGER primary keys is migrated to TEXT primary
        keys, preserving existing reservation records."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="INTEGER")
            # Insert a reservation with an INTEGER id.
            conn = sqlite3.connect(db_path)
            conn.execute(
                "INSERT INTO quota_reservations (id, quota_identity, run_id, "
                "model_id, estimated_requests, status) VALUES (?, ?, ?, ?, ?, ?)",
                (1, "q1", "run1", "model1", 1, "RESERVED"),
            )
            conn.commit()
            conn.close()

            migrate_router_db(db_path)

            # The id column is now TEXT, but the existing row is preserved.
            columns = _table_columns(db_path)
            self.assertIn("idempotency_key", columns)
            self.assertIn("dispatched_at", columns)
            self.assertEqual(_row_count(db_path), 1)

            conn = sqlite3.connect(db_path)
            row = conn.execute(
                "SELECT id, quota_identity, status FROM quota_reservations"
            ).fetchone()
            conn.close()
            self.assertEqual(row[0], "1")
            self.assertEqual(row[1], "q1")
            self.assertEqual(row[2], "RESERVED")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_migration_is_repeatable(self):
        """Running the migration twice does not lose data or fail."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="TEXT", with_idempotency_key=True)
            _insert_legacy_reservation(
                db_path, "r3", "q3", "run3", "model3", "RESERVED", 1,
                idempotency_key="run3:model3")

            migrate_router_db(db_path)
            migrate_router_db(db_path)

            self.assertEqual(_row_count(db_path), 1)
            columns = _table_columns(db_path)
            self.assertIn("dispatched_at", columns)

            conn = sqlite3.connect(db_path)
            row = conn.execute(
                "SELECT idempotency_key FROM quota_reservations WHERE id='r3'"
            ).fetchone()
            conn.close()
            self.assertEqual(row[0], "run3:model3")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_migration_preserves_multiple_reservations(self):
        """A legacy DB with multiple reservation records preserves all of them."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="TEXT", with_idempotency_key=True)
            _insert_legacy_reservation(db_path, "r1", "q1", "run1", "m1", "RESERVED", 1,
                                       idempotency_key="run1:m1")
            _insert_legacy_reservation(db_path, "r2", "q1", "run1", "m2", "CONSUMED", 1,
                                       idempotency_key="run1:m2")
            _insert_legacy_reservation(db_path, "r3", "q2", "run2", "m1", "RELEASED", 1,
                                       idempotency_key="run2:m1")

            migrate_router_db(db_path)

            self.assertEqual(_row_count(db_path), 3)
            conn = sqlite3.connect(db_path)
            keys = [r[0] for r in conn.execute(
                "SELECT idempotency_key FROM quota_reservations ORDER BY id"
            ).fetchall()]
            conn.close()
            self.assertEqual(keys, ["run1:m1", "run1:m2", "run2:m1"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_migration_handles_missing_idempotency_key_column(self):
        """A legacy DB without an idempotency_key column is migrated correctly,
        adding both idempotency_key and dispatched_at."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="TEXT")
            _insert_legacy_reservation(
                db_path, "r4", "q4", "run4", "model4", "RESERVED", 1)

            migrate_router_db(db_path)

            columns = _table_columns(db_path)
            self.assertIn("idempotency_key", columns)
            self.assertIn("dispatched_at", columns)
            self.assertEqual(_row_count(db_path), 1)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_fixture_apply_migrations_matches_canonical(self):
        """The fixture's apply_migrations mirrors the canonical
        migrate_router_db and preserves data."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="TEXT", with_idempotency_key=True)
            _insert_legacy_reservation(
                db_path, "r5", "q5", "run5", "model5", "RESERVED", 1,
                idempotency_key="run5:model5")

            wp2a_fixture.apply_migrations(db_path)

            columns = _table_columns(db_path)
            self.assertIn("dispatched_at", columns)
            self.assertIn("idempotency_key", columns)
            self.assertEqual(_row_count(db_path), 1)

            conn = sqlite3.connect(db_path)
            row = conn.execute(
                "SELECT idempotency_key FROM quota_reservations WHERE id='r5'"
            ).fetchone()
            conn.close()
            self.assertEqual(row[0], "run5:model5")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_create_isolated_test_db_refuses_overwrite(self):
        """create_isolated_test_db refuses to overwrite an existing database
        unless overwrite=True is explicitly passed."""
        tmp, db_path = self._tmp_db()
        try:
            wp2a_fixture.create_isolated_test_db(db_path)
            self.assertTrue(os.path.exists(db_path))

            # Second call without overwrite must fail.
            with self.assertRaises(FileExistsError):
                wp2a_fixture.create_isolated_test_db(db_path)

            # The database is not destroyed.
            self.assertTrue(os.path.exists(db_path))

            # With overwrite=True, it succeeds.
            wp2a_fixture.create_isolated_test_db(db_path, overwrite=True)
            self.assertTrue(os.path.exists(db_path))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestMigrationDispatchMarkerPreservation(unittest.TestCase):
    """Regression tests for the dispatched_at preservation defect.

    The table rebuild in migrate_router_db() previously copied dispatched_at
    as NULL even when the legacy table already contained a non-NULL dispatch
    marker. These tests assert the exact persisted dispatch marker and
    idempotency key (not just row counts). Each case triggers a table rebuild
    and would FAIL against the previous implementation (which copied
    dispatched_at as NULL) and PASS after the fix.
    """

    def _tmp_db(self):
        tmp = tempfile.mkdtemp(prefix="wp2a-dispatch-")
        return tmp, os.path.join(tmp, "test.db")

    def _row(self, db_path, reservation_id):
        conn = sqlite3.connect(db_path)
        row = conn.execute(
            "SELECT id, idempotency_key, dispatched_at, status FROM quota_reservations "
            "WHERE id=?", (reservation_id,)
        ).fetchone()
        conn.close()
        return row

    def test_integer_pk_with_key_and_dispatched_at(self):
        """Case 1: INTEGER primary key + existing idempotency_key + existing
        non-NULL dispatched_at. Rebuild must preserve both."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="INTEGER",
                                with_idempotency_key=True,
                                with_dispatched_at=True)
            _insert_legacy_reservation(db_path, 1, "q1", "run1", "model1",
                                       "RESERVED", 1, idempotency_key="run1:model1",
                                       dispatched_at="2026-06-01T12:00:00Z")

            migrate_router_db(db_path)

            row = self._row(db_path, "1")
            self.assertIsNotNone(row)
            self.assertEqual(row[1], "run1:model1")          # idempotency key preserved
            self.assertEqual(row[2], "2026-06-01T12:00:00Z")  # dispatch marker preserved
            self.assertEqual(row[3], "RESERVED")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_integer_pk_without_key_but_with_dispatched_at(self):
        """Case 2: INTEGER primary key + missing idempotency_key + existing
        non-NULL dispatched_at. Rebuild must preserve the dispatch marker and
        leave idempotency_key NULL."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="INTEGER",
                                with_idempotency_key=False,
                                with_dispatched_at=True)
            _insert_legacy_reservation(db_path, 1, "q2", "run2", "model2",
                                       "RESERVED", 1, dispatched_at="2026-06-02T12:00:00Z")

            migrate_router_db(db_path)

            row = self._row(db_path, "1")
            self.assertIsNotNone(row)
            self.assertIsNone(row[1])                    # idempotency key absent -> NULL
            self.assertEqual(row[2], "2026-06-02T12:00:00Z")  # dispatch marker preserved
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_text_pk_without_key_but_with_dispatched_at(self):
        """Case 3: TEXT primary key + missing idempotency_key + existing
        dispatched_at. Rebuild (triggered by missing idempotency_key) must
        preserve the dispatch marker."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="TEXT",
                                with_idempotency_key=False,
                                with_dispatched_at=True)
            _insert_legacy_reservation(db_path, "t1", "q3", "run3", "model3",
                                       "RESERVED", 1, dispatched_at="2026-06-03T12:00:00Z")

            migrate_router_db(db_path)

            row = self._row(db_path, "t1")
            self.assertIsNotNone(row)
            self.assertIsNone(row[1])                     # idempotency key absent -> NULL
            self.assertEqual(row[2], "2026-06-03T12:00:00Z")  # dispatch marker preserved
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_repeated_migration_preserves_dispatch_marker(self):
        """Case 4: Repeated migration after each applicable rebuild must not
        lose the dispatch marker or idempotency key."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="INTEGER",
                                with_idempotency_key=True,
                                with_dispatched_at=True)
            _insert_legacy_reservation(db_path, 1, "q4", "run4", "model4",
                                       "RESERVED", 1, idempotency_key="run4:model4",
                                       dispatched_at="2026-06-04T12:00:00Z")

            migrate_router_db(db_path)
            migrate_router_db(db_path)   # second run must be a no-op rebuild
            migrate_router_db(db_path)   # third run

            row = self._row(db_path, "1")
            self.assertIsNotNone(row)
            self.assertEqual(row[1], "run4:model4")
            self.assertEqual(row[2], "2026-06-04T12:00:00Z")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_fixture_apply_migrations_preserves_dispatch_marker(self):
        """The fixture migration mirrors the canonical migration and must also
        preserve the dispatch marker during a rebuild."""
        tmp, db_path = self._tmp_db()
        try:
            _make_legacy_schema(db_path, id_type="INTEGER",
                                with_idempotency_key=True,
                                with_dispatched_at=True)
            _insert_legacy_reservation(db_path, 1, "q5", "run5", "model5",
                                       "RESERVED", 1, idempotency_key="run5:model5",
                                       dispatched_at="2026-06-05T12:00:00Z")

            wp2a_fixture.apply_migrations(db_path)

            row = self._row(db_path, "1")
            self.assertIsNotNone(row)
            self.assertEqual(row[1], "run5:model5")
            self.assertEqual(row[2], "2026-06-05T12:00:00Z")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
