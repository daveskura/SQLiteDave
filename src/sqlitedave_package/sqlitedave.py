"""
  Dave Skura
  
  File Description:
"""

import csv
import locale
import os
import sqlite3
import time
from datetime import datetime
from garbledave_package.garbledave import garbledave

def splitTupleandGroup(k, inputTuple):
		args = [iter(inputTuple)] * k
		return zip(*args)

def text_encoding(filename):
	"""Return utf-8 when the file is valid utf-8, otherwise this computer's own encoding."""
	try:
		with open(filename,'r',encoding='utf-8-sig') as f:
			while f.read(1024 * 1024):
				pass
		return 'utf-8-sig'
	except UnicodeDecodeError:
		return locale.getpreferredencoding(False)

def quote_name(name):
	"""Quote a table or column name for use in SQL."""
	return '"' + name.replace('"','""') + '"'

def main():
	print('usage: ')
	print('py -m sqlitedave_package.sqlitedave') 
	print('-- ')
	print('py -m sqlitedave_package.query [query or filename] ') 
	print('-- ')
	print('py -m sqlitedave_package.execute [query or filename] ') 
	print('-- ')

	mydb = sqlite_db()
	mydb.connect()
	print(mydb.dbstr())
	mydb.close()

class disconnected_cursor:
	def __init__(self,datacursor):
		self.data = []
		self.column_names = []
		self.rowcount = 0
		self.colcount = 0

		inputTuple = ()
		# description is None for statements that return no rows, such as INSERT
		for k in (i[0] for i in datacursor.description or ()):
			self.column_names.append(k)
			col = (k,None,None,None,None,None,None)
			inputTuple += col

		self.description = tuple(splitTupleandGroup(7, inputTuple))
		self.colcount = len(self.column_names)
		for row in datacursor:
			self.data.append(row)
			self.rowcount += 1

	def __iter__(self):
		self.iteration_nbr = 0
		return self

	def __next__(self):
		if self.iteration_nbr >= self.rowcount:
			raise StopIteration
		else:
			thisrow = self.data[self.iteration_nbr]
			self.iteration_nbr += 1
			return thisrow


class dbconnection_details: 
	def __init__(self,DB_NAME=''): 
		self.DatabaseType='SQLite' 
		self.updated='Mar 23/2023' 

		self.settings_loaded_from_file = False

		self.DB_NAME=DB_NAME
		if DB_NAME == '':
			self.loadSettingsFromFile()

	def loadSettingsFromFile(self):
		try:
			with open('.schemawiz_config3','r',encoding=text_encoding('.schemawiz_config3')) as f:
				connectionstr = garbledave().ungarbleit(f.read().splitlines()[0])

			# the file holds the name followed by ' - '
			if connectionstr.endswith(' - '):
				connectionstr = connectionstr[:-3]

			self.DB_NAME = connectionstr
			self.settings_loaded_from_file = True

		except (OSError, IndexError, UnicodeError):
			#saved connection details not found. using defaults
			self.DB_NAME=''

	def dbconnectionstr(self):
		return 'Database=' + self.DB_NAME + ';'

	def saveConnectionDefaults(self,DB_NAME=''):

		with open('.schemawiz_config3','w',encoding='utf-8') as f:
			f.write(garbledave().garbleit(DB_NAME + ' - ' ))

		self.loadSettingsFromFile()

class tfield:
	def __init__(self):
		self.table_name = ''
		self.column_name = ''
		self.data_type = ''
		self.Need_Quotes = ''
		self.ordinal_position = -1
		self.comment = '' # dateformat in csv [%Y/%m/%d]

