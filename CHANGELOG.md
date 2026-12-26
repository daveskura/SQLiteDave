# Changelog

## 2.2.0

### Fixed
- The package holds only code. Earlier releases also packed sample data, local databases and a saved connection file.
- A csv load is one transaction. If a row fails, the table is left as it was. Before, the old rows were already deleted.
- `withextrafields` with two or more columns no longer puts the values in each other's columns.
- csv headings with digits, such as `address1`, find their column.
- `py -m sqlitedave_package.query` and `py -m sqlitedave_package.execute` work again, and return an error code when the SQL fails.
- `py -m sqlitedave_package.sqlitedave` no longer tries to replace the rows of a table named `servers`.
- `useConnectionDetails()` switches database even when one is already open.
- `:memory:` databases keep their contents between calls.
- A failed statement no longer leaves the database locked.
- `query()` keeps the changes made by statements such as `INSERT ... RETURNING`.
- Table names with spaces, quotes or reserved words work.
- `does_table_exist()` no longer returns True for an index.
- A saved database name can contain ` - ` and accented characters.

### Changed
- `execute()` no longer prints each statement.
- Loading an empty csv file raises an error instead of doing nothing.
- csv files that are not valid UTF-8 are read in the computer's own encoding.

### Added
- `params` for `query()`, `queryone()` and `execute()`.
- `encoding` for the csv methods.

### Other
- The package details now say GPL v3, matching the LICENSE file. They said MIT by mistake.
- New README and method list.
