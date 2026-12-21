class Produto:
    def __init__(
        self,
        nome,
        preco,
        quantidade,
        codigo,
        categoria,
        produto_id=None,
        loja_id=None,
        loja_nome=None,
    ):
        self.nome = nome
        self._preco = 0
        self._quantidade = 0
        self.codigo = codigo
        self.categoria = categoria
        self.produto_id = produto_id
        self.loja_id = loja_id
        self.loja_nome = loja_nome
        
        self.preco = preco

        self._validar_quantidade(quantidade)
        self._quantidade = quantidade

    def adicionar_estoque(self, quantidade):
        if quantidade <= 0:
             raise ValueError("Quantidade deve ser positiva")
        self.quantidade += quantidade

    def retirar_estoque(self, quantidade):
        if quantidade <= 0:
            raise ValueError("Quantidade deve ser positiva")
        if quantidade > self._quantidade:
             raise ValueError("Estoque insuficiente")
        self._quantidade -= quantidade

    def valor_total(self):
       return self.preco * self.quantidade

    @property
    def preco(self):
        return self._preco

    @preco.setter
    def preco (self, novo_preco):
        if not isinstance(novo_preco, (int, float)):
            raise ValueError("Preço deve ser numérico!!")
        if novo_preco < 0:
            raise ValueError("Preço não pode ser negativo!!")
        self._preco = float(novo_preco)

    @property
    def quantidade(self):
        return self._quantidade

    def _validar_quantidade(self, valor):
        if type(valor) is not int:
            raise ValueError("A qantidade deve ser um numero inteiro!!")
        if valor < 0:
            raise ValueError("A qantidade não pode ser negativa!!")

    def adicionar_estoque(self, quantidade):
        self._validar_quantidade(quantidade)
        if quantidade == 0:
            raise ValueError("A entrada deve ser maior que zero!")
        self._quantidade += quantidade
        return self._quantidade

    def retirar_estoque(self, quantidade):
        self._validar_quantidade(quantidade)
        if quantidade == 0:
            raise ValueError("A saída deve ser maior que zero!")
        if quantidade > self._quantidade:
            raise ValueError("Estoque insuficiente!")
        self._quantidade -= quantidade
        return self._quantidade

    def valor_total(self):
        return self.preco * self.quantidade
