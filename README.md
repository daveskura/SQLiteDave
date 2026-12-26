# SQLiteDave

A simple Python wrapper for SQLite: connect, run queries, and load or export csv files. It is built on Python's own `sqlite3`, so there is no database server to set up.

### What it does

- **Connects** to a database file you name, a saved one, or one you type in
- **Runs queries** and returns all the rows, one value, or text to print
- **Loads csv files** into a table, matching columns by name. If a row fails, nothing changes.
- **Exports** a table or query to a csv file

### Install

Python 3.7 or later is required.

```
pip install sqlitedave_package
```

### Example

```python
from sqlitedave_package.sqlitedave import sqlite_db

mydb = sqlite_db('my.db')       # the file is created if it doesn't exist

mydb.execute('CREATE TABLE IF NOT EXISTS customer (name TEXT, age INTEGER)')
mydb.execute('INSERT INTO customer VALUES (?, ?)', ('Dave', 55))

for row in mydb.query('SELECT * FROM customer'):
    print(row)

mydb.export_table_to_csv('customer.csv', 'customer')        # save a table to a file
mydb.load_csv_to_table('customer.csv', 'customer', False)   # add rows from a file
```

Without a name, `sqlite_db()` uses the saved database, or asks for one.

### From the command line

```
py -m sqlitedave_package.query "SELECT * FROM customer"
py -m sqlitedave_package.execute "DELETE FROM customer"
```

Either one also accepts the name of a file that holds one SQL statement.

### More

- [Methods](https://github.com/daveskura/SQLiteDave/blob/main/methods.md): what each method does
- [Changelog](https://github.com/daveskura/SQLiteDave/blob/main/CHANGELOG.md): what changed in each version

### License

GNU General Public License v3. See [LICENSE](https://github.com/daveskura/SQLiteDave/blob/main/LICENSE).
