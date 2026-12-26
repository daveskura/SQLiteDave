# Methods

```python
from sqlitedave_package.sqlitedave import sqlite_db
```

## Connecting

### sqlite_db(DB_NAME='')
Uses this database file, or `':memory:'` for a temporary database. Without a name, it uses the saved one. It does not connect until it is needed.

### connect()
Opens the database, asking for a name if there is none. The other methods call it when needed.

### useConnectionDetails(DB_NAME)
Switches to another database without saving its name.

### saveConnectionDefaults(DB_NAME)
Saves the database name in `.schemawiz_config3` in the current folder.

### close()
Closes the database. The other methods also close it when they finish, so other programs can use the file.

### dbstr()
Returns the database name and SQLite version.

### dbversion()
Returns the SQLite version.

## Queries

### query(qry, params=())
Runs a query and returns all the rows. The result also has `column_names`, `rowcount` and `colcount`. Pass values for `?` placeholders in `params`.

### queryone(qry, params=())
Returns the first value of the first row, or None if there are no rows.

### execute(qry, params=())
Runs one statement and commits it.

### does_table_exist(tblname)
Returns True if there is a table or view with this name.

## csv files

### load_csv_to_table(csvfile, tblname, withtruncate=True, szdelimiter=',', fields='', withextrafields=None, encoding=None)
Loads a csv file into an existing table. The first row must hold the column names.

- `withtruncate`: True replaces the rows in the table, False adds to them.
- `fields`: a comma separated list of column names to use instead of the headings in the file.
- `withextrafields`: values to add to every row, such as `{'source': 'file1'}`.
- `encoding`: worked out from the file if you leave it out.

The words `none` and `null` are loaded as NULL. If any row is rejected, nothing changes.

### export_query_to_csv(qry, csv_filename, szdelimiter=',', encoding='utf-8')
Runs a query and saves the results. Use `encoding='utf-8-sig'` for files that will be opened in Excel.

### export_table_to_csv(csvfile, tblname, szdelimiter=',', encoding='utf-8')
Saves a whole table. Note that the file name comes first here.

### export_query_to_str(qry, szdelimiter=',')
Runs a query and returns the results as text with headings, for printing. Values are not quoted.

## Other

### enable_logging
Set `mydb.enable_logging = True` to record each `execute()` statement and how long it took in a file named `.querylog` in the current folder. The statements are saved as written, including any values in them.
