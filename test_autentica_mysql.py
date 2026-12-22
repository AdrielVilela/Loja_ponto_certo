import unittest
from unittest.mock import patch

import autentica_mysql as autentica


class CursorFalso:
    def __init__(self, administrador_existente=False):
        self.administrador_existente = administrador_existente
        self.resultado = None
        self.insercao = None
        self.rowcount = 1

    def execute(self, consulta, parametros=None):
        if "GET_LOCK" in consulta:
            self.resultado = (1,)
        elif "FROM niveis_acesso" in consulta:
            self.resultado = (2,)
        elif "FROM usuarios WHERE nivel_id" in consulta:
            self.resultado = (1,) if self.administrador_existente else None
        elif "FROM usuarios WHERE usuario" in consulta:
            self.resultado = None
        elif "INSERT INTO usuarios" in consulta:
            self.insercao = (consulta, parametros)

    def fetchone(self):
        return self.resultado

    def close(self):
        pass


class ConexaoFalsa:
    def __init__(self, administrador_existente=False):
        self.cursor_falso = CursorFalso(administrador_existente)
        self.confirmada = False
        self.revertida = False
        self.fechada = False

    def cursor(self):
        return self.cursor_falso

    def commit(self):
        self.confirmada = True

    def rollback(self):
        self.revertida = True

    def close(self):
        self.fechada = True


class AutenticacaoTests(unittest.TestCase):
    def test_hash_verifica_senha_sem_armazenar_o_texto_original(self):
        senha = "uma-senha-de-teste"
        armazenada = autentica._senha_hash(senha)

        self.assertNotIn(senha, armazenada)
        self.assertTrue(autentica._verificar_senha(senha, armazenada))
        self.assertFalse(autentica._verificar_senha("senha-incorreta", armazenada))

    def test_hash_invalido_e_rejeitado(self):
        self.assertFalse(
            autentica._verificar_senha(
                "senha",
                "pbkdf2_sha256$99999999999$00$00",
            )
        )

    def test_senha_legada_e_reconhecida_para_migracao_no_login(self):
        senha_legada = "senha-legada-à"
        self.assertTrue(autentica._verificar_senha(senha_legada, senha_legada))
        self.assertFalse(autentica._ja_usa_hash(senha_legada))

    def test_bootstrap_cria_admin_com_senha_hash_e_confirma_transacao(self):
        conexao = ConexaoFalsa()
        with patch.object(autentica, "conectar", return_value=conexao):
            autentica.criar_administrador_inicial("admin", "senha-segura")

        consulta, parametros = conexao.cursor_falso.insercao
        self.assertIn("VALUES (%s, %s, %s, NULL)", consulta)
        self.assertEqual(parametros[0], "admin")
        self.assertTrue(autentica._verificar_senha("senha-segura", parametros[1]))
        self.assertEqual(parametros[2], 2)
        self.assertTrue(conexao.confirmada)
        self.assertTrue(conexao.fechada)

    def test_cadastro_de_usuario_armazena_senha_com_hash(self):
        conexao = ConexaoFalsa()
        with patch.object(autentica, "conectar", return_value=conexao):
            criado = autentica.novo_usuario("novo", "senha-segura", 1, 1)

        _, parametros = conexao.cursor_falso.insercao
        self.assertTrue(criado)
        self.assertTrue(autentica._verificar_senha("senha-segura", parametros[1]))

    def test_bootstrap_nao_cria_segundo_admin(self):
        conexao = ConexaoFalsa(administrador_existente=True)
        with patch.object(autentica, "conectar", return_value=conexao):
            with self.assertRaisesRegex(RuntimeError, "Já existe"):
                autentica.criar_administrador_inicial("admin", "senha-segura")

        self.assertIsNone(conexao.cursor_falso.insercao)
        self.assertTrue(conexao.revertida)
        self.assertTrue(conexao.fechada)

    def test_conta_administradora_fixa_pode_ser_garantida(self):
        conexao = ConexaoFalsa()
        with patch.object(autentica, "conectar", return_value=conexao):
            autentica.garantir_conta_administradora("ContaADM", "123456")

        consulta, parametros = conexao.cursor_falso.insercao
        self.assertIn("INSERT INTO usuarios", consulta)
        self.assertEqual(parametros[0], "ContaADM")
        self.assertTrue(autentica._verificar_senha("123456", parametros[1]))
        self.assertTrue(conexao.confirmada)
        self.assertTrue(conexao.fechada)


if __name__ == "__main__":
    unittest.main()
