import mysql.connector
from mysql.connector import pooling

pool = pooling.MySQLConnectionPool(
    pool_name="zero_hunger_pool",
    pool_size=5,
    host="localhost",
    user="root",
    password="4848",        
    database="zero_hunger",
    auth_plugin='mysql_native_password'
)

def get_db_connection():
    return pool.get_connection()
