from produto import Produto
from categoria import Categoria
from estoque_service import EstoqueService 

def ler_inteiro(mensagem):
    return int(input(mensagem).strip())


def ler_preco(mensagem):
    return float(input(mensagem).strip().replace(",", "."))


def mostrar_menu():
    print("\n=== LOJA PONTO CERTO ===")
    print("1 - Cadastrar produto")
    print("2 - Listar produtos")
    print("3 - Consultar produto por código")
    print("4 - Entrada de estoque")
    print("5 - Saída de estoque")
    print("6 - Remover produto")
    print("7 - Valor total do estoque (extra)")
    print("0 - Sair")


def cadastrar_produto(estoque, categorias):
    codigo = ler_inteiro("Código: ")
    nome = input("Nome: ").strip()
    if not nome:
        raise ValueError("O nome não pode ficar vazio")
    preco = ler_preco("Preço: ")
    quantidade = ler_inteiro("Quantidade inicial: ")

    print("Categorias disponíveis:")
    for categoria in categorias:
        print(f"{categoria.codigo} - {categoria.nome}")

    codigo_categoria = ler_inteiro("Código da categoria: ")
    categoria = next(
        (c for c in categorias if c.codigo == codigo_categoria), None
    )
    if categoria is None:
        raise ValueError("Categoria não encontrada")

    produto = Produto(nome, preco, quantidade, codigo, categoria)
    estoque.cadastrar(produto)
    print("Produto cadastrado com sucesso!")


def listar_produtos(estoque):
    produtos = estoque.listar()
    if not produtos:
        print("Nenhum produto cadastrado.")
        return

    for produto in produtos:
        print(
            f"\n{produto.codigo} | {produto.nome} | "
            f"{produto.categoria.nome} | "
            f"R$ {produto.preco:.2f} | {produto.quantidade} un."
        )


def consultar_produto(estoque):
    codigo = ler_inteiro("Código: ")
    produto = estoque.buscar(codigo)
    print("Nome:", produto.nome)
    print("Categoria:", produto.categoria.nome)
    print(f"Preço: R$ {produto.preco:.2f}")
    print("Estoque:", produto.quantidade)


def movimentar(estoque, entrada):
    codigo = ler_inteiro("Código: ")
    quantidade = ler_inteiro("Quantidade: ")
    produto = estoque.buscar(codigo)
    if entrada:
        produto.adicionar_estoque(quantidade)
    else:
        produto.retirar_estoque(quantidade)
    print(f"Novo saldo de {produto.nome}: {produto.quantidade}")


def remover_produto(estoque):
    codigo = ler_inteiro("Código para remover: ")
    produto = estoque.remover(codigo)
    print("Produto removido:", produto.nome)


def exibir_valor_total(estoque):
    total = sum(p.valor_total() for p in estoque.listar())
    print(f"Valor total em estoque: R$ {total:.2f}")


def executar():
    estoque = EstoqueService()
    categorias = [
        Categoria(1, "Papelaria"),
        Categoria(2, "Informática"),
        Categoria(3, "bagagem")
    ]

    while True:
        mostrar_menu()
        try:
            opcao = input("Escolha: ").strip()
            if opcao == "0":
                print("Até a próxima!")
                break
            elif opcao == "1":
                cadastrar_produto(estoque, categorias)
            elif opcao == "2":
                listar_produtos(estoque)
            elif opcao == "3":
                consultar_produto(estoque)
            elif opcao == "4":
                movimentar(estoque, entrada=True)
            elif opcao == "5":
                movimentar(estoque, entrada=False)
            elif opcao == "6":
                remover_produto(estoque)
            elif opcao == "7":
                exibir_valor_total(estoque)
            else:
                print("Opção inválida.")
        except ValueError as erro:
            print("Não foi possível concluir:", erro)
        except (EOFError, KeyboardInterrupt):
            print("\nPrograma encerrado.")
            break


if __name__ == "__main__":
    executar()