class sqlite_db:
	def __init__(self,DB_NAME=''):
		self.rowcount = -1
		self.colcount = -1
		self.column_names = []

		self.delimiter = ''
		self.delimiter_replace = '^~^'
		self.enable_logging = False
		self.max_loglines = 500
		self.db_conn_dets = dbconnection_details(DB_NAME)
		self.dbconn = None
		self.cur = None

	def getbetween(self,srch_str,chr_strt,chr_end,srch_position=0):
		foundit = 0
		string_of_interest = ''
		for i in range(srch_position,len(srch_str)):
			if (srch_str[i] == chr_strt ):
				foundit += 1

			if (srch_str[i] == chr_end ):
				foundit -= 1
			if (len(string_of_interest) > 0 and (foundit == 0)):
				break
			if (foundit > 0):
				string_of_interest += srch_str[i]
			
		return string_of_interest[1:]

	def getfielddefs(self,tablename):
		tablefields = []
		#)cid	name	type	notnull	dflt_value	pk
		sql = 'pragma table_info(' + quote_name(tablename) + ')'

		data = self.query(sql)
		for row in data:
			fld = tfield()
			fld.table_name = tablename
			fld.ordinal_position = row[0]
			fld.column_name = row[1]
			fld.data_type = row[2]
			if (fld.data_type.lower() == 'text' or fld.data_type.lower() == 'blob'):
				fld.Need_Quotes = 'QUOTE'
			else:
				fld.Need_Quotes = 'NO QUOTE'

			tablefields.append(fld)

		return tablefields

	def dbstr(self):
		return 'Database=' + self.db_conn_dets.DB_NAME + '; version ' + self.dbversion()

	def dbversion(self):
		return self.queryone('select sqlite_version();')

	def clean_column_name(self,col_name):
		col = col_name.replace(' ','_')
		new_column_name = ''
		for i in range(0,len(col)):
			if 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ_'.find(col[i]) > -1:
				new_column_name += col[i]

		return new_column_name

	def clean_text(self,ptext): # remove optional double quotes
		text = ptext.replace(self.delimiter_replace,self.delimiter).strip()
		if (text[:1] == '"' and text[-1:] == '"'):
			return text[1:-1]
		else:
			return text

	def count_chars(self,data,exceptchars=''):
		chars_in_hdr = {}
		for i in range(0,len(data)):
			if data[i] != '\n' and exceptchars.find(data[i]) == -1:
				if data[i] in chars_in_hdr:
					chars_in_hdr[data[i]] += 1
				else:
					chars_in_hdr[data[i]] = 1
		return chars_in_hdr

	def count_alpha(self,alphadict):
		count = 0
		for ch in alphadict:
			if 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'.find(ch) > -1:
				count += alphadict[ch]
		return count

	def count_nbr(self,alphadict):
		count = 0
		for ch in alphadict:
			if '0123456789'.find(ch) > -1:
				count += alphadict[ch]
		return count

	def logquery(self,logline,duration=0.0):
		if self.enable_logging:
			startat = (datetime.now())
			startdy = str(startat.year) + '-' + ('0' + str(startat.month))[-2:] + '-' + ('0' + str(startat.day))[-2:]
			starttm = str(startat.hour) + ':' + ('0' + str(startat.minute))[-2:] + ':' + ('0' + str(startat.second))[-2:]
			start_dtm = startdy + ' ' + starttm
			preline = start_dtm + '\nduration=' + str(duration) + '\n'

			log_contents=''
			try:
				with open('.querylog','r',encoding='utf-8',errors='replace') as f:
					log_contents = f.read()
			except OSError:
				pass

			logs = log_contents.splitlines()
			
			logs.insert(0,preline + logline + '\n ------------ ')
			f = open('.querylog','w',encoding='utf-8')
			numlines = 0
			for line in logs:
				numlines += 1
				f.write(line + '\n')
				if numlines > self.max_loglines:
					break

			f.close()


	def saveConnectionDefaults(self,DB_NAME):
		if DB_NAME != self.db_conn_dets.DB_NAME:
			self.close() # so the next query uses the new database
		self.db_conn_dets.saveConnectionDefaults(DB_NAME)

	def useConnectionDetails(self,DB_NAME):
		self.close() # otherwise an open connection to the old database would be reused
		self.db_conn_dets.DB_NAME = DB_NAME
		self.connect()

	def is_an_int(self,prm):
			try:
				if int(prm) == int(prm):
					return True
				else:
					return False
			except:
					return False

	def export_query_to_str(self,qry,szdelimiter=','):
		"""Return query results as text with headings, for printing. Values are not quoted."""
		data = self.query(qry)
		lines = [szdelimiter.join(data.column_names)]
		for row in data:
			lines.append(szdelimiter.join([str(val) for val in row]))

		return '\n'.join(lines) + '\n'

	def export_query_to_csv(self,qry,csv_filename,szdelimiter=',',encoding='utf-8'):
		"""Write query results to a file, quoting values where the csv format needs it.

		Use encoding='utf-8-sig' for files that will be opened in Excel.
		"""
		data = self.query(qry)

		with open(csv_filename,'w',newline='',encoding=encoding) as f:
			writer = csv.writer(f,delimiter=szdelimiter)
			writer.writerow(data.column_names)
			writer.writerows(data)

	def export_table_to_csv(self,csvfile,tblname,szdelimiter=',',encoding='utf-8'):
		if not self.does_table_exist(tblname):
			raise Exception('Table does not exist.  Create table first')

		self.export_query_to_csv('SELECT * FROM ' + quote_name(tblname),csvfile,szdelimiter,encoding)

	def readincsvfile(self,csvfile,szdelimiter):
		f = open(csvfile,'r')
		wholefile = f.read()
		f.close()		
		lines = []
		hdr_row = wholefile.split('\n')[0]
		lines.append(hdr_row)
		colcount = len(hdr_row.split(szdelimiter))
		content = wholefile[len(hdr_row):].split(szdelimiter)

		j = 0
		while j < (len(content)-colcount):
			newline = ''
			for i in range(0,colcount-1):
				newline += content[j+i] + szdelimiter
			lines.append(newline)
			j = j + colcount-1

		return lines

	def handledblquotes(self,rowwithquotes):
		newstr = ''
		quotecount = 0
		cvtmode = False
		for i in range (0,len(rowwithquotes)):
			if rowwithquotes[i] == '"':
				quotecount += 1
			
			if (quotecount % 2) == 1:
				cvtmode = True 
			else:
				cvtmode = False

			if cvtmode and rowwithquotes[i] == self.delimiter:
				newstr += self.delimiter_replace
			elif rowwithquotes[i] != '"':
				newstr += rowwithquotes[i]
			
		return newstr

	def match_column(self,hdr,fields_by_name):
		"""Find the table column for a csv heading, or None."""
		hdr = hdr.strip()
		with_digits = ''.join([ch for ch in hdr.replace(' ','_') if ch == '_' or ch.isalnum()])
		for name in (hdr, with_digits, self.clean_column_name(hdr)):
			if name.lower() in fields_by_name:
				return fields_by_name[name.lower()]
		return None

	def csv_value(self,text,fld):
		"""Convert csv text to the value to insert into this column."""
		if text.strip().lower() in ('none','null'):
			return None
		if text == '' and fld.Need_Quotes != 'QUOTE':
			return None
		return text

	def load_csv_to_table(self,csvfile,tblname,withtruncate=True,szdelimiter=',',fields='',withextrafields=None,encoding=None):
		"""Load a csv file with a heading row into an existing table.

		withtruncate replaces the existing rows. The load is one transaction, so
		if any row fails the table is left as it was.
		"""
		if not self.does_table_exist(tblname):
			raise Exception('Table does not exist. Create table first')

		self.delimiter = szdelimiter
		extras = dict(withextrafields or {})
		fields_by_name = {fld.column_name.lower(): fld for fld in self.getfielddefs(tblname)}

		if encoding is None:
			encoding = text_encoding(csvfile)

		with open(csvfile,'r',newline='',encoding=encoding) as f:
			reader = csv.reader(f,delimiter=szdelimiter)
			hdrs = next(reader,None)
			if not hdrs:
				raise ValueError(str(csvfile) + ' has no heading row')

			names = hdrs
			if fields:
				# fields may also list the extra columns, whose values are not in the file
				extra_names = [name.lower() for name in extras]
				names = [name.strip().strip('"`[]') for name in next(csv.reader([fields],skipinitialspace=True))]
				names = [name for name in names if name.lower() not in extra_names]
				if len(names) != len(hdrs):
					raise ValueError('fields names ' + str(len(names)) + ' columns but the file has ' + str(len(hdrs)))

			names = list(extras) + names
			columns = [self.match_column(name,fields_by_name) for name in names]
			missing = [name for name, fld in zip(names,columns) if fld is None]
			if missing:
				raise ValueError('No matching column in ' + tblname + ' for: ' + ', '.join(missing))

			column_names = [fld.column_name for fld in columns]
			repeated = sorted({name for name in column_names if column_names.count(name) > 1})
			if repeated:
				raise ValueError('More than one value for column: ' + ', '.join(repeated))

			extravalues = list(extras.values())
			file_columns = columns[len(extras):]

			def rows():
				for row in reader:
					if not row or (len(hdrs) > 1 and len(row) == 1 and row[0].strip() == ''):
						continue # blank line
					if len(row) != len(hdrs):
						raise ValueError(str(csvfile) + ' line ' + str(reader.line_num) + ' has ' + str(len(row)) + ' values but the heading has ' + str(len(hdrs)))
					yield extravalues + [self.csv_value(val,fld) for val, fld in zip(row,file_columns)]

			insert_sql = ('INSERT INTO ' + quote_name(tblname) + '(' + ','.join([quote_name(name) for name in column_names]) +
				') VALUES (' + ','.join(['?'] * len(columns)) + ')')

			self.connect()
			try:
				if withtruncate:
					self.dbconn.execute('DELETE FROM ' + quote_name(tblname))
				self.dbconn.executemany(insert_sql,rows())
				self.commit()
			except BaseException: # includes Ctrl+C
				self.dbconn.rollback()
				raise
			finally:
				self.close_after_use()

	def does_table_exist(self,tblname):
		sql = """
		SELECT count(*)
		FROM sqlite_master
		WHERE type in ('table','view') and lower(name) = lower(?)
		"""
		return self.queryone(sql,(tblname,)) > 0

	def close(self):
		if self.dbconn:
			self.dbconn.close()
			self.dbconn = None

	def close_after_use(self):
		"""Close between calls so the file isn't held open. An in-memory database would be lost."""
		if self.db_conn_dets.DB_NAME != ':memory:':
			self.close()

	def ask_for_database_details(self):
		self.db_conn_dets.DB_NAME = input('DB_NAME (local_sqlite_db): ') or 'local_sqlite_db'

	def chk_conn(self):
		try:
			self.dbconn.cursor()
			return True
		except (AttributeError, sqlite3.Error): # not connected, or closed
			return False

	def connect(self):
		connects_entered = False

		if self.db_conn_dets.DB_NAME == '':
			self.ask_for_database_details()
			connects_entered = True

		try:

			if not self.chk_conn():
				self.dbconn = sqlite3.connect(self.db_conn_dets.DB_NAME)

				if connects_entered:
					user_response_to_save = input('Save this connection locally? (y/n) :')
					# only if successful connect after user prompted and got Y do we save the name
					if user_response_to_save.upper()[:1] == 'Y':
						self.saveConnectionDefaults(self.db_conn_dets.DB_NAME)

		except Exception as e:
			if self.db_conn_dets.settings_loaded_from_file and os.path.exists('.schemawiz_config3'):
				os.remove('.schemawiz_config3')

			raise Exception('Cannot open ' + self.db_conn_dets.DB_NAME + ': ' + str(e)) from e

	def query(self,qry,params=()):
		"""Run a query and return all the rows. Pass values for ? placeholders in params."""
		self.connect()
		try:
			self.all_rows_of_data = disconnected_cursor(self.dbconn.execute(qry,params))
			self.commit() # for statements that also change data, such as INSERT ... RETURNING
		finally:
			self.close_after_use()

		self.rowcount = self.all_rows_of_data.rowcount
		self.colcount = self.all_rows_of_data.colcount
		self.column_names = self.all_rows_of_data.column_names
		return self.all_rows_of_data

	def commit(self):
		if self.chk_conn():
			self.dbconn.commit()

	def execute(self,qry,params=()):
		"""Run a statement and commit it. Pass values for ? placeholders in params."""
		try:
			begin_at = time.time() * 1000
			self.connect()
			try:
				self.dbconn.execute(qry,params)
				self.commit()
			finally:
				self.close_after_use()
			end_at = time.time() * 1000
			self.logquery(qry,end_at - begin_at)
		except Exception as e:
			raise Exception("SQL ERROR:\n\n" + str(e)) from e

	def queryone(self,select_one_fld,params=()):
		"""Return the first value of the first row, or None if there are no rows."""
		try:
			for row in self.query(select_one_fld,params):
				return row[0]

		except Exception as e:
			raise Exception("SQL ERROR:\n\n" + str(e)) from e

if __name__ == '__main__':
	main()

