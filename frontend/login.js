// Elementos principais da interface de autenticação, recuperação, cadastro e sessão
const formLogin = document.querySelector("#form-login");
const painelLogin = document.querySelector("#painel-login");
const painelRecuperacao = document.querySelector("#painel-recuperacao");
const painelCadastro = document.querySelector("#painel-cadastro");
const areaSistema = document.querySelector("#area-sistema");
const sessaoAtiva = document.querySelector("#sessao-ativa");
const identificacao = document.querySelector("#identificacao");
const mensagemLogin = document.querySelector("#mensagem-login");
const mensagemRecuperacao = document.querySelector("#mensagem-recuperacao");
const mensagemCadastro = document.querySelector("#mensagem-cadastro");
const botaoSair = document.querySelector("#sair");

// Elementos do fluxo de recuperação e redefinição de senha por token de 6 caracteres
const btnAbrirRecuperacao = document.querySelector("#abrir-recuperacao");
const btnVoltarLogin = document.querySelector("#voltar-login");
const formGerarToken = document.querySelector("#form-gerar-token");
const formRedefinirSenha = document.querySelector("#form-redefinir-senha");
const areaTokenGerado = document.querySelector("#area-token-gerado");
const tokenExibido = document.querySelector("#token-exibido");
const inputRecToken = document.querySelector("#rec-token");

// Elementos do fluxo de cadastro de novo usuário (usando o botão #btn-cadastrar já existente)
const btnAbrirCadastro = document.querySelector("#btn-cadastrar");
const formCadastro = document.querySelector("#form-cadastro");
const selectCadNivel = document.querySelector("#cad-nivel");
const btnVoltarLoginCadastro = document.querySelector("#voltar-login-cadastro");

// Extrai uma mensagem legível em texto de respostas ou erros do FastAPI (evitando [object Object])
function extrairMensagem(dados, padrao) {
    if (!dados) return padrao;
    if (typeof dados.mensagem === "string") return dados.mensagem;
    if (typeof dados.detail === "string") return dados.detail;
    if (Array.isArray(dados.detail)) {
        return dados.detail.map((item) => item.msg || JSON.stringify(item)).join("; ");
    }
    if (typeof dados.detail === "object" && dados.detail !== null) {
        return dados.detail.msg || dados.detail.mensagem || JSON.stringify(dados.detail);
    }
    return padrao;
}

// Atualiza o texto e a classe visual de status (sucesso, erro ou neutro) de um elemento
function setStatus(elemento, texto, tipo = "") {
    if (!elemento) return;
    elemento.textContent = texto;
    elemento.classList.remove("msg-sucesso", "msg-erro");
    if (tipo) elemento.classList.add(tipo);
}

// Controla qual painel fica visível na tela ('login', 'recuperacao', 'cadastro' ou 'sistema')
function mostrarPainel(qual) {
    if (painelLogin) painelLogin.hidden = qual !== "login";
    if (painelRecuperacao) painelRecuperacao.hidden = qual !== "recuperacao";
    if (painelCadastro) painelCadastro.hidden = qual !== "cadastro";
    if (areaSistema) areaSistema.hidden = qual !== "sistema";
    if (sessaoAtiva) sessaoAtiva.hidden = qual !== "sistema";
}

// Exibe a identificação do usuário logado, abre a área do sistema e notifica o app.js
function entrarNaSessao(dados) {
    if (identificacao) {
        identificacao.textContent = `${dados.nivel} ${dados.usuario} logado`;
    }
    setStatus(mensagemLogin, "");
    mostrarPainel("sistema");
    document.dispatchEvent(new CustomEvent("usuario-logou", { detail: dados }));
}

// Encerra a sessão na tela, limpa o formulário de login e avisa o app.js
function sairDaSessao() {
    if (formLogin) formLogin.reset();
    if (identificacao) identificacao.textContent = "";
    setStatus(mensagemLogin, "");
    mostrarPainel("login");
    document.dispatchEvent(new CustomEvent("usuario-saiu"));
}

