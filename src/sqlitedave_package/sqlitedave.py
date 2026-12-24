"""
  Dave Skura
  
  File Description:
"""

import os
import sys
from datetime import *
import time
import sqlite3
import csv
from garbledave_package.garbledave import garbledave 

def splitTupleandGroup(k, inputTuple):
		args = [iter(inputTuple)] * k
		return zip(*args)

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
	#mydb.execute(qry)
	
	mydb.load_csv_to_table('servers.csv','servers',True,',')
	#data = mydb.query('SELECT * FROM testcase1')
	#print(str(data.colcount))
	#print(str(data.rowcount))
	#print(str(data.column_names))

	#for row in data:
	#	for i in range(0,data.colcount):
	#		print(row[i])


	#print(mydb.export_query_to_str('SELECT count(*) FROM testcase1'))

	#csvfilename = 'Station.tsv'
	#tblname = 'Station'
	
	#mydb.load_csv_to_table('a.csv','tablea',True,',')
	#mydb.export_table_to_csv(csvfilename,tblname)

class disconnected_cursor:
	def __init__(self,datacursor):
		self.data = []
		self.column_names = []
		inputTuple = ()
		for k in (i[0] for i in datacursor.description):
			self.column_names.append(k)
			col = (k,None,None,None,None,None,None)
			inputTuple += col

		self.description = tuple(splitTupleandGroup(7, inputTuple))
		self.rowcount = 0
		self.colcount = 0
		for row in datacursor:
			self.data.append(row)
			self.rowcount += 1
			self.colcount = len(row)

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
			f = open('.schemawiz_config3','r')
			connectionstrlines = f.read()
			connectionstr = garbledave().ungarbleit(connectionstrlines.splitlines()[0])
			f.close()
			connarr = connectionstr.split(' - ')

			self.DB_NAME			= connarr[0]

			self.settings_loaded_from_file = True

		except:
			#saved connection details not found. using defaults
			self.DB_NAME='' 

	def dbconnectionstr(self):
		return 'Database=' + self.DB_NAME + ';'

	def saveConnectionDefaults(self,DB_NAME=''):

		f = open('.schemawiz_config3','w')
		f.write(garbledave().garbleit(DB_NAME + ' - ' ))
		f.close()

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
		sql = "pragma table_info('" + tablename + "')"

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
			startdy = str(startat.year) + '-' + ('0' + str(startat.month))[-2:] + '-' + str(startat.day)
			starttm = str(startat.hour) + ':' + ('0' + str(startat.minute))[-2:] + ':' + ('0' + str(startat.second))[-2:]
			start_dtm = startdy + ' ' + starttm
			preline = start_dtm + '\nduration=' + str(duration) + '\n'

			log_contents=''
			try:
				f = open('.querylog','r')
				log_contents = f.read()
				f.close()
			except:
				pass

			logs = log_contents.splitlines()
			
			logs.insert(0,preline + logline + '\n ------------ ')
			f = open('.querylog','w+')
			numlines = 0
			for line in logs:
				numlines += 1
				f.write(line + '\n')
				if numlines > self.max_loglines:
					break

			f.close()


	def saveConnectionDefaults(self,DB_NAME):
		self.db_conn_dets.saveConnectionDefaults(DB_NAME)

	def useConnectionDetails(self,DB_NAME):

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
		data = self.query(qry)
		f = ''
		sz = ''
		for k in [i[0] for i in data.description]:
			sz += k + szdelimiter
		f += sz[:-1] + '\n'

		for row in data:
			sz = ''
			for i in range(0,len(data.description)):
				sz += str(row[i])+ szdelimiter

			f += sz[:-1] + '\n'

		return f

	def export_query_to_csv(self, qry, csv_filename, szdelimiter=','):
		"""Export query results to CSV, correctly quoting CSV-special values."""
		data = self.query(qry)

		with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
			writer = csv.writer(f, delimiter=szdelimiter)
			writer.writerow([column[0] for column in data.description])
			writer.writerows(data)

	def export_table_to_csv(self,csvfile,tblname,szdelimiter=','):
		if not self.does_table_exist(tblname):
			raise Exception('Table does not exist.  Create table first')

		self.export_query_to_csv('SELECT * FROM ' + tblname,csvfile,szdelimiter)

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


		#print('\nlines[0] ',lines[0])
		#print('\nlines[1] ',lines[1])
		#print('\nlines[2] ',lines[2])
		#sys.exit(1)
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

	def load_csv_to_table(self, csvfile, tblname, withtruncate=True,
					  szdelimiter=',', fields='', withextrafields=None):
		"""Load CSV rows into an existing SQLite table.

		CSV parsing follows the standard CSV rules, and values are passed to
		SQLite as parameters rather than interpolated into SQL.
		"""
		if not self.does_table_exist(tblname):
			raise Exception('Table does not exist. Create table first')

		if withextrafields is None:
			withextrafields = {}

		self.delimiter = szdelimiter
		table_fields = self.getfielddefs(tblname)
		field_by_name = {field.column_name.lower(): field for field in table_fields}

		with open(csvfile, 'r', newline='', encoding='utf-8-sig') as csv_file:
			reader = csv.reader(csv_file, delimiter=szdelimiter)
			try:
				headers = next(reader)
			except StopIteration:
				return

			if fields:
				insert_fields = [name.strip().strip('"`[]') for name in fields.split(',')]
			else:
				insert_fields = [self.clean_column_name(name.strip()) for name in headers]

			# Extra fields are supplied as a mapping of column name to constant value.
			for extra_field in withextrafields:
				if extra_field not in insert_fields:
					insert_fields.insert(0, extra_field)

			if not insert_fields:
				raise ValueError('CSV file does not contain any columns')

			unknown_fields = [name for name in insert_fields
						  if name.lower() not in field_by_name]
			if unknown_fields:
				raise ValueError('Unknown table column(s): ' + ', '.join(unknown_fields))

			if len(headers) != (len(insert_fields) - len(withextrafields)):
				raise ValueError('CSV column count does not match the insert column count')

			if withtruncate:
				self.execute('DELETE FROM "' + tblname.replace('"', '""') + '"')

			quoted_fields = ', '.join(
				'"' + name.replace('"', '""') + '"' for name in insert_fields
			)
			placeholders = ', '.join('?' for _ in insert_fields)
			insert_sql = (
				'INSERT INTO "' + tblname.replace('"', '""') + '" '
				'(' + quoted_fields + ') VALUES (' + placeholders + ')'
			)

			rows_to_insert = []
			for row_number, row in enumerate(reader, start=2):
				if not row:
					continue
				if len(row) != len(headers):
					raise ValueError(
						'CSV row ' + str(row_number) + ' has ' + str(len(row)) +
						' columns; expected ' + str(len(headers))
					)

				values = [withextrafields[name] for name in withextrafields]
				for field_name, value in zip(
					[name for name in insert_fields if name not in withextrafields],
					row
				):
					if value.strip().lower() in ('none', 'null'):
						values.append(None)
					elif value == '' and field_by_name[field_name.lower()].Need_Quotes != 'QUOTE':
						values.append(None)
					else:
						values.append(value)

				rows_to_insert.append(tuple(values))

			if rows_to_insert:
				if not self.chk_conn():
					self.connect()
				try:
					self.dbconn.executemany(insert_sql, rows_to_insert)
					self.commit()
				finally:
					self.close()

	def does_table_exist(self,tblname):
		self.connect()

		sql = """
		SELECT count(*)
		FROM sqlite_master AS m
		WHERE lower(m.name) = lower('""" + tblname + "')"
		
		if self.queryone(sql) == 0:
			return False
		else:
			return True

	def close(self):
		if self.dbconn:
			self.dbconn.close()

	def ask_for_database_details(self):
		self.db_conn_dets.DB_NAME = input('DB_NAME (local_sqlite_db): ') or 'local_sqlite_db'

	def chk_conn(self):
		try:
			self.dbconn.cursor()
			return True
		except Exception as ex:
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
					# only if successful connect after user prompted and got Y do we save pwd
					if user_response_to_save.upper()[:1] == 'Y':
						self.saveConnectionDefaults(self.db_conn_dets.DB_NAME)

		except Exception as e:
			if self.db_conn_dets.settings_loaded_from_file:
				os.remove('.schemawiz_config3')

			raise Exception(str(e))

	def query(self,qry):
		if not self.chk_conn():
			self.connect()

		self.all_rows_of_data = disconnected_cursor(self.dbconn.execute(qry))
		self.rowcount = self.all_rows_of_data.rowcount
		self.colcount = self.all_rows_of_data.colcount
		self.column_names = self.all_rows_of_data.column_names

		self.close()
		return self.all_rows_of_data

	def commit(self):
		if self.chk_conn():
			self.dbconn.commit()

	def execute(self,qry):
		try:
			print(qry)
			begin_at = time.time() * 1000
			if not self.chk_conn():
				self.connect()
			
			self.dbconn.execute(qry)
			self.commit()
			self.close()
			end_at = time.time() * 1000
			duration = end_at - begin_at
			self.logquery(qry,duration)
		except Exception as e:
			raise Exception("SQL ERROR:\n\n" + str(e))

	def queryone(self,select_one_fld):
		try:
			data = self.query(select_one_fld)
			for row in data:
				return row[0]

		except Exception as e:
			raise Exception("SQL ERROR:\n\n" + str(e))

if __name__ == '__main__':
	
	main()

