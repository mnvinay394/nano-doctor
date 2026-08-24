import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'nano_doctor_super_secret_key_1234')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '') # Default XAMPP password is empty
    MYSQL_DB = os.environ.get('MYSQL_DB', 'nano_doctor')