// Busca os níveis de acesso no backend (GET /niveis) e preenche o <select> de cadastro
async function carregarNiveisCadastro() {
    if (!selectCadNivel) return;

    setStatus(mensagemCadastro, "Carregando níveis...");
    try {
        const resposta = await fetch("/niveis");
        const niveis = await resposta.json();

        if (!resposta.ok) {
            setStatus(
                mensagemCadastro,
                extrairMensagem(niveis, "Não foi possível carregar os níveis."),
                "msg-erro"
            );
            return;
        }

        // Substitui as opções atuais pelas vindas do banco de dados
        selectCadNivel.replaceChildren();
        if (niveis.length === 0) {
            const opcaoVazia = document.createElement("option");
            opcaoVazia.value = "";
            opcaoVazia.textContent = "Nenhum nível de acesso cadastrado";
            opcaoVazia.disabled = true;
            opcaoVazia.selected = true;
            selectCadNivel.appendChild(opcaoVazia);
            setStatus(
                mensagemCadastro,
                "Nenhum nível de acesso cadastrado. Verifique a configuração do banco de dados.",
                "msg-erro"
            );
            return;
        }

        const instrucao = document.createElement("option");
        instrucao.value = "";
        instrucao.textContent = "Selecione um nível de acesso";
        instrucao.disabled = true;
        instrucao.selected = true;
        selectCadNivel.appendChild(instrucao);

        for (const nivel of niveis) {
            const opcao = document.createElement("option");
            opcao.value = nivel.id ?? nivel.codigo;
            opcao.textContent = nivel.nome;
            selectCadNivel.appendChild(opcao);
        }

        setStatus(mensagemCadastro, "");
    } catch (erro) {
        setStatus(
            mensagemCadastro,
            `Erro ao buscar níveis: ${erro.message}`,
            "msg-erro"
        );
    }
}

// Trata o envio do formulário de login (POST /login)
if (formLogin) {
    formLogin.addEventListener("submit", async (evento) => {
        evento.preventDefault();
        const usuario = document.querySelector("#login-usuario")?.value.trim() || "";
        const senha = document.querySelector("#login-senha")?.value || "";

        setStatus(mensagemLogin, "Entrando...");
        try {
            const resposta = await fetch("/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ usuario, senha }),
            });
            const dados = await resposta.json();

            if (!resposta.ok) {
                setStatus(mensagemLogin, extrairMensagem(dados, "Usuário ou senha inválidos."), "msg-erro");
                return;
            }
            entrarNaSessao(dados);
        } catch (erro) {
            setStatus(mensagemLogin, `Erro de conexão: ${erro.message}`, "msg-erro");
        }
    });
}

// Abre o painel de recuperação de senha a partir da tela de login
if (btnAbrirRecuperacao) {
    btnAbrirRecuperacao.addEventListener("click", () => {
        setStatus(mensagemLogin, "");
        setStatus(mensagemRecuperacao, "");
        if (areaTokenGerado) areaTokenGerado.hidden = true;
        mostrarPainel("recuperacao");
    });
}

// Volta do painel de recuperação de senha para o login
if (btnVoltarLogin) {
    btnVoltarLogin.addEventListener("click", () => {
        setStatus(mensagemRecuperacao, "");
        mostrarPainel("login");
    });
}

// Abre o painel de cadastro ao clicar no botão #btn-cadastrar e carrega os níveis
if (btnAbrirCadastro) {
    btnAbrirCadastro.addEventListener("click", async (evento) => {
        // Evita que o botão dispare o submit do formulário de login caso esteja dentro dele
        evento.preventDefault();

        setStatus(mensagemLogin, "");
        setStatus(mensagemCadastro, "");
        formCadastro?.reset();
        mostrarPainel("cadastro");
        await carregarNiveisCadastro();
    });
}

// Volta do painel de cadastro de usuário para a tela de login
if (btnVoltarLoginCadastro) {
    btnVoltarLoginCadastro.addEventListener("click", () => {
        setStatus(mensagemCadastro, "");
        mostrarPainel("login");
    });
}

