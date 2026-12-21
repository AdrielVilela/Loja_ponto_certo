import os
from pathlib import Path

from dotenv import load_dotenv

from autentica_mysql import criar_administrador_inicial


def main() -> None:
    load_dotenv(Path(__file__).resolve().parent / ".env")
    usuario = os.getenv("BOOTSTRAP_ADMIN_USERNAME")
    senha = os.getenv("BOOTSTRAP_ADMIN_PASSWORD")
    if usuario is None or senha is None:
        raise SystemExit(
            "Configure BOOTSTRAP_ADMIN_USERNAME e BOOTSTRAP_ADMIN_PASSWORD "
            "como variáveis secretas antes de executar."
        )

    try:
        criar_administrador_inicial(usuario, senha)
    except (RuntimeError, ValueError) as erro:
        raise SystemExit(str(erro)) from erro

    print("Conta de administrador inicial criada.")


if __name__ == "__main__":
    main()
