import secrets
import time
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response, status
from pydantic import BaseModel, Field, field_validator

from categoria import Categoria
from produto import Produto
#from estoque_service import EstoqueService
from repositorio_mysql import RepositorioMySQL
from autentica_mysql import (
    criar_token_recuperacao,
    garantir_conta_administradora,
    listar_niveis,
    novo_usuario,
    redefinir_senha,
    verificar_login,
)

from pathlib import Path
from fastapi.staticfiles import StaticFiles
 

@asynccontextmanager
async def lifespan(_: FastAPI):
    garantir_conta_administradora("ContaADM", "123456")
    yield


app = FastAPI(title="Loja Ponto Certo", lifespan=lifespan)
app.state.sessoes = {}
COOKIE_SESSAO = "loja_sessao"
DURACAO_SESSAO = 8 * 60 * 60


def usuario_autenticado(request: Request) -> dict:
    token = request.cookies.get(COOKIE_SESSAO)
    sessao = app.state.sessoes.get(token)
    if sessao is None or sessao["expira_em"] <= time.time():
        if token:
            app.state.sessoes.pop(token, None)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Faça login para continuar.",
        )
    return sessao["usuario"]


def exigir_gerente_ou_administrador(
    usuario: dict = Depends(usuario_autenticado),
) -> dict:
    nivel = str(usuario.get("nivel", "")).strip().casefold()
    if nivel not in {"gerente", "administrador"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seu nível de acesso não permite esta operação.",
        )
    return usuario


def exigir_administrador(
    usuario: dict = Depends(usuario_autenticado),
) -> dict:
    if str(usuario.get("nivel", "")).strip().casefold() != "administrador":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Somente um administrador pode gerenciar a rede de lojas.",
        )
    return usuario


def obter_loja_autorizada(
    usuario: dict,
    loja_solicitada: int | None = None,
    *,
    permitir_todas: bool = False,
) -> int | None:
    if str(usuario.get("nivel", "")).strip().casefold() == "administrador":
        if loja_solicitada is None:
            if permitir_todas:
                return None
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selecione uma loja para esta operação.",
            )
        if estoque.buscar_loja(loja_solicitada) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Loja não encontrada.",
            )
        return loja_solicitada

    loja_id = usuario.get("loja_id")
    if loja_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Sua conta não está vinculada a uma loja.",
        )
    loja_id = int(loja_id)
    if loja_solicitada is not None and loja_solicitada != loja_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você só pode acessar os dados da sua loja.",
        )
    return loja_id


def obter_lojas_autorizadas(
    usuario: dict,
    lojas_solicitadas: list[int] | None,
) -> list[int] | None:
    nivel = str(usuario.get("nivel", "")).strip().casefold()
    if nivel == "administrador":
        if lojas_solicitadas is None:
            return None
        lojas = sorted(set(lojas_solicitadas))
        for loja_id in lojas:
            if estoque.buscar_loja(loja_id) is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Loja não encontrada.",
                )
        return lojas

    loja_id = obter_loja_autorizada(usuario)
    if lojas_solicitadas is not None and any(
        solicitada != loja_id for solicitada in lojas_solicitadas
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você só pode acessar os dados da sua loja.",
        )
    return [loja_id]

class RecuperacaoEntrada(BaseModel):
    usuario: str


class RedefinirSenhaEntrada(BaseModel):
    usuario: str
    token: str
    nova_senha: str = Field(min_length=4, max_length=255)



class CredenciaisUsuario(BaseModel):
    usuario: str = Field(min_length=1, max_length=100)
    senha: str = Field(min_length=4, max_length=255)

    @field_validator("usuario")
    @classmethod
    def validar_usuario(cls, valor: str) -> str:
        usuario = valor.strip()
        if not usuario:
            raise ValueError("Usuário não pode ficar vazio")
        return usuario


class UsuarioCadastro(CredenciaisUsuario):
    nivel_id: int = Field(gt=0)
    loja_id: int = Field(gt=0)


