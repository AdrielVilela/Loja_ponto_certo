import mysql.connector
 
from banco import conectar
from categoria import Categoria
from produto import Produto
 
SQL_LISTA = """
SELECT p.id, p.loja_id, l.nome AS loja_nome, p.codigo, p.nome,
       p.preco, p.quantidade, p.categoria_codigo,
       c.nome AS categoria_nome
FROM produtos AS p
JOIN categorias AS c
  ON c.codigo = p.categoria_codigo
JOIN lojas AS l
  ON l.id = p.loja_id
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
                produto_id=int(linha['id']),
                loja_id=int(linha['loja_id']),
                loja_nome=linha['loja_nome'],
            )

    def listar(self, loja_id=None):
            conexao = conectar()
            try:
                cursor = conexao.cursor(dictionary=True)
                try:
                    consulta = SQL_LISTA
                    valores = ()
                    if isinstance(loja_id, list):
                        if not loja_id:
                            return []
                        marcadores = ', '.join(['%s'] * len(loja_id))
                        consulta += f' WHERE p.loja_id IN ({marcadores})'
                        valores = tuple(loja_id)
                    elif loja_id is not None:
                        consulta += ' WHERE p.loja_id = %s'
                        valores = (loja_id,)
                    cursor.execute(
                        consulta + ' ORDER BY p.loja_id, p.codigo, p.id',
                        valores,
                    )
                    linhas = cursor.fetchall()
                    return [self._produto_da_linha(linha) for linha in linhas]
                finally:
                    cursor.close()
            finally:
                conexao.close()
 
    def buscar(self, codigo, loja_id=None):
            conexao = conectar()
            try:
                cursor = conexao.cursor(dictionary=True)
                try:
                    consulta = SQL_LISTA + ' WHERE p.codigo = %s'
                    valores = [codigo]
                    if loja_id is not None:
                        consulta += ' AND p.loja_id = %s'
                        valores.append(loja_id)
                    cursor.execute(
                        consulta + ' ORDER BY p.loja_id, p.id LIMIT 1',
                        tuple(valores),
                    )
                    linha = cursor.fetchone()
                finally:
                    cursor.close()
            finally:
                conexao.close()
            if linha is None:
                raise ValueError('Produto não encontrado')
            return self._produto_da_linha(linha)

    def buscar_por_id(self, produto_id, loja_id=None):
            conexao = conectar()
            try:
                cursor = conexao.cursor(dictionary=True)
                try:
                    consulta = SQL_LISTA + ' WHERE p.id = %s'
                    valores = [produto_id]
                    if loja_id is not None:
                        consulta += ' AND p.loja_id = %s'
                        valores.append(loja_id)
                    cursor.execute(
                        consulta,
                        tuple(valores),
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
                return cursor.lastrowid or cursor.rowcount
            except Exception:
                conexao.rollback()
                raise
            finally:
                cursor.close()
        finally:
            conexao.close()

    def cadastrar(self, produto):
        if produto.loja_id is None:
            produto.loja_id = self.loja_principal_id()
        try:
            produto.produto_id = self._gravar(
            """INSERT INTO produtos
               (loja_id, codigo, nome, preco, quantidade, categoria_codigo)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (
                produto.loja_id,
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
        if produto.produto_id is None:
            raise ValueError('Produto não encontrado')
        try:
            self._gravar(
                """UPDATE produtos
                   SET loja_id = %s, codigo = %s, nome = %s, preco = %s,
                       quantidade = %s, categoria_codigo = %s
                   WHERE id = %s""",
                (
                    produto.loja_id, produto.codigo, produto.nome,
                    produto.preco, produto.quantidade,
                    produto.categoria.codigo, produto.produto_id,
                ),
            )
        except mysql.connector.IntegrityError as erro:
            if erro.errno == 1062:
                raise ValueError('Nome já cadastrado') from erro
            raise
        return produto

    def remover(self, codigo):
        produto = self.buscar(codigo)
        return self.remover_por_id(produto.produto_id)

    def remover_por_id(self, produto_id, loja_id=None):
        produto = self.buscar_por_id(produto_id, loja_id)
        self._gravar(
            'DELETE FROM produtos WHERE id = %s AND loja_id = %s',
            (produto_id, produto.loja_id),
        )
        return produto
        
    def nome_ja_existe(self, nome, loja_id, ignorar_id=None):
        conexao = conectar()
        try:
            cursor = conexao.cursor()
            try:
                cursor.execute(
                    """SELECT 1 FROM produtos
                       WHERE loja_id = %s
                       AND TRIM(nome) = %s
                       AND (%s IS NULL OR id <> %s)
                       LIMIT 1""",
                    (loja_id, nome.strip(), ignorar_id, ignorar_id),
                )
                return cursor.fetchone() is not None
            finally:
                cursor.close()
        finally:
            conexao.close()

    def listar_lojas(self):
        conexao = conectar()
        try:
            cursor = conexao.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT id, nome, localizacao FROM lojas ORDER BY nome, id"
                )
                return cursor.fetchall()
            finally:
                cursor.close()
        finally:
            conexao.close()

    def buscar_loja(self, loja_id):
        conexao = conectar()
        try:
            cursor = conexao.cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT id, nome, localizacao FROM lojas WHERE id = %s",
                    (loja_id,),
                )
                return cursor.fetchone()
            finally:
                cursor.close()
        finally:
            conexao.close()

    def criar_loja(self, nome, localizacao):
        try:
            return self._gravar(
                "INSERT INTO lojas (nome, localizacao) VALUES (%s, %s)",
                (nome.strip(), localizacao.strip()),
            )
        except mysql.connector.IntegrityError as erro:
            if erro.errno == 1062:
                raise ValueError(
                    "Já existe uma loja com esse nome e localização"
                ) from erro
            raise

    def loja_principal_id(self):
        conexao = conectar()
        try:
            cursor = conexao.cursor()
            try:
                cursor.execute("SELECT id FROM lojas ORDER BY id LIMIT 1")
                linha = cursor.fetchone()
                if linha is None:
                    raise ValueError("Nenhuma loja cadastrada")
                return int(linha[0])
            finally:
                cursor.close()
        finally:
            conexao.close()