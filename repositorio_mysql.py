import mysql.connector
 
from banco import conectar
from categoria import Categoria
from produto import Produto
 
SQL_LISTA = """
SELECT p.codigo, p.nome, p.preco, p.quantidade,
       p.categoria_codigo, c.nome AS categoria_nome
FROM produtos AS p
JOIN categorias AS c
  ON c.codigo = p.categoria_codigo
"""
 
class RepositorioMySQL:
    pass

    @staticmethod
    def _produto_da_linha(linha):
        categoria = Categoria(
                int(linha['categoria_codigo']),
                linha['categoria_nome'],
        )
        return Produto(
                linha['nome'],
                float(linha['preco']),
                int(linha['quantidade']),
                int(linha['codigo']),
                categoria,
            )

    def listar(self):
            conexao = conectar()
            try:
                cursor = conexao.cursor(dictionary=True)
                try:
                    cursor.execute(SQL_LISTA + ' ORDER BY p.codigo')
                    linhas = cursor.fetchall()
                    return [self._produto_da_linha(linha) for linha in linhas]
                finally:
                    cursor.close()
            finally:
                conexao.close()
 
    def buscar(self, codigo):
            conexao = conectar()
            try:
                cursor = conexao.cursor(dictionary=True)
                try:
                    cursor.execute(
                        SQL_LISTA + ' WHERE p.codigo = %s',   (codigo,),
                    )
                    linha = cursor.fetchone()
                finally:
                    cursor.close()
            finally:
                conexao.close()
            if linha is None:
                raise ValueError('Produto não encontrado')
            return self._produto_da_linha(linha)

    def _gravar(self, sql, valores):
        conexao = conectar()
        try:
            cursor = conexao.cursor()
            try:
                cursor.execute(sql, valores)
                conexao.commit()
                return cursor.rowcount
            except Exception:
                conexao.rollback()
                raise
            finally:
                cursor.close()
        finally:
            conexao.close()

    def cadastrar(self, produto):
        try:
            self._gravar(
            """INSERT INTO produtos
               (codigo, nome, preco, quantidade, categoria_codigo)
               VALUES (%s, %s, %s, %s, %s)""",
            (
                produto.codigo,
                produto.nome,
                produto.preco,
                produto.quantidade,
                produto.categoria.codigo,
            ),
        )

        except mysql.connector.IntegrityError as erro:
            if erro.errno == 1062:
                raise ValueError('Código ou nome já cadastrado') from erro
        raise

        return produto

    def atualizar(self, produto):
        self.buscar(produto.codigo)
        try:
            self._gravar(
                """UPDATE produtos
                   SET nome = %s, preco = %s, quantidade = %s,
                       categoria_codigo = %s
                   WHERE codigo = %s""",
                (
                    produto.nome, produto.preco, produto.quantidade,
                    produto.categoria.codigo, produto.codigo,
                ),
            )
        except mysql.connector.IntegrityError as erro:
            if erro.errno == 1062:
                raise ValueError('Nome já cadastrado') from erro
            raise
        return produto

    def remover(self, codigo):
        produto = self.buscar(codigo)
        self._gravar(
            'DELETE FROM produtos WHERE codigo = %s',
            (codigo,),
        )
        return produto
        
    def nome_ja_existe(self, nome, ignorar_codigo=None):
        conexao = conectar()
        try:
            cursor = conexao.cursor()
            try:
                cursor.execute(
                    """SELECT 1 FROM produtos
                       WHERE TRIM(nome) = %s
                       AND (%s IS NULL OR codigo <> %s)
                       LIMIT 1""",
                    (nome.strip(), ignorar_codigo, ignorar_codigo),
                )
                return cursor.fetchone() is not None
            finally:
                cursor.close()
        finally:
            conexao.close()