class LojaCadastro(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    localizacao: str = Field(min_length=2, max_length=180)

    @field_validator("nome", "localizacao")
    @classmethod
    def validar_texto_loja(cls, valor: str) -> str:
        texto = valor.strip()
        if len(texto) < 2:
            raise ValueError("Informe um nome e uma localização válidos")
        return texto


class ProdutoDados(BaseModel):
    nome: str
    preco: float = Field(gt=0)
    quantidade: int = Field(ge=0)
    categoria_codigo: int = Field(gt=0)
    loja_id: int | None = Field(default=None, gt=0)
    @field_validator("nome")
    @classmethod
    def validar_nome(cls, valor: str) -> str:
        nome = valor.strip()
        if len(nome) < 2:
            raise ValueError("Nome precisa de pelo menos 2 caracteres")
        return nome    

class ProdutoAtualizacao(ProdutoDados):
   pass


class ProdutoEntrada(ProdutoDados):
    codigo: int = Field(gt=0)
   

# Criação do serviço e das categorias
estoque = RepositorioMySQL()
papelaria = Categoria(1, "Papelaria")
informatica = Categoria(2, "Informática")

categorias = {
    1: papelaria,
    2: informatica
}
 
# Transforma o objeto Produto em um dicionário
# com informações que o FastAPI pode enviar como JSON.
def produto_para_dict(produto):
    return {
        "id": produto.produto_id,
        "codigo": produto.codigo,
        "nome": produto.nome,
        "preco": produto.preco,
        "quantidade": produto.quantidade,
        "categoria": produto.categoria.nome,
        "categoria_codigo": produto.categoria.codigo,
        "loja_id": produto.loja_id,
        "loja": produto.loja_nome,
    }

@app.get("/")
def inicio():
    return {"mensagem": "Loja Ponto Certo online"}
 
@app.get("/saude")
def verificar_saude():
    return {"status": "ok", "sistema": "Ponto Certo"}
 
@app.get("/sobre")
def sobre():
    return {
        "loja": "Loja Ponto Certo",
        "versao": "1.0",
        "desenvolvedor": "Seu nome"
    }

@app.get("/niveis")
def niveis_disponiveis_para_administrador(
    _: dict = Depends(exigir_administrador),
):
    return listar_niveis_acesso()


def listar_niveis_acesso():
    return [
        nivel
        for nivel in listar_niveis()
        if nivel["nome"].strip().casefold() in {"funcionário", "gerente"}
    ]

@app.post("/usuarios", status_code=status.HTTP_201_CREATED)
def cadastrar_usuario(
    dados: UsuarioCadastro,
    _: dict = Depends(exigir_administrador),
):
    niveis_disponiveis = listar_niveis_acesso()
    if not any(int(nivel["id"]) == dados.nivel_id for nivel in niveis_disponiveis):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O administrador só pode criar funcionários ou gerentes.",
        )
    if estoque.buscar_loja(dados.loja_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Loja não encontrada.",
        )

    try:
        novo_usuario(
            dados.usuario,
            dados.senha,
            dados.nivel_id,
            dados.loja_id,
        )
    except ValueError as erro:
        codigo = (
            status.HTTP_409_CONFLICT
            if "já cadastrado" in str(erro).lower()
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(status_code=codigo, detail=str(erro)) from erro

    return {"mensagem": "Usuário cadastrado com sucesso!"}

@app.get("/lojas")
def listar_lojas(usuario: dict = Depends(usuario_autenticado)):
    nivel = str(usuario.get("nivel", "")).strip().casefold()
    if nivel == "administrador":
        return estoque.listar_lojas()

    loja_id = obter_loja_autorizada(usuario)
    loja = estoque.buscar_loja(loja_id)
    if loja is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Loja não encontrada.",
        )
    return [loja]


@app.post("/lojas", status_code=status.HTTP_201_CREATED)
def cadastrar_loja(
    dados: LojaCadastro,
    _: dict = Depends(exigir_administrador),
):
    try:
        loja_id = estoque.criar_loja(dados.nome, dados.localizacao)
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(erro),
        ) from erro
    loja = estoque.buscar_loja(loja_id)
    if loja is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="A loja foi criada, mas não foi possível carregá-la.",
        )
    return loja

@app.post("/login")
def login_usuario(
    dados: CredenciaisUsuario,
    request: Request,
    response: Response,
):
    usuario = verificar_login(dados.usuario, dados.senha)
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuário ou senha inválidos.",
        )

    agora = time.time()
    for token, sessao in list(app.state.sessoes.items()):
        if sessao["expira_em"] <= agora:
            app.state.sessoes.pop(token, None)

    token = secrets.token_urlsafe(32)
    app.state.sessoes[token] = {
        "usuario": usuario,
        "expira_em": agora + DURACAO_SESSAO,
    }
    response.set_cookie(
        COOKIE_SESSAO,
        token,
        max_age=DURACAO_SESSAO,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
        path="/",
    )
    return usuario


@app.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout_usuario(request: Request, response: Response):
    token = request.cookies.get(COOKIE_SESSAO)
    if token:
        app.state.sessoes.pop(token, None)
    response.delete_cookie(COOKIE_SESSAO, path="/")
 
@app.get("/produtos")
def listar_produtos(
    loja_id: list[int] | None = Query(default=None),
    usuario: dict = Depends(usuario_autenticado),
):
    lojas_autorizadas = obter_lojas_autorizadas(usuario, loja_id)
    return [
        produto_para_dict(produto)
        for produto in estoque.listar(lojas_autorizadas)
    ]

