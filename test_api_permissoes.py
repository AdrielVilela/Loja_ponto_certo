import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

import api.main as api
from produto import Produto


class EstoqueFalso:
    def __init__(self):
        self.lojas = {
            1: {"id": 1, "nome": "Loja Matriz", "localizacao": "Centro"},
            2: {"id": 2, "nome": "Loja Norte", "localizacao": "Zona Norte"},
        }
        self.produtos = {
            1: self._produto(1, 1, 10.0, 5),
            2: self._produto(2, 2, 12.0, 8),
        }

    @staticmethod
    def _produto(produto_id, loja_id, preco, quantidade):
        return Produto(
            "Produto teste",
            preco,
            quantidade,
            101,
            api.categorias[1],
            produto_id=produto_id,
            loja_id=loja_id,
            loja_nome="Loja Matriz" if loja_id == 1 else "Loja Norte",
        )

    def listar(self, loja_id=None):
        produtos = list(self.produtos.values())
        if loja_id is not None:
            lojas = set(loja_id) if isinstance(loja_id, list) else {loja_id}
            produtos = [p for p in produtos if p.loja_id in lojas]
        return produtos

    def buscar_por_id(self, produto_id, loja_id=None):
        produto = self.produtos.get(produto_id)
        if produto is None or (
            loja_id is not None and produto.loja_id != loja_id
        ):
            raise ValueError("Produto não encontrado")
        return produto

    def nome_ja_existe(self, nome, loja_id, ignorar_id=None):
        return any(
            produto.nome == nome
            and produto.loja_id == loja_id
            and produto.produto_id != ignorar_id
            for produto in self.produtos.values()
        )

    def cadastrar(self, produto):
        produto.produto_id = max(self.produtos, default=0) + 1
        produto.loja_nome = self.lojas[produto.loja_id]["nome"]
        self.produtos[produto.produto_id] = produto
        return produto

    def atualizar(self, produto):
        self.buscar_por_id(produto.produto_id)
        produto.loja_nome = self.lojas[produto.loja_id]["nome"]
        self.produtos[produto.produto_id] = produto
        return produto

    def remover_por_id(self, produto_id, loja_id=None):
        produto = self.buscar_por_id(produto_id, loja_id)
        return self.produtos.pop(produto.produto_id)

    def listar_lojas(self):
        return list(self.lojas.values())

    def buscar_loja(self, loja_id):
        return self.lojas.get(loja_id)

    def criar_loja(self, nome, localizacao):
        loja_id = max(self.lojas) + 1
        self.lojas[loja_id] = {
            "id": loja_id,
            "nome": nome,
            "localizacao": localizacao,
        }
        return loja_id


