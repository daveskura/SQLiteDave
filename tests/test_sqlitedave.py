
import os
import tempfile
import unittest

from sqlitedave_package.sqlitedave import sqlite_db


class TestSQLiteDave(unittest.TestCase):

        def setUp(self):
                # Give every test its own temporary database.
                self.temp_dir = tempfile.TemporaryDirectory()
                self.db_path = os.path.join(self.temp_dir.name, "test.db")
                self.db = sqlite_db(self.db_path)

        def tearDown(self):
                self.db.close()
                self.temp_dir.cleanup()

        def test_database_connection(self):
                self.db.connect()

                self.assertTrue(self.db.chk_conn())
                self.assertTrue(os.path.exists(self.db_path))


        def test_csv_import(self):
                self.db.execute("""
                        CREATE TABLE people (
                                name TEXT,
                                age INTEGER
                        )
                """)

                csv_path = os.path.join(self.temp_dir.name, "people.csv")

                with open(csv_path, "w", encoding="utf-8") as f:
                        f.write("name,age\n")
                        f.write("Dave,55\n")
                        f.write("Oliver,12\n")

                self.db.load_csv_to_table(csv_path, "people")

                results = list(
                        self.db.query("SELECT name, age FROM people ORDER BY name")
                )

                self.assertEqual(len(results), 2)
                self.assertEqual(results[0], ("Dave", 55))
                self.assertEqual(results[1], ("Oliver", 12))

        def test_csv_export(self):
                self.db.execute("""
                        CREATE TABLE people (
                                name TEXT,
                                age INTEGER
                        )
                """)

                self.db.execute(
                        "INSERT INTO people VALUES ('Dave', 55)"
                )

                csv_path = os.path.join(self.temp_dir.name, "export.csv")

                self.db.export_table_to_csv(csv_path, "people")

                with open(csv_path, "r", encoding="utf-8") as f:
                        content = f.read()

                self.assertIn("name,age", content)
                self.assertIn("Dave,55", content)


        def test_csv_special_characters_round_trip(self):
                self.db.execute("""
                        CREATE TABLE people (
                                name TEXT,
                                age INTEGER
                        )
                """)

                original_rows = [
                        ("O'Brien", 55),
                        ("Smith, Jr.", 42),
                        ('A "quoted" name', 30),
                ]

                csv_path = os.path.join(
                        self.temp_dir.name, "special.csv"
                )

                # Create a CSV using Python's CSV writer.
                import csv

                with open(csv_path, "w", newline="", encoding="utf-8") as f:
                        writer = csv.writer(f)
                        writer.writerow(["name", "age"])
                        writer.writerows(original_rows)

                # Import the CSV into SQLite.
                self.db.load_csv_to_table(csv_path, "people")

                imported_rows = list(
                        self.db.query(
                                "SELECT name, age FROM people ORDER BY age DESC"
                        )
                )

                self.assertEqual(imported_rows, original_rows)

                # Export the table and read it back.
                export_path = os.path.join(
                        self.temp_dir.name, "round_trip.csv"
                )

                self.db.export_table_to_csv(export_path, "people")

                with open(export_path, "r", newline="", encoding="utf-8") as f:
                        exported_rows = list(csv.reader(f))

                self.assertEqual(exported_rows[0], ["name", "age"])
                self.assertEqual(
                        exported_rows[1:],
                        [
                                ["O'Brien", "55"],
                                ["Smith, Jr.", "42"],
                                ['A "quoted" name', "30"],
                        ]
                )

        def test_queryone_no_results(self):
                self.db.execute("""
                        CREATE TABLE people (
                                id INTEGER PRIMARY KEY,
                                name TEXT
                        )
                """)

                result = self.db.queryone(
                        "SELECT name FROM people"
                )

                self.assertIsNone(result)

        def test_query_multiple_rows(self):
                self.db.execute("""
                        CREATE TABLE people (
                                id INTEGER PRIMARY KEY,
                                name TEXT
                        )
                """)

                self.db.execute(
                        "INSERT INTO people (name) VALUES ('Dave')"
                )
                self.db.execute(
                        "INSERT INTO people (name) VALUES ('Oliver')"
                )

                results = list(
                        self.db.query("SELECT name FROM people ORDER BY id")
                )

                self.assertEqual(len(results), 2)
                self.assertEqual(results[0][0], "Dave")
                self.assertEqual(results[1][0], "Oliver")

        def test_close_and_reconnect(self):
                self.db.connect()
                self.db.close()

                self.db.connect()

                self.assertTrue(self.db.chk_conn())

        def test_invalid_sql_raises_error(self):
                with self.assertRaises(Exception):
                        self.db.execute("THIS IS NOT VALID SQL")


        def test_create_table_and_check_exists(self):
                self.db.execute("""
                        CREATE TABLE people (
                                id INTEGER PRIMARY KEY,
                                name TEXT
                        )
                """)

                self.assertTrue(self.db.does_table_exist("people"))
                self.assertFalse(self.db.does_table_exist("missing_table"))

        def test_insert_and_query(self):
                self.db.execute("""
                        CREATE TABLE people (
                                id INTEGER PRIMARY KEY,
                                name TEXT
                        )
                """)

                self.db.execute(
                        "INSERT INTO people (name) VALUES ('Dave')"
                )

                results = self.db.query(
                        "SELECT name FROM people"
                )

                rows = list(results)

                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0][0], "Dave")

        def test_queryone(self):
                self.db.execute("""
                        CREATE TABLE people (
                                id INTEGER PRIMARY KEY,
                                name TEXT
                        )
                """)

                self.db.execute(
                        "INSERT INTO people (name) VALUES ('Dave')"
                )

                result = self.db.queryone(
                        "SELECT name FROM people"
                )

                self.assertEqual(result, "Dave")


if __name__ == "__main__":
        unittest.main()

