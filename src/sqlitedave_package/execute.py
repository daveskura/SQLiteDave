"""
  Dave Skura
  
  File Description:
"""
import os
import sys
from sqlitedave_package.sqlitedave import sqlite_db, text_encoding

def main():
	mydb = sqlite_db()
	if len(sys.argv) == 1: # no parameters
		print('')
		print('usage: ')
		print('py -m sqlitedave_package.execute [query or filename] ') 
		print('-----------')
		mydb.connect()
		print(mydb.dbstr())
		mydb.close()

	else: 
		mydb.connect()
		print(mydb.dbstr())
		parameter = sys.argv[1]
		if os.path.isfile(parameter):
			with open(parameter,'r',encoding=text_encoding(parameter)) as f:
				query = f.read()
		else:
			query = parameter
		
		print(query)
		print('------ ------ ------\n')
		
		try:
			mydb.execute(query)
			print('Success')
		except Exception as e:
			print(str(e))
			sys.exit(1)

		mydb.close()
	
if __name__ == '__main__':
	main()
