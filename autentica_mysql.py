import hashlib
import hmac
import random  # para gerar o aleatório do token
import secrets
import string
import mysql.connector
from banco import conectar # puxando as props do banco.py

ALGORITMO_SENHA = "pbkdf2_sha256"
ITERACOES_SENHA = 600_000
ITERACOES_SENHA_MIN = 100_000
ITERACOES_SENHA_MAX = 2_000_000


def _senha_hash(senha: str) -> str:
    sal = secrets.token_bytes(16)
    derivada = hashlib.pbkdf2_hmac(
        "sha256",
        senha.encode("utf-8"),
        sal,
        ITERACOES_SENHA,
    )
    return f"{ALGORITMO_SENHA}${ITERACOES_SENHA}${sal.hex()}${derivada.hex()}"


def _verificar_senha(senha: str, armazenada: str) -> bool:
    if not armazenada.startswith(f"{ALGORITMO_SENHA}$"):
        return hmac.compare_digest(
            armazenada.encode("utf-8"),
            senha.encode("utf-8"),
        )

    try:
        algoritmo, iteracoes_texto, sal_texto, derivada_texto = armazenada.split("$")
        iteracoes = int(iteracoes_texto)
        sal = bytes.fromhex(sal_texto)
        derivada_esperada = bytes.fromhex(derivada_texto)
    except ValueError:
        return False

    if (
        algoritmo != ALGORITMO_SENHA
        or not ITERACOES_SENHA_MIN <= iteracoes <= ITERACOES_SENHA_MAX
        or len(sal) != 16
        or len(derivada_esperada) != 32
    ):
        return False

    derivada = hashlib.pbkdf2_hmac(
        "sha256",
        senha.encode("utf-8"),
        sal,
        iteracoes,
    )
    return hmac.compare_digest(derivada, derivada_esperada)


def _ja_usa_hash(armazenada: str) -> bool:
    return armazenada.startswith(f"{ALGORITMO_SENHA}$")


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
                """SELECT u.id, u.usuario, u.senha, n.nome AS nivel, u.loja_id,
                          l.nome AS loja_nome
                   FROM usuarios AS u
                   JOIN niveis_acesso AS n ON n.id = u.nivel_id
                   LEFT JOIN lojas AS l ON l.id = u.loja_id
                   WHERE u.usuario = %s
                   LIMIT 1""", # busca no máximo 1 registro correspondente ao par usuário + senha
                (usuario.strip(),),
            )
            resultado = cursor.fetchone()
            if resultado is None:
                return None

            senha_armazenada = resultado.pop("senha")
            if not _verificar_senha(senha, senha_armazenada):
                return None

            if not _ja_usa_hash(senha_armazenada):
                cursor.execute(
                    "UPDATE usuarios SET senha = %s WHERE id = %s",
                    (_senha_hash(senha), resultado["id"]),
                )
                conexao.commit()
            return resultado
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
                (nome_usuario, _senha_hash(senha), nivel_id, loja_id),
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


def criar_administrador_inicial(usuario: str, senha: str) -> None:
    nome_usuario = usuario.strip()
    if not nome_usuario or len(nome_usuario) > 100:
        raise ValueError("Informe um usuário válido, com até 100 caracteres")
    if len(senha) < 4 or len(senha) > 255:
        raise ValueError("A senha deve ter entre 4 e 255 caracteres")

    conexao = conectar()
    try:
        cursor = conexao.cursor()
        try:
            cursor.execute(
                "SELECT GET_LOCK(%s, 10)",
                ("loja_ponto_certo_bootstrap_admin",),
            )
            resultado_lock = cursor.fetchone()
            if resultado_lock is None or resultado_lock[0] != 1:
                raise RuntimeError(
                    "Não foi possível obter o bloqueio para criar o administrador."
                )

            cursor.execute(
                """SELECT id FROM niveis_acesso
                   WHERE LOWER(TRIM(nome)) = 'administrador'
                   LIMIT 1"""
            )
            nivel = cursor.fetchone()
            if nivel is None:
                raise RuntimeError(
                    "O nível Administrador não existe; inicialize a estrutura do banco primeiro."
                )
            nivel_id = nivel[0]

            cursor.execute(
                "SELECT id FROM usuarios WHERE nivel_id = %s LIMIT 1",
                (nivel_id,),
            )
            if cursor.fetchone() is not None:
                raise RuntimeError("Já existe uma conta de administrador.")

            cursor.execute(
                """INSERT INTO usuarios (usuario, senha, nivel_id, loja_id)
                   VALUES (%s, %s, %s, NULL)""",
                (nome_usuario, _senha_hash(senha), nivel_id),
            )
            conexao.commit()
        except mysql.connector.IntegrityError as erro:
            conexao.rollback()
            if erro.errno == 1062:
                raise ValueError("Usuário já cadastrado") from erro
            raise
        except Exception:
            conexao.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conexao.close()


def garantir_conta_administradora(usuario: str, senha: str) -> None:
    nome_usuario = usuario.strip()
    if not nome_usuario or len(nome_usuario) > 100:
        raise ValueError("Informe um usuário válido, com até 100 caracteres")
    if len(senha) < 4 or len(senha) > 255:
        raise ValueError("A senha deve ter entre 4 e 255 caracteres")

    conexao = conectar()
    try:
        cursor = conexao.cursor()
        try:
            cursor.execute(
                """SELECT id FROM niveis_acesso
                   WHERE LOWER(TRIM(nome)) = 'administrador'
                   LIMIT 1"""
            )
            nivel = cursor.fetchone()
            if nivel is None:
                raise RuntimeError(
                    "O nível Administrador não existe; inicialize a estrutura do banco primeiro."
                )
            nivel_id = nivel[0]

            cursor.execute(
                "SELECT id FROM usuarios WHERE usuario = %s LIMIT 1",
                (nome_usuario,),
            )
            usuario_existente = cursor.fetchone()

            senha_hash = _senha_hash(senha)
            if usuario_existente is None:
                cursor.execute(
                    """INSERT INTO usuarios (usuario, senha, nivel_id, loja_id)
                       VALUES (%s, %s, %s, NULL)""",
                    (nome_usuario, senha_hash, nivel_id),
                )
            else:
                cursor.execute(
                    """UPDATE usuarios
                       SET senha = %s, nivel_id = %s, loja_id = NULL
                       WHERE id = %s""",
                    (senha_hash, nivel_id, usuario_existente[0]),
                )
            conexao.commit()
        except mysql.connector.IntegrityError as erro:
            conexao.rollback()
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
                (_senha_hash(nova_senha), usuario.strip()), # senha substituida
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
                """SELECT u.id, u.usuario, u.senha, n.nome AS nivel
                   FROM usuarios AS u
                   JOIN niveis_acesso AS n ON n.id = u.nivel_id
                   WHERE u.usuario = %s
                   LIMIT 1""",
                (nome_solicitante,),
            )
            admin = cursor.fetchone()
            if admin is None or not _verificar_senha(
                solicitante_senha,
                admin["senha"],
            ):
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