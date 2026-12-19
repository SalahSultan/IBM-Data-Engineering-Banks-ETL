
# Code for ETL operations on World's Largest Banks

# Importing the required libraries

import requests
from bs4 import BeautifulSoup
import pandas as pd
import numpy as np
import sqlite3
from datetime import datetime


# Task 1: Logging function

def log_progress(message):
    '''This function logs the mentioned message of a given stage
    of the code execution to a log file.'''

    timestamp_format = '%Y-%h-%d-%H:%M:%S'
    now = datetime.now()
    timestamp = now.strftime(timestamp_format)

    with open("code_log.txt", "a") as f:
        f.write(timestamp + ' : ' + message + '\n')


# Task 2: Extraction function
def extract(url, table_attribs):
    '''This function extracts the required information from the website
    and saves it to a dataframe.'''

    page = requests.get(url)
    page.raise_for_status()

    data = BeautifulSoup(page.text, 'lxml')

    tables = data.find_all('table', {'class': 'wikitable'})

    target_table = None

    for table in tables:
        headers = [th.get_text(strip=True)
                   for th in table.find_all('th')]

        if 'Bank name' in headers and any(
            'Market cap' in h for h in headers
        ):
            target_table = table
            break

    if target_table is None:
        raise ValueError("Market capitalization table not found")

    rows = target_table.find_all('tr')

    data_list = []

    for row in rows[1:]:
        cols = row.find_all('td')

        if len(cols) >= 3:
            bank_name = cols[1].get_text(" ", strip=True)
            market_cap = cols[2].get_text(strip=True)

            market_cap = float(
                market_cap.replace(',', '').replace('$', '')
            )

            data_list.append({
                'Name': bank_name,
                'MC_USD_Billion': market_cap
            })

    df = pd.DataFrame(data_list, columns=table_attribs)

    return df



# Task 3: Transformation function

def transform(df, csv_path):
    '''This function accesses the CSV file for exchange rate
    information and adds three currency columns to the dataframe.'''

    exchange_rate = pd.read_csv(csv_path, index_col=0)
    
    exchange_rate = exchange_rate.to_dict()['Rate']

    df['MC_GBP_Billion'] = [
        np.round(x * exchange_rate['GBP'], 2)
        for x in df['MC_USD_Billion']
    ]

    df['MC_EUR_Billion'] = [
        np.round(x * exchange_rate['EUR'], 2)
        for x in df['MC_USD_Billion']
    ]

    df['MC_INR_Billion'] = [
        np.round(x * exchange_rate['INR'], 2)
        for x in df['MC_USD_Billion']
    ]

    return df


# Task 4: Load to CSV function

def load_to_csv(df, output_path):
    '''This function saves the final dataframe as a CSV file.'''

    df.to_csv(output_path, index=False)


# Task 5: Load to database function

def load_to_db(df, sql_connection, table_name):
    '''This function saves the final dataframe to a database table.'''

    df.to_sql(table_name, sql_connection, if_exists='replace', index=False)


# Task 6: Run query function

def run_query(query_statement, sql_connection):
    '''This function runs the SQL query on the database table
    and prints the output.'''

    print(query_statement)
    query_output = pd.read_sql(query_statement, sql_connection)
    print(query_output)


# Main program: Define variables and execute ETL operations

url = 'https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks'

table_attribs = ['Name', 'MC_USD_Billion']

csv_path = './exchange_rate.csv'

output_path = './Largest_banks_data.csv'

db_name = 'Banks.db'

table_name = 'Largest_banks'


# Log the initialization

log_progress('Preliminaries complete. Initiating ETL process')


# Extract data

df = extract(url, table_attribs)

log_progress('Data extraction complete. Initiating Transformation process')


# Transform data

df = transform(df, csv_path)

log_progress('Data transformation complete. Initiating Loading process')


# Load data to CSV

load_to_csv(df, output_path)

log_progress('Data saved to CSV file')


# Connect to SQLite database

sql_connection = sqlite3.connect(db_name)

log_progress('SQL Connection initiated')


# Load data to database

load_to_db(df, sql_connection, table_name)

log_progress('Data loaded to Database as a table. Executing queries')


# Run SQL queries

query_statement = f"SELECT * FROM {table_name}"
run_query(query_statement, sql_connection)

query_statement = f"SELECT AVG(MC_GBP_Billion) FROM {table_name}"
run_query(query_statement, sql_connection)

query_statement = f"SELECT Name FROM {table_name} LIMIT 5"
run_query(query_statement, sql_connection)


# Close database connection

sql_connection.close()

log_progress('Process Complete')