class PermissoesProdutoTests(unittest.TestCase):
    def setUp(self):
        self.estoque_original = api.estoque
        self.sessoes_originais = api.app.state.sessoes
        api.estoque = EstoqueFalso()
        api.app.state.sessoes = {}
        self.client = TestClient(api.app)

    def tearDown(self):
        self.client.close()
        api.estoque = self.estoque_original
        api.app.state.sessoes = self.sessoes_originais

    def entrar(self, nivel, loja_id=1):
        with patch.object(
            api,
            "verificar_login",
            return_value={
                "id": 1,
                "usuario": "teste",
                "nivel": nivel,
                "loja_id": None if nivel == "Administrador" else loja_id,
                "loja_nome": None if nivel == "Administrador" else "Loja Matriz",
            },
        ):
            resposta = self.client.post(
                "/login",
                json={"usuario": "teste", "senha": "senha123"},
            )
        self.assertEqual(resposta.status_code, 200)

    def test_funcionario_enxerga_e_edita_apenas_a_propria_loja(self):
        self.entrar("Funcionário", loja_id=1)

        resposta = self.client.get("/produtos")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual([p["id"] for p in resposta.json()], [1])
        self.assertEqual(self.client.get("/produtos/2").status_code, 404)
        self.assertEqual(self.client.get("/produtos?loja_id=2").status_code, 403)

        dados = {
            "nome": "Produto atualizado",
            "preco": 12.5,
            "quantidade": 6,
            "categoria_codigo": 1,
        }
        self.assertEqual(
            self.client.put("/produtos/2", json=dados).status_code,
            404,
        )
        self.assertEqual(self.client.put("/produtos/1", json={
            **dados,
            "loja_id": 2,
        }).status_code, 403)

    def test_gerente_pode_gerenciar_apenas_a_loja_vinculada(self):
        self.entrar("Gerente", loja_id=1)
        dados = {
            "codigo": 102,
            "nome": "Produto novo",
            "preco": 15.0,
            "quantidade": 3,
            "categoria_codigo": 1,
        }

        resposta = self.client.post("/produtos", json=dados)
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()["loja_id"], 1)
        self.assertEqual(self.client.delete("/produtos/1").status_code, 204)
        self.assertEqual(self.client.delete("/produtos/2").status_code, 404)

    def test_administrador_enxerga_toda_a_rede_e_filtra_por_loja(self):
        self.entrar("Administrador")

        resposta = self.client.get("/produtos")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual([p["id"] for p in resposta.json()], [1, 2])
        filtrados = self.client.get("/produtos?loja_id=2")
        self.assertEqual([p["id"] for p in filtrados.json()], [2])
        selecionados = self.client.get("/produtos?loja_id=1&loja_id=2")
        self.assertEqual([p["id"] for p in selecionados.json()], [1, 2])
        sem_loja = self.client.get("/produtos?loja_id=999")
        self.assertEqual(sem_loja.status_code, 404)

    def test_administrador_cria_produtos_em_uma_loja_escolhida(self):
        self.entrar("Administrador")
        dados = {
            "codigo": 102,
            "nome": "Produto novo",
            "preco": 15.0,
            "quantidade": 3,
            "categoria_codigo": 1,
            "loja_id": 2,
        }

        resposta = self.client.post("/produtos", json=dados)
        self.assertEqual(resposta.status_code, 201)
        self.assertEqual(resposta.json()["loja_id"], 2)

    def test_operacoes_protegidas_exigem_login(self):
        dados = {
            "nome": "Produto atualizado",
            "preco": 12.5,
            "quantidade": 6,
            "categoria_codigo": 1,
        }
        self.assertEqual(self.client.get("/produtos").status_code, 401)
        self.assertEqual(self.client.get("/lojas").status_code, 401)
        self.assertEqual(self.client.put("/produtos/1", json=dados).status_code, 401)
        self.assertEqual(self.client.delete("/produtos/1").status_code, 401)
        self.assertEqual(
            self.client.post("/usuarios", json={
                "usuario": "novo",
                "senha": "senha123",
                "nivel_id": 1,
                "loja_id": 1,
            }).status_code,
            401,
        )

    def test_logout_revoga_a_sessao(self):
        self.entrar("Funcionário")

        self.assertEqual(self.client.post("/logout").status_code, 204)
        self.assertEqual(self.client.get("/produtos").status_code, 401)

    def test_somente_administrador_pode_criar_lojas_e_contas(self):
        self.entrar("Gerente")
        self.assertEqual(
            self.client.post("/lojas", json={
                "nome": "Loja Sul",
                "localizacao": "Zona Sul",
            }).status_code,
            403,
        )
        self.assertEqual(
            self.client.post("/usuarios", json={
                "usuario": "novo",
                "senha": "senha123",
                "nivel_id": 1,
                "loja_id": 1,
            }).status_code,
            403,
        )

        self.client.post("/logout")
        self.entrar("Administrador")
        loja = self.client.post("/lojas", json={
            "nome": "Loja Sul",
            "localizacao": "Zona Sul",
        })
        self.assertEqual(loja.status_code, 201)
        self.assertEqual(loja.json()["nome"], "Loja Sul")

        with (
            patch.object(api, "listar_niveis", return_value=[
                {"id": 1, "nome": "Funcionário"},
                {"id": 3, "nome": "Gerente"},
            ]),
            patch.object(api, "novo_usuario", return_value=True) as criar_usuario,
        ):
            resposta = self.client.post("/usuarios", json={
                "usuario": "novo",
                "senha": "senha123",
                "nivel_id": 1,
                "loja_id": loja.json()["id"],
            })
        self.assertEqual(resposta.status_code, 201)
        criar_usuario.assert_called_once_with(
            "novo",
            "senha123",
            1,
            loja.json()["id"],
        )

    def test_niveis_de_conta_exigem_administrador(self):
        self.entrar("Funcionário")
        self.assertEqual(self.client.get("/niveis").status_code, 403)

        self.client.post("/logout")
        self.entrar("Administrador")
        with patch.object(api, "listar_niveis", return_value=[
            {"id": 1, "nome": "Funcionário"},
            {"id": 2, "nome": "Administrador"},
            {"id": 3, "nome": "Gerente"},
        ]):
            resposta = self.client.get("/niveis")
        self.assertEqual(
            [nivel["nome"] for nivel in resposta.json()],
            ["Funcionário", "Gerente"],
        )


if __name__ == "__main__":
    unittest.main()
