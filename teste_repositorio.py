"""Teste de leitura - executar da raiz no PowerShell."""
from repositorio_mysql import RepositorioMySQL
 
estoque = RepositorioMySQL()
produtos = estoque.listar()
print('Produtos encontrados:', len(produtos))
for produto in produtos:
    print(produto.codigo, produto.nome, produto.categoria.nome)
 
try:
    produto = estoque.buscar(101)
    print('Busca 101:', produto.nome)
except ValueError as erro:
    print('Produto 101 ausente:', erro)