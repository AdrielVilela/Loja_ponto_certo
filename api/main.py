from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from fastapi import FastAPI
from categoria import Categoria
from produto import Produto
#from estoque_service import EstoqueService
from repositorio_mysql import RepositorioMySQL

from pathlib import Path
from fastapi.staticfiles import StaticFiles
 
app = FastAPI(title="Loja Ponto Certo")

class ProdutoDados(BaseModel):
    nome: str
    preco: float = Field(gt=0)
    quantidade: int = Field(ge=0)
    categoria_codigo: int = Field(gt=0)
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
        "codigo": produto.codigo,
        "nome": produto.nome,
        "preco": produto.preco,
        "quantidade": produto.quantidade,
        "categoria": produto.categoria.nome,
        "categoria_codigo": produto.categoria.codigo,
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
 
# Rota criada na Aula 13
@app.get("/produtos")
def listar_produtos():
    resposta = []
    for produto in estoque.listar():
        resposta.append(produto_para_dict(produto))
    return resposta

@app.post("/produtos", status_code=status.HTTP_201_CREATED)
def cadastrar_produto(dados: ProdutoEntrada):

    categoria = categorias.get(dados.categoria_codigo)

    if categoria is None:
        raise HTTPException(
            status_code=400,
            detail="Categoria inválida"
        )

    # Validação adicionada na Aula 18
    if estoque.nome_ja_existe(dados.nome):
        raise HTTPException(
            status_code=409,
            detail="Nome já cadastrado"
        )

    novo = Produto(
        dados.nome,
        dados.preco,
        dados.quantidade,
        dados.codigo,
        categoria
    )

    try:
        estoque.cadastrar(novo)

    except ValueError as erro:
        raise HTTPException(
            status_code=409,
            detail=str(erro)
        ) from erro

    return produto_para_dict(novo)

@app.get("/produtos/{codigo}")
def buscar_produto(codigo: int):
       try:
        produto = estoque.buscar(codigo)
       except ValueError as erro:
        raise HTTPException(
            status_code=404,
            detail=str(erro)
        ) from erro
       return produto_para_dict(produto)

@app.put("/produtos/{codigo}")
def atualizar_produto(codigo: int, dados: ProdutoAtualizacao):

    # Verifica se o produto existe
    try:
        estoque.buscar(codigo)

    except ValueError as erro:
        raise HTTPException(
            status_code=404,
            detail=str(erro)
        ) from erro

    # Verifica se a categoria existe
    categoria = categorias.get(dados.categoria_codigo)

    if categoria is None:
        raise HTTPException(
            status_code=400,
            detail="Categoria inválida"
        )

    # NOVO: validação da Aula 18
    if estoque.nome_ja_existe(
        dados.nome,
        ignorar_codigo=codigo
    ):
        raise HTTPException(
            status_code=409,
            detail="Nome já cadastrado"
        )

    # Cria o produto com as informações atualizadas
    atualizado = Produto(
        dados.nome,
        dados.preco,
        dados.quantidade,
        codigo,
        categoria
    )

    # Substitui o produto antigo pelo atualizado
    estoque.atualizar(atualizado)

    return produto_para_dict(atualizado)

@app.delete(
    "/produtos/{codigo}",
    status_code=status.HTTP_204_NO_CONTENT
)
def excluir_produto(codigo: int):
    try:
        estoque.remover(codigo)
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
def resumo_estoque():
    produtos = estoque.listar()
    return {
        "total_produtos": len(produtos),
        "total_unidades": sum(p.quantidade for p in produtos),
        "valor_total": round(
            sum(p.valor_total() for p in produtos), 2
        ),
    }

# Disponibilizar a pasta frontend na URL /app/
PASTA_FRONTEND = Path(__file__).resolve().parent.parent / "frontend"
app.mount(
    "/app",
    StaticFiles(directory=str(PASTA_FRONTEND), html=True),
    name="frontend",
)