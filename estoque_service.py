class EstoqueService:
    def __init__(self):
        self.produtos = {}

    def cadastrar(self, produto):
        if produto.codigo in self.produtos:
            raise ValueError("Código já cadastrado")
        self.produtos[produto.codigo] = produto
        return produto

    def buscar(self, codigo):
        if codigo not in self.produtos:
            raise ValueError("Produto não encontrado")
        return self.produtos[codigo]

    def listar(self):
        return list(self.produtos.values())

    def remover(self, codigo):
        if codigo not in self.produtos:
            raise ValueError("Produto não encontrado")
        return self.produtos.pop(codigo)

    def atualizar_preco(self, codigo, novo_preco):
        produto = self.buscar(codigo)
        produto.preco = novo_preco
        return produto

    def atualizar(self, produto):
        if produto.codigo not in self.produtos:
            raise ValueError("Produto não encontrado")
        self.produtos[produto.codigo] = produto
        return produto

    def nome_ja_existe(self, nome, ignorar_codigo=None):
        normalizado = nome.strip().casefold()
        return any(
            p.nome.strip().casefold() == normalizado
            and p.codigo != ignorar_codigo
            for p in self.produtos.values()
        )