@app.post("/produtos", status_code=status.HTTP_201_CREATED)
def cadastrar_produto(
    dados: ProdutoEntrada,
    usuario: dict = Depends(exigir_gerente_ou_administrador),
):
    loja_id = obter_loja_autorizada(usuario, dados.loja_id)
    categoria = categorias.get(dados.categoria_codigo)

    if categoria is None:
        raise HTTPException(
            status_code=400,
            detail="Categoria inválida"
        )

    if estoque.nome_ja_existe(dados.nome, loja_id):
        raise HTTPException(
            status_code=409,
            detail="Nome já cadastrado"
        )

    novo = Produto(
        dados.nome,
        dados.preco,
        dados.quantidade,
        dados.codigo,
        categoria,
        loja_id=loja_id,
    )

    try:
        estoque.cadastrar(novo)
    except ValueError as erro:
        raise HTTPException(
            status_code=409,
            detail=str(erro)
        ) from erro

    loja = estoque.buscar_loja(loja_id)
    novo.loja_nome = loja["nome"]
    return produto_para_dict(novo)


@app.get("/produtos/{produto_id}")
def buscar_produto(
    produto_id: int,
    usuario: dict = Depends(usuario_autenticado),
):
    loja_id = obter_loja_autorizada(usuario, permitir_todas=True)
    try:
        produto = estoque.buscar_por_id(produto_id, loja_id)
    except ValueError as erro:
        raise HTTPException(
            status_code=404,
            detail=str(erro)
        ) from erro
    return produto_para_dict(produto)

@app.put("/produtos/{produto_id}")
def atualizar_produto(
    produto_id: int,
    dados: ProdutoAtualizacao,
    usuario: dict = Depends(usuario_autenticado),
):
    loja_atual = obter_loja_autorizada(usuario, permitir_todas=True)
    try:
        produto_existente = estoque.buscar_por_id(produto_id, loja_atual)
    except ValueError as erro:
        raise HTTPException(
            status_code=404,
            detail=str(erro)
        ) from erro

    if str(usuario.get("nivel", "")).strip().casefold() == "administrador":
        loja_destino = obter_loja_autorizada(
            usuario,
            dados.loja_id or produto_existente.loja_id,
        )
    else:
        loja_destino = obter_loja_autorizada(usuario, dados.loja_id)

    categoria = categorias.get(dados.categoria_codigo)

    if categoria is None:
        raise HTTPException(
            status_code=400,
            detail="Categoria inválida"
        )

    if estoque.nome_ja_existe(
        dados.nome,
        loja_destino,
        ignorar_id=produto_id,
    ):
        raise HTTPException(
            status_code=409,
            detail="Nome já cadastrado"
        )

    atualizado = Produto(
        dados.nome,
        dados.preco,
        dados.quantidade,
        produto_existente.codigo,
        categoria,
        produto_id=produto_id,
        loja_id=loja_destino,
    )

    try:
        estoque.atualizar(atualizado)
    except ValueError as erro:
        raise HTTPException(
            status_code=409,
            detail=str(erro),
        ) from erro

    loja = estoque.buscar_loja(loja_destino)
    atualizado.loja_nome = loja["nome"]

    return produto_para_dict(atualizado)

@app.delete(
    "/produtos/{produto_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def excluir_produto(
    produto_id: int,
    usuario: dict = Depends(exigir_gerente_ou_administrador),
):
    loja_id = obter_loja_autorizada(usuario, permitir_todas=True)
    try:
        estoque.remover_por_id(produto_id, loja_id)
    except ValueError as erro:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(erro)
        ) from erro

@app.get("/categorias")
def listar_categorias():
    return [
        {
            "codigo": categoria.codigo,
            "nome": categoria.nome,
        }
        for categoria in categorias.values()
    ]

@app.get("/resumo")
def resumo_estoque(usuario: dict = Depends(usuario_autenticado)):
    loja_id = obter_loja_autorizada(usuario, permitir_todas=True)
    produtos = estoque.listar(loja_id)
    return {
        "total_produtos": len(produtos),
        "total_unidades": sum(p.quantidade for p in produtos),
        "valor_total": round(
            sum(p.valor_total() for p in produtos), 2
        ),
    }

@app.post("/recuperar-senha")
def recuperar_senha(dados: RecuperacaoEntrada):
    token = criar_token_recuperacao(dados.usuario)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuário não encontrado",
        )
    return {
        "mensagem": "Token gerado com sucesso",
        "token": token,
    }


@app.post("/redefinir-senha")
def confirmar_redefinicao(dados: RedefinirSenhaEntrada):
    ok = redefinir_senha(dados.usuario, dados.token, dados.nova_senha)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Usuário ou token inválido",
        )
    return {
        "mensagem": "Senha gravada com sucesso! Token autenticado.",
    }


# Disponibilizar a pasta frontend na URL /app/
PASTA_FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
app.mount(
    "/app",
    StaticFiles(directory=str(PASTA_FRONTEND), html=True),
    name="frontend",
)