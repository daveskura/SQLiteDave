# SQLiteDave

### Less database plumbing. More time working with your data.

**SQLiteDave** is a lightweight Python library that simplifies working with SQLite databases. Built around Python's native `sqlite3` capabilities, it provides a convenient interface for database connections, SQL execution, querying, and CSV data import and export.

Whether you're building a local application, processing datasets, or developing database utilities, SQLiteDave helps reduce repetitive database code and keeps your workflow straightforward.

---

## Features

- **Simple Database Connections** – Connect to and manage SQLite databases through a straightforward Python interface.
- **SQL Execution** – Execute SQL statements and retrieve database results.
- **Query Support** – Retrieve individual records and work with query results.
- **CSV Import** – Load CSV and delimited text files directly into SQLite tables.
- **CSV Export** – Export complete database tables or SQL query results to CSV.
- **Reliable CSV Processing** – Handle commas, quotation marks, apostrophes, and special characters using Python's built-in CSV functionality.
- **Lightweight Architecture** – Built around SQLite without requiring a separate database server.

## Installation

Install SQLiteDave using pip:

```bash
pip install sqlitedave_package
```

SQLiteDave uses the `garbledave_package` dependency, which pip installs automatically.

## Getting Started

Import the SQLiteDave database interface:

```python
from sqlitedave_package.sqlitedave import sqlite_db
```

Create a database connection:

```python
mydb = sqlite_db()

mydb.connect()

print(mydb.queryone('SELECT CURRENT_DATE'))

mydb.close()
```

SQLiteDave provides a simple interface for connecting to SQLite and executing database operations.

## CSV Import

Import CSV or delimited text files directly into SQLite tables.

For example, to import a tab-delimited file:

```python
from sqlitedave_package.sqlitedave import sqlite_db

mydb = sqlite_db()

mydb.connect()

csvfilename = 'Station.tsv'
tblname = 'Station'

mydb.load_csv_to_table(
    csvfilename,
    tblname,
    True,
    '\t'
)

mydb.close()
```

The example uses:
- `csvfilename` – Source file.
- `tblname` – Destination SQLite table.
- `True` – Indicates the file contains a header row.
- `'\t'` – Tab delimiter.

CSV parsing uses Python's standard CSV functionality to handle quoted fields and special characters correctly.

## CSV Export

Export an entire SQLite table to a CSV or delimited text file:

```python
from sqlitedave_package.sqlitedave import sqlite_db

mydb = sqlite_db()

mydb.connect()

csvfilename = 'Station.tsv'
tblname = 'Station'

mydb.export_table_to_csv(
    csvfilename,
    tblname
)

mydb.close()
```

## SQL Query Export

SQLiteDave also supports exporting SQL query results to CSV.

This is useful when you want to export selected columns, filtered records, or the results of a more complex SQL query rather than an entire table.

## Database Information

Inspect the current database connection:

```python
from sqlitedave_package.sqlitedave import sqlite_db

mydb = sqlite_db()

mydb.connect()

print(mydb.dbstr())

mydb.close()
```

## Why SQLiteDave?

SQLite is an excellent database engine for local applications, lightweight data processing, and embedded database solutions.

However, database connection management, repetitive SQL operations, and CSV handling can add unnecessary boilerplate to everyday Python development.

SQLiteDave brings these common operations together behind a practical interface.

It is designed for developers who want to work directly with SQLite while keeping their application code simple and readable.

## Testing

SQLiteDave includes an automated unit test suite using Python's built-in `unittest` framework.

To run the tests from the source repository:

```powershell
$env:PYTHONPATH="src"

python -m unittest discover -s tests -p "test_*.py" -v
```

The tests cover database connections, SQL execution, querying, CSV import, CSV export, and special-character handling.

## Requirements

- Python 3.7 or later, subject to dependency compatibility.
- SQLite (included with standard Python installations).
- `garbledave_package` (installed automatically through pip).

## Project Links

- **GitHub Repository:** https://github.com/daveskura/SQLiteDave
- **PyPI Package:** https://pypi.org/project/sqlitedave-package/
- **Author:** Dave Skura
- **LinkedIn:** https://www.linkedin.com/in/daveskura

## License

SQLiteDave is distributed under the MIT License.

See the repository for license details.

---

**SQLiteDave – Less database plumbing. More time working with your data.**