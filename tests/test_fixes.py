import contextlib
import io
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import sqlitedave_package
from sqlitedave_package.sqlitedave import sqlite_db

# full path, because the tests change folder and PYTHONPATH may be relative
PACKAGE_PARENT = os.path.dirname(os.path.dirname(os.path.abspath(sqlitedave_package.__file__)))


class FixesTest(unittest.TestCase):

	def setUp(self):
		self.start_dir = os.getcwd()
		self.temp_dir = tempfile.TemporaryDirectory()
		os.chdir(self.temp_dir.name)
		self.db = sqlite_db('test.db')

	def tearDown(self):
		self.db.close()
		os.chdir(self.start_dir)
		self.temp_dir.cleanup()

	def write(self,text,encoding='utf-8',name='data.csv'):
		with open(name,'w',newline='',encoding=encoding) as f:
			f.write(text)
		return name

	def rows(self,sql):
		return list(self.db.query(sql))

	# loading csv files

	def test_failed_load_keeps_existing_rows(self):
		self.db.execute('CREATE TABLE t (a TEXT, b INTEGER NOT NULL)')
		self.db.execute("INSERT INTO t VALUES ('keep',1)")
		for bad in ('a,b\nx,2\ny\n', 'a,b\nx,2\ny,\n'): # short row, then a rejected value
			with self.assertRaises(Exception):
				self.db.load_csv_to_table(self.write(bad),'t')
			self.assertEqual(self.rows('SELECT * FROM t'),[('keep',1)])

	def test_several_extra_fields_go_in_the_right_columns(self):
		self.db.execute('CREATE TABLE t (src TEXT, prov TEXT, a TEXT)')
		csvfile = self.write('a\nx\n')
		for fields in ('','a','src,prov,a','prov,src,"a"'):
			self.db.load_csv_to_table(csvfile,'t',True,',',fields,{'src':'file1','prov':'ON'})
			self.assertEqual(self.rows('SELECT src,prov,a FROM t'),[('file1','ON','x')],fields)

	def test_columns_with_digits_and_spaces(self):
		self.db.execute('CREATE TABLE t (address1 TEXT, address2 TEXT, "Full Name" TEXT, first_name TEXT)')
		self.db.load_csv_to_table(self.write('address2,address1,Full Name,first name\ntwo,one,A B,A\n'),'t')
		self.assertEqual(self.rows('SELECT * FROM t'),[('one','two','A B','A')])

	def test_headings_match_columns_made_without_digits(self):
		self.db.execute('CREATE TABLE t (MaxTemp TEXT)')
		self.db.load_csv_to_table(self.write('MaxTemp24\n5\n'),'t')
		self.assertEqual(self.rows('SELECT * FROM t'),[('5',)])

	def test_unknown_or_repeated_column_is_reported(self):
		self.db.execute('CREATE TABLE t (a TEXT)')
		for text in ('nope\n1\n','a,A\n1,2\n',''):
			with self.assertRaises(ValueError):
				self.db.load_csv_to_table(self.write(text),'t')

	def test_file_that_is_not_utf8(self):
		self.db.execute('CREATE TABLE t (a TEXT)')
		self.write('a\nMontr\u00e9al\n','cp1252')
		self.db.load_csv_to_table('data.csv','t',encoding='cp1252')
		self.assertEqual(self.rows('SELECT * FROM t'),[('Montr\u00e9al',)])

	def test_append_and_blank_lines(self):
		self.db.execute('CREATE TABLE t (a TEXT, b TEXT)')
		csvfile = self.write('a\tb\n1\tNULL\n\n  \n')
		self.db.load_csv_to_table(csvfile,'t',False,'\t')
		self.db.load_csv_to_table(csvfile,'t',False,'\t')
		self.assertEqual(self.rows('SELECT * FROM t'),[('1',None)] * 2)

	# names that need quoting

	def test_table_name_that_needs_quoting(self):
		for name in ("it's",'two words','order','a"b'):
			self.assertFalse(self.db.does_table_exist(name))
			self.db.execute('CREATE TABLE "' + name.replace('"','""') + '" (a TEXT)')
			self.assertTrue(self.db.does_table_exist(name))
			self.db.load_csv_to_table(self.write('a\n1\n'),name)
			self.db.export_table_to_csv('out.csv',name)
			with open('out.csv') as f:
				self.assertEqual(f.read().split(),['a','1'])

	def test_an_index_is_not_a_table(self):
		self.db.execute('CREATE TABLE t (a TEXT)')
		self.db.execute('CREATE INDEX idx ON t(a)')
		self.assertFalse(self.db.does_table_exist('idx'))

	# connections

	def test_changing_database_while_connected(self):
		self.db.execute('CREATE TABLE only_in_first (a TEXT)')
		self.db.connect()
		self.db.useConnectionDetails('second.db')
		self.assertFalse(self.db.does_table_exist('only_in_first'))

	def test_in_memory_database(self):
		db = sqlite_db(':memory:')
		db.execute('CREATE TABLE t (a TEXT)')
		db.load_csv_to_table(self.write('a\n1\n'),'t')
		with self.assertRaises(ValueError):
			db.load_csv_to_table(self.write('a\n1\n2,3\n'),'t')
		self.assertEqual(db.queryone('SELECT count(*) FROM t'),1)
		db.close()

	def test_failed_statement_does_not_lock_the_database(self):
		self.db.execute('CREATE TABLE t (a TEXT NOT NULL)')
		with self.assertRaises(Exception):
			self.db.execute('INSERT INTO t VALUES (NULL)')
		other = sqlite3.connect('test.db',timeout=0)
		other.execute("INSERT INTO t VALUES ('ok')")
		other.commit()
		other.close()

	def test_saved_name_can_contain_a_dash(self):
		for name in ('my - folder.db','caf\u00e9.db'):
			self.db.saveConnectionDefaults(name)
			self.assertEqual(sqlite_db().db_conn_dets.DB_NAME,name)

	# queries

	def test_params(self):
		self.db.execute('CREATE TABLE t (a TEXT)')
		self.db.execute('INSERT INTO t VALUES (?)',("O'Brien",))
		self.assertEqual(self.db.queryone('SELECT a FROM t WHERE a = ?',("O'Brien",)),"O'Brien")
		self.assertEqual(len(self.rows('SELECT 1')),1)

	def test_query_that_changes_data_is_kept(self):
		self.db.execute('CREATE TABLE t (a TEXT)')
		self.assertEqual(self.rows("INSERT INTO t VALUES ('x')"),[])
		self.assertEqual(self.db.queryone('SELECT a FROM t'),'x')

	def test_column_count_without_rows(self):
		data = self.db.query('SELECT 1 AS a, 2 AS b WHERE 0')
		self.assertEqual((data.rowcount,data.colcount,data.column_names),(0,2,['a','b']))

	def test_execute_does_not_print_the_sql(self):
		out = io.StringIO()
		with contextlib.redirect_stdout(out):
			self.db.execute('CREATE TABLE t (a TEXT)')
		self.assertEqual(out.getvalue(),'')

	def test_export_to_str(self):
		self.assertEqual(self.db.export_query_to_str('SELECT 1 AS a, NULL AS b','||'),'a||b\n1||None\n')

	def test_logging(self):
		self.db.enable_logging = True
		self.db.execute("CREATE TABLE t (a TEXT DEFAULT '\u4e2d')")
		self.db.execute('DROP TABLE t')
		with open('.querylog',encoding='utf-8') as f:
			log = f.read()
		self.assertLess(log.index('DROP'),log.index('\u4e2d'))

	# command line

	def run_module(self,name,*args):
		env = dict(os.environ,PYTHONPATH=PACKAGE_PARENT)
		return subprocess.run([sys.executable,'-m','sqlitedave_package.' + name] + list(args),
			stdout=subprocess.PIPE,stderr=subprocess.STDOUT,universal_newlines=True,stdin=subprocess.DEVNULL,env=env)

	def test_command_line(self):
		self.db.saveConnectionDefaults('test.db')
		self.db.execute('CREATE TABLE servers (a TEXT)')
		self.db.execute("INSERT INTO servers VALUES ('keep')")
		self.write('SELECT a FROM servers',name='q.sql')
		for name, args, code, expected in (
				('sqlitedave',[],0,'Database=test.db'),
				('query',[],0,'usage'),
				('query',['SELECT a FROM servers'],0,'keep'),
				('query',['q.sql'],0,'keep'),
				('query',['SELECT nope'],1,'no such column'),
				('execute',["INSERT INTO servers VALUES ('b')"],0,'Success'),
				('execute',['nonsense'],1,'SQL ERROR')):
			done = self.run_module(name,*args)
			self.assertEqual(done.returncode,code,done.stdout)
			self.assertIn(expected,done.stdout)
		self.assertEqual(self.db.queryone('SELECT count(*) FROM servers'),2)


if __name__ == '__main__':
	unittest.main()
