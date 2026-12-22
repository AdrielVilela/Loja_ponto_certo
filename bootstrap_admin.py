from autentica_mysql import garantir_conta_administradora


USUARIO_ADMINISTRADOR = "ContaADM"
SENHA_ADMINISTRADOR = "123456"


def main() -> None:
    try:
        garantir_conta_administradora(
            USUARIO_ADMINISTRADOR,
            SENHA_ADMINISTRADOR,
        )
    except (RuntimeError, ValueError) as erro:
        raise SystemExit(str(erro)) from erro

    print("Conta ContaADM criada ou atualizada.")


if __name__ == "__main__":
    main()