// Envia os dados do novo usuário para POST /usuarios
if (formCadastro) {
    formCadastro.addEventListener("submit", async (evento) => {
        // Impede o recarregamento padrão da página ao submeter o cadastro
        evento.preventDefault();

        const usuario = document.querySelector("#cad-usuario")?.value.trim() || "";
        const senha = document.querySelector("#cad-senha")?.value || "";
        const nivel_id = Number(selectCadNivel?.value);

        setStatus(mensagemCadastro, "Cadastrando usuário...");
        try {
            const resposta = await fetch("/usuarios", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ usuario, senha, nivel_id }),
            });
            const dados = await resposta.json();

            if (!resposta.ok) {
                setStatus(
                    mensagemCadastro,
                    extrairMensagem(dados, "Não foi possível cadastrar o usuário."),
                    "msg-erro"
                );
                return;
            }

            // Limpa o formulário após salvar e mantém a lista de níveis pronta para novos cadastros
            formCadastro.reset();
            await carregarNiveisCadastro();
            setStatus(
                mensagemCadastro,
                extrairMensagem(dados, "Usuário cadastrado com sucesso!"),
                "msg-sucesso"
            );
        } catch (erro) {
            setStatus(
                mensagemCadastro,
                `Erro de conexão: ${erro.message}`,
                "msg-erro"
            );
        }
    });
}

// Gera e exibe o token de 6 caracteres para recuperação de senha (POST /recuperar-senha)
if (formGerarToken) {
    formGerarToken.addEventListener("submit", async (evento) => {
        evento.preventDefault();
        const usuario = document.querySelector("#rec-usuario")?.value.trim() || "";

        setStatus(mensagemRecuperacao, "Gerando token...");
        try {
            const resposta = await fetch("/recuperar-senha", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ usuario }),
            });
            const dados = await resposta.json();

            if (!resposta.ok) {
                setStatus(mensagemRecuperacao, extrairMensagem(dados, "Não foi possível gerar o token."), "msg-erro");
                return;
            }

            if (tokenExibido) tokenExibido.textContent = dados.token || "";
            if (areaTokenGerado) areaTokenGerado.hidden = false;
            if (inputRecToken && dados.token) inputRecToken.value = dados.token;
            setStatus(mensagemRecuperacao, "Token de 6 caracteres gerado e salvo no banco.", "msg-sucesso");
        } catch (erro) {
            setStatus(mensagemRecuperacao, `Erro de conexão: ${erro.message}`, "msg-erro");
        }
    });
}

// Trata o envio do formulário para redefinir a senha usando o token de 6 caracteres
if (formRedefinirSenha) {
    formRedefinirSenha.addEventListener("submit", async (evento) => {
        // Impede o recarregamento padrão da página ao enviar o formulário
        evento.preventDefault();

        // Pega o usuário digitado na recuperação (ou no login, como fallback) e remove espaços extras
        const usuario =
            document.querySelector("#rec-usuario")?.value.trim() ||
            document.querySelector("#login-usuario")?.value.trim() ||
            "";

        // Padroniza o token em maiúsculas para bater com o formato gerado
        const token = inputRecToken?.value.trim().toUpperCase() || "";

        // Captura a nova senha digitada pelo usuário
        const nova_senha = document.querySelector("#rec-nova-senha")?.value || "";

        // Avisa na tela que a atualização está em andamento
        setStatus(mensagemRecuperacao, "Salvando nova senha...");

        try {
            // Envia os três campos exigidos pela rota POST /redefinir-senha
            const resposta = await fetch("/redefinir-senha", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ usuario, token, nova_senha }),
            });

            // Converte a resposta JSON da API
            const dados = await resposta.json();

            // Se a API retornou erro (ex.: token inválido ou usuário não encontrado), exibe o aviso
            if (!resposta.ok) {
                setStatus(
                    mensagemRecuperacao,
                    extrairMensagem(dados, "Usuário ou token inválido."),
                    "msg-erro"
                );
                return;
            }

            // Limpa os formulários e esconde a caixa do token após redefinir com sucesso
            formGerarToken?.reset();
            formRedefinirSenha.reset();
            if (areaTokenGerado) areaTokenGerado.hidden = true;

            // Exibe a mensagem de confirmação na tela
            setStatus(
                mensagemRecuperacao,
                extrairMensagem(dados, "Senha gravada com sucesso! Token autenticado."),
                "msg-sucesso"
            );
        } catch (erro) {
            // Trata falhas de rede ou JSON inválido na resposta
            setStatus(
                mensagemRecuperacao,
                `Erro de conexão: ${erro.message}`,
                "msg-erro"
            );
        }
    });
}

// Liga o botão Sair ao encerramento da sessão
if (botaoSair) {
    botaoSair.addEventListener("click", sairDaSessao);
}

// Garante que a página inicie sempre exibindo o painel de login
mostrarPainel("login");