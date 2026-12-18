"""Aula 20: conexao com o MySQL Server por variaveis locais."""
import os
from pathlib import Path
 
import mysql.connector
from dotenv import load_dotenv
 
RAIZ = Path(__file__).resolve().parent
load_dotenv(RAIZ / '.env')
 
 # ja editei Rafael
def conectar():
    return mysql.connector.connect(
        host=os.getenv('MYSQL_HOST', '127.0.0.1'),
        port=int(os.getenv('MYSQL_PORT', '3306')),
        user=os.getenv('MYSQL_USER'),
        password=os.getenv('MYSQL_PASSWORD'),
        database=os.getenv('MYSQL_DATABASE', 'loja_ponto_certo'),
        connection_timeout=5,
    )

if __name__ == '__main__':
    conexao = conectar()
    try:
        print('MySQL conectado:', conexao.is_connected())
    finally:
        conexao.close()
