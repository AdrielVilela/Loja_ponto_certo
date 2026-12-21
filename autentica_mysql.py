import random  # para gerar o aleatório do token
import string
import mysql.connector
from banco import conectar # puxando as props do banco.py

def token_gen() -> str: # função que gera o token de uma combinação de 6 caracteres 6x6 com indicio de retorno -> str em cadeia de caracteres
    caracteres = string.ascii_uppercase + string.digits # essa variavel vai receber uma mescla de digitos e caracteres de A-Z
    return "".join(random.choices(caracteres, k=6)) # junta tudo permitindo Caracteres repetidos passando o parametro = 6



# listagem de niveis


def listar_niveis() -> list[dict]:
    conexao = conectar()
    try:
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id, nome FROM niveis_acesso ORDER BY id"
            )
            return cursor.fetchall()
        finally:
            cursor.close()
    finally:
        conexao.close()

#################################

# Verifica se o usuário e a senha conferem e já traz o nome do nível de acesso (via JOIN)
def verificar_login(usuario: str, senha: str) -> dict | None:
    conexao = conectar() # abre conexão com o banco loja_ponto_certo usando o banco.py
    try:
        cursor = conexao.cursor(dictionary=True) # cursor que retorna colunas como dicionário (ex.: linha["nivel"])
        try:
            cursor.execute(
                """SELECT u.id, u.usuario, n.nome AS nivel, u.loja_id,
                          l.nome AS loja_nome
                   FROM usuarios AS u
                   JOIN niveis_acesso AS n ON n.id = u.nivel_id
                   LEFT JOIN lojas AS l ON l.id = u.loja_id
                   WHERE u.usuario = %s AND u.senha = %s
                   LIMIT 1""", # busca no máximo 1 registro correspondente ao par usuário + senha
                (usuario.strip(), senha), # remove espaços extras do usuário e protege contra SQL injection
            )
            return cursor.fetchone() # retorna o dicionário do usuário (com 'nivel') ou None se não achar
        finally:
            cursor.close() # garante o fechamento do cursor mesmo se houver erro
    finally:
        conexao.close() # garante o fechamento da conexão com o MySQL





########################################### cadastro de usuario


def novo_usuario(
    usuario: str,
    senha: str,
    nivel_id: int,
    loja_id: int,
) -> bool:
    nome_usuario = usuario.strip()
    if not nome_usuario or not senha:
        raise ValueError("Usuário e senha são obrigatórios")

    conexao = conectar()
    try:
        cursor = conexao.cursor()
        try:
            cursor.execute(
                """INSERT INTO usuarios (usuario, senha, nivel_id, loja_id)
                   VALUES (%s, %s, %s, %s)""",
                (nome_usuario, senha, nivel_id, loja_id),
            )
            conexao.commit()
            return cursor.rowcount > 0
        except mysql.connector.IntegrityError as erro:
            conexao.rollback()
            if erro.errno == 1062:
                raise ValueError("Usuário já cadastrado") from erro
            if erro.errno == 1452:
                raise ValueError("Loja ou nível de acesso inválido") from erro
            raise
        except Exception:
            conexao.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conexao.close()


#######################Recuperação de Senha ###########################
# aqui é importante devido ao fato que a recuperação é um UPDATE na tabela usuarios em caso de perda de senha
# e temos que dar o minimo de segurança possível
def criar_token_recuperacao(usuario: str) -> str | None: # complemento de função gerar token
    token = token_gen() # função chamada
    conexao = conectar() # nova conexao
    try:
        cursor = conexao.cursor()
        try:
            cursor.execute( # grava o token de recuperação para o usuário informado
                """UPDATE usuarios
                   SET token_recuperacao = %s
                   WHERE usuario = %s""",
                (token, usuario.strip()), 
            )
            conexao.commit() # ao contrario do rollback , confirma a transação  síncrona
            if cursor.rowcount == 0: # sem linha atualizada (no user found)
                return None # Sem token válido para retornar
            return token # ← retorna o token gerado
        except Exception:
            conexao.rollback() # caso tenha algum erro desfaz alterações pendentes
            raise # relança o erro para quem chamou a função
        finally:
            cursor.close()
    finally:
        conexao.close()


########## Bloco de redefinição de Senha

def redefinir_senha(usuario: str, token: str, nova_senha: str) -> bool:
    conexao = conectar()
    try:
        cursor = conexao.cursor(dictionary=True)
        try:
            cursor.execute(
                """SELECT id FROM usuarios
                   WHERE usuario = %s AND token_recuperacao = %s
                   LIMIT 1""",
                (usuario.strip(), token.strip().upper()),
            )
            if cursor.fetchone() is None: # gera retorno false se usario + token nao der pair
                return False # assim fechando a função com false

            cursor.execute( # se o token for valido
                """UPDATE usuarios
                   SET senha = %s, token_recuperacao = NULL
                   WHERE usuario = %s""",
                (nova_senha, usuario.strip()), # senha substituida
            )
            conexao.commit() # salvou
            return True # deu retorno (desejado) para a função
        except Exception:
            conexao.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conexao.close()

# Excluir um usuário somente se For Administrador
def excluir_usuario(usuario_id: int, solicitante_usuario: str, solicitante_senha: str) -> bool:
    nome_solicitante = solicitante_usuario.strip()
    if not nome_solicitante or not solicitante_senha:
        raise ValueError("Credenciais do administrador são obrigatórias")

    conexao = conectar()
    try:
        cursor = conexao.cursor(dictionary=True)
        try:
            # Verifica quem  o nível dele de usuário
            cursor.execute(
                """SELECT u.id, u.usuario, n.nome AS nivel
                   FROM usuarios AS u
                   JOIN niveis_acesso AS n ON n.id = u.nivel_id
                   WHERE u.usuario = %s AND u.senha = %s
                   LIMIT 1""",
                (nome_solicitante, solicitante_senha),
            )
            admin = cursor.fetchone()
            if admin is None:
                raise PermissionError("Administrador não autenticado")

            if str(admin["nivel"]).strip().lower() != "administrador":
                raise PermissionError("Apenas Administrador pode excluir usuários")

            if int(admin["id"]) == int(usuario_id):
                raise ValueError("O administrador não pode excluir a própria conta")

            cursor.execute(
                "DELETE FROM usuarios WHERE id = %s",
                (usuario_id,),
            )
            conexao.commit()
            return cursor.rowcount > 0
        except Exception:
            conexao.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conexao.close()