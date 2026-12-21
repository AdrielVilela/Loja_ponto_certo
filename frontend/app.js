/* ==========================================
   LOJA PONTO CERTO
   FRONTEND - JAVASCRIPT COMPLETO
========================================== */


// ==========================================
// BLOCO A - ELEMENTOS E VARIÁVEIS
// ==========================================

const form = document.querySelector("#form-produto");
const corpo = document.querySelector("#corpo-produtos");
const mensagem = document.querySelector("#mensagem");
const campoCodigo = document.querySelector("#codigo");
const campoCategoria = document.querySelector("#categoria_codigo");
const campoBusca = document.querySelector("#busca-produtos");
const painelProduto = document.querySelector("#painel-produto");
const atalhoCadastrar = document.querySelector("#atalho-cadastrar");
const areaSistema = document.querySelector("#area-sistema");
const seletorLojas = document.querySelector("#seletor-lojas");
const listaSelecaoLojas = document.querySelector("#lista-selecao-lojas");
const mensagemSelecaoLojas = document.querySelector("#mensagem-selecao-lojas");
const visaoEstoque = document.querySelector("#visao-estoque");
const visaoProdutos = document.querySelector("#visao-produtos");
const visaoAdministracao = document.querySelector("#visao-administracao");
const abaProdutos = document.querySelector('[data-aba="produtos"]');
const abaAdministracao = document.querySelector("#aba-administracao");
const selecionarTodasLojas = document.querySelector("#selecionar-todas-lojas");
const limparLojas = document.querySelector("#limpar-lojas");
const abrirLojasSelecionadas = document.querySelector("#abrir-lojas-selecionadas");
const voltarPainel = document.querySelector("#voltar-painel");
const atalhoTrocarLojas = document.querySelector("#atalho-trocar-lojas");
const resumoSelecaoLojas = document.querySelector("#resumo-selecao-lojas");
const produtoLoja = document.querySelector("#produto-loja");
const campoLojaProduto = document.querySelector("#campo-loja-produto");
const contaLoja = document.querySelector("#nova-conta-loja");
const nivelConta = document.querySelector("#novo-nivel");
const formularioLoja = document.querySelector("#form-loja");
const formularioUsuario = document.querySelector("#form-usuario");
const mensagemLoja = document.querySelector("#mensagem-loja");
const mensagemUsuario = document.querySelector("#mensagem-usuario");
const ordenacaoMobile = document.querySelector("#ordenacao-mobile");
const botoesFiltroStatus = document.querySelectorAll(".filtro-status");
const botaoSalvar = document.querySelector("#salvar");
const botaoCancelar = document.querySelector("#cancelar");
const totalProdutos = document.querySelector("#total-produtos");
const totalUnidades = document.querySelector("#total-unidades");
const valorTotal = document.querySelector("#valor-total");

let produtoIdEmEdicao = null;
let produtosAtuais = [];
let lojasSelecionadas = [];
let lojasDisponiveis = [];
let nivelAtual = "";
let colunaOrdenacao = "codigo";
let ordemOrdenacao = "asc";
let filtroStatus = "todos";
const formatadorMoeda = new Intl.NumberFormat("pt-BR", {
    style: "currency",
    currency: "BRL",
});

function temPermissaoGerenciarProdutos() {
    const nivel = nivelAtual
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .trim()
        .toLowerCase();
    return nivel === "gerente" || nivel === "administrador";
}

function ehAdministrador() {
    return nivelAtual.trim().toLowerCase() === "administrador";
}

function atualizarFormularioPermissoes() {
    const administrador = ehAdministrador();
    const podeGerenciar = temPermissaoGerenciarProdutos();
    const podeEditar = produtoIdEmEdicao !== null;

    painelProduto.hidden = !podeGerenciar && !podeEditar;
    botaoSalvar.hidden = !podeGerenciar && !podeEditar;
    botaoCancelar.hidden = !podeGerenciar && !podeEditar;
    atalhoCadastrar.hidden = !podeGerenciar;
    atalhoTrocarLojas.hidden = !administrador;
    abaProdutos.hidden = !podeGerenciar && !podeEditar;
    abaAdministracao.hidden = !administrador;
    voltarPainel.hidden = !administrador || lojasSelecionadas.length === 0;
    campoLojaProduto.hidden = !administrador;
    produtoLoja.required = administrador;
}


// ==========================================
// BLOCO B - MENSAGENS E COMUNICAÇÃO COM API
// ==========================================

function avisar(texto) {
    mensagem.textContent = texto;
}

function statusFormulario(elemento, texto, sucesso = false) {
    elemento.textContent = texto;
    elemento.classList.toggle("msg-sucesso", sucesso);
    elemento.classList.toggle("msg-erro", Boolean(texto) && !sucesso);
}

async function solicitar(caminho, opcoes = {}) {

    const resposta = await fetch(caminho, opcoes);

    if (resposta.status === 204) {
        return null;
    }

    const dados = await resposta.json();

    if (!resposta.ok) {

        const detalhe = dados.detail;

        const texto = Array.isArray(detalhe)
            ? detalhe.map(item => item.msg).join("; ")
            : (typeof detalhe === "string"
                ? detalhe
                : `HTTP ${resposta.status}`);

        throw new Error(texto);
    }

    return dados;
}


// ==========================================
// BLOCO C - CARREGAR CATEGORIAS
// ==========================================

async function carregarCategorias() {

    const categorias = await solicitar("/categorias");

    campoCategoria.replaceChildren();

    for (const categoria of categorias) {

        const opcao = document.createElement("option");

        opcao.value = categoria.codigo;
        opcao.textContent = categoria.nome;

        campoCategoria.appendChild(opcao);
    }
}

function adicionarOpcao(select, texto, valor, { disabled = false, selected = false } = {}) {
    const opcao = document.createElement("option");
    opcao.value = valor;
    opcao.textContent = texto;
    opcao.disabled = disabled;
    opcao.selected = selected;
    select.appendChild(opcao);
}

async function carregarLojas() {
    const lojas = await solicitar("/lojas");
    lojasDisponiveis = lojas;

    listaSelecaoLojas.replaceChildren();
    for (const loja of lojas) {
        const label = document.createElement("label");
        label.className = "opcao-selecao-loja";
        const checkbox = document.createElement("input");
        checkbox.type = "checkbox";
        checkbox.value = String(loja.id);
        checkbox.checked = lojasSelecionadas.includes(Number(loja.id));
        const texto = document.createElement("span");
        texto.textContent = `${loja.nome} · ${loja.localizacao}`;
        label.append(checkbox, texto);
        listaSelecaoLojas.appendChild(label);
    }

    produtoLoja.replaceChildren();
    contaLoja.replaceChildren();
    adicionarOpcao(produtoLoja, "Selecione uma loja", "", {
        disabled: true,
        selected: true,
    });
    adicionarOpcao(contaLoja, "Selecione uma loja", "", {
        disabled: true,
        selected: true,
    });
    for (const loja of lojas) {
        adicionarOpcao(produtoLoja, `${loja.nome} · ${loja.localizacao}`, loja.id);
        adicionarOpcao(contaLoja, `${loja.nome} · ${loja.localizacao}`, loja.id);
    }
    atualizarResumoLojas();
}

function atualizarResumoLojas() {
    const nomes = lojasSelecionadas
        .map((id) => lojasDisponiveis.find((loja) => Number(loja.id) === id)?.nome)
        .filter(Boolean);
    if (nomes.length) {
        resumoSelecaoLojas.textContent = `Estoque selecionado: ${nomes.join(", ")}`;
    } else if (ehAdministrador()) {
        resumoSelecaoLojas.textContent = "Escolha as lojas para carregar o estoque.";
    } else {
        resumoSelecaoLojas.textContent = "Acompanhe os produtos e o estoque da sua loja.";
    }
}

async function carregarNiveisConta() {
    const niveis = await solicitar("/niveis");
    nivelConta.replaceChildren();
    adicionarOpcao(nivelConta, "Selecione um nível", "", {
        disabled: true,
        selected: true,
    });
    for (const nivel of niveis) {
        adicionarOpcao(nivelConta, nivel.nome, nivel.id);
    }
}


// ==========================================
// BLOCO D - CRIAR CÉLULAS DA TABELA
// ==========================================

function celula(linha, texto) {

    const td = document.createElement("td");

    td.textContent = String(texto);

    linha.appendChild(td);
}

function atualizarResumo(produtos) {
    totalProdutos.textContent = String(produtos.length);
    totalUnidades.textContent = String(
        produtos.reduce((total, produto) => total + Number(produto.quantidade), 0)
    );
    valorTotal.textContent = formatadorMoeda.format(
        produtos.reduce(
            (total, produto) =>
                total + Number(produto.preco) * Number(produto.quantidade),
            0
        )
    );
}

function textoNormalizado(valor) {
    return String(valor)
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase();
}

function renderizarProdutos() {
    const termo = textoNormalizado(campoBusca.value.trim());
    const produtosFiltrados = produtosAtuais
        .filter((produto) => {
            const disponivel = Number(produto.quantidade) > 0;
            const status = disponivel
                ? "Disponível"
                : "Esgotado";
            const correspondeStatus =
                filtroStatus === "todos" ||
                (filtroStatus === "disponivel" && disponivel) ||
                (filtroStatus === "esgotado" && !disponivel);
            return textoNormalizado(
                `${produto.codigo} ${produto.nome} ${produto.categoria} ${produto.loja} ${status}`
            ).includes(termo) && correspondeStatus;
        })
        .sort((a, b) => {
            const valorA = colunaOrdenacao === "status"
                ? (Number(a.quantidade) > 0 ? "Disponível" : "Esgotado")
                : a[colunaOrdenacao];
            const valorB = colunaOrdenacao === "status"
                ? (Number(b.quantidade) > 0 ? "Disponível" : "Esgotado")
                : b[colunaOrdenacao];
            const comparacao =
                typeof valorA === "number" && typeof valorB === "number"
                    ? valorA - valorB
                    : String(valorA).localeCompare(
                        String(valorB),
                        "pt-BR",
                        { numeric: true, sensitivity: "base" }
                    );
            return ordemOrdenacao === "asc" ? comparacao : -comparacao;
        });

    corpo.replaceChildren();

    for (const p of produtosFiltrados) {
        const tr = document.createElement("tr");

        celula(tr, p.codigo);
        celula(tr, p.nome);
        celula(tr, formatadorMoeda.format(Number(p.preco)));
        celula(tr, p.quantidade);
        const celulaStatus = document.createElement("td");
        const statusEstoque = document.createElement("span");
        const disponivel = Number(p.quantidade) > 0;
        statusEstoque.className = disponivel
            ? "estoque-status estoque-disponivel"
            : "estoque-status estoque-esgotado";
        statusEstoque.textContent = disponivel ? "Disponível" : "Esgotado";
        celulaStatus.appendChild(statusEstoque);
        tr.appendChild(celulaStatus);
        celula(tr, p.categoria);
        celula(tr, p.loja);

        const tdAcoes = document.createElement("td");
        const editar = document.createElement("button");

        editar.textContent = "Editar";
        editar.type = "button";
        editar.addEventListener("click", () => iniciarEdicao(p.id));
        tdAcoes.appendChild(editar);

        if (temPermissaoGerenciarProdutos()) {
            const excluir = document.createElement("button");
            excluir.textContent = "Excluir";
            excluir.type = "button";
            excluir.className = "botao-excluir";
            excluir.addEventListener("click", () => excluirProduto(p));
            tdAcoes.appendChild(excluir);
        }

        tr.appendChild(tdAcoes);
        corpo.appendChild(tr);
    }

    if (produtosFiltrados.length === 0) {
        const tr = document.createElement("tr");
        const td = document.createElement("td");
        td.colSpan = 8;
        td.className = "estado-vazio";
        td.textContent = ehAdministrador() && lojasSelecionadas.length === 0
            ? "Selecione ao menos uma loja para exibir o estoque."
            : termo || filtroStatus !== "todos"
            ? "Nenhum produto corresponde à busca ou aos filtros."
            : "Nenhum produto cadastrado.";
        tr.appendChild(td);
        corpo.appendChild(tr);
    }

    avisar(`${produtosFiltrados.length} de ${produtosAtuais.length} produto(s) encontrado(s).`);
}

function atualizarIndicadoresOrdenacao() {
    ordenacaoMobile.value = colunaOrdenacao;
    document.querySelectorAll(".ordenar-coluna").forEach((botao) => {
        const ativo = botao.dataset.campo === colunaOrdenacao;
        const indicador = botao.querySelector(".indicador-ordenacao");
        const cabecalho = botao.closest("th");

        if (ativo) {
            cabecalho.setAttribute(
                "aria-sort",
                ordemOrdenacao === "asc" ? "ascending" : "descending"
            );
            indicador.textContent = ordemOrdenacao === "asc" ? "↑" : "↓";
        } else {
            cabecalho.removeAttribute("aria-sort");
            indicador.textContent = "↕";
        }
    });
}

function rolarPara(elemento) {
    const behavior = window.matchMedia("(prefers-reduced-motion: reduce)").matches
        ? "auto"
        : "smooth";
    elemento.scrollIntoView({ behavior, block: "start" });
}


// ==========================================
// BLOCO E - LISTAR PRODUTOS (GET)
// COM BOTÕES EDITAR E EXCLUIR
// ==========================================

async function carregarProdutos() {

    try {

        const idsSelecionados = ehAdministrador()
            ? lojasSelecionadas.map(String)
            : [];
        if (ehAdministrador() && idsSelecionados.length === 0) {
            produtosAtuais = [];
            atualizarResumo(produtosAtuais);
            renderizarProdutos();
            return;
        }
        const parametros = new URLSearchParams();
        idsSelecionados.forEach((lojaId) => parametros.append("loja_id", lojaId));
        const consulta = parametros.size ? `?${parametros.toString()}` : "";
        produtosAtuais = await solicitar(`/produtos${consulta}`);
        atualizarResumo(produtosAtuais);
        renderizarProdutos();

    } catch (erro) {

        avisar(`Falha na listagem: ${erro.message}`);
    }
}


// ==========================================
// BLOCO F - CANCELAR EDIÇÃO
// ==========================================

function cancelarEdicao() {

    produtoIdEmEdicao = null;

    form.reset();

    campoCodigo.readOnly = false;

    document.querySelector("#titulo-form").textContent =
        "Cadastrar produto";

    document.querySelector("#salvar").textContent =
        "Cadastrar";

    atualizarFormularioPermissoes();
    if (!temPermissaoGerenciarProdutos()) {
        mostrarAba("estoque");
    }
}


// ==========================================
// BLOCO E1 - INICIAR EDIÇÃO
// ==========================================

function iniciarEdicao(produtoId) {

    const p = produtosAtuais.find(
        item => item.id === produtoId
    );

    if (!p) {
        return;
    }

    produtoIdEmEdicao = p.id;

    // PREENCHER OS CAMPOS DO FORMULÁRIO
    campoCodigo.value = p.codigo;
    campoCodigo.readOnly = true;

    document.querySelector("#nome").value = p.nome;
    document.querySelector("#preco").value = p.preco;
    document.querySelector("#quantidade").value = p.quantidade;

    campoCategoria.value = p.categoria_codigo;
    if (ehAdministrador()) {
        produtoLoja.value = String(p.loja_id);
    }

    // ALTERAR TÍTULO E BOTÃO
    document.querySelector("#titulo-form").textContent =
        "Editar produto";

    document.querySelector("#salvar").textContent =
        "Salvar alterações";
    atualizarFormularioPermissoes();
    mostrarAba("produtos");

    // ROLAR ATÉ O FORMULÁRIO
    rolarPara(painelProduto);
}


// ==========================================
// BLOCO D - CADASTRAR E ATUALIZAR
// POST E PUT
// ==========================================

form.addEventListener("submit", async (evento) => {

    evento.preventDefault();

    const dados = {

        nome: document.querySelector("#nome").value.trim(),

        preco: Number(
            document.querySelector("#preco").value
        ),

        quantidade: Number(
            document.querySelector("#quantidade").value
        ),

        categoria_codigo: Number(campoCategoria.value)
    };
    if (ehAdministrador()) {
        dados.loja_id = Number(produtoLoja.value);
    }

    try {

        if (produtoIdEmEdicao === null) {

            // CADASTRAR NOVO PRODUTO - POST
            dados.codigo = Number(campoCodigo.value);

            await solicitar("/produtos", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(dados)
            });
            if (ehAdministrador() && !lojasSelecionadas.includes(dados.loja_id)) {
                lojasSelecionadas.push(dados.loja_id);
                atualizarResumoLojas();
            }

        } else {

            // ATUALIZAR PRODUTO - PUT
            await solicitar(`/produtos/${produtoIdEmEdicao}`, {

                method: "PUT",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(dados)
            });
            if (ehAdministrador() && !lojasSelecionadas.includes(dados.loja_id)) {
                lojasSelecionadas.push(dados.loja_id);
                atualizarResumoLojas();
            }
        }

        // LIMPAR FORMULÁRIO
        cancelarEdicao();

        // ATUALIZAR TABELA
        await carregarProdutos();

    } catch (erro) {

        avisar(`Não foi possível salvar: ${erro.message}`);
    }
});


// ==========================================
// BLOCO F1 - EXCLUIR PRODUTO (DELETE)
// ==========================================

async function excluirProduto(produto) {

    // PEDIR CONFIRMAÇÃO
    if (!confirm(`Excluir o produto ${produto.nome} (código ${produto.codigo}) da loja ${produto.loja}?`)) {
        return;
    }

    try {

        // SOLICITAR EXCLUSÃO NA API
        await solicitar(`/produtos/${produto.id}`, {
            method: "DELETE"
        });

        // CANCELAR EDIÇÃO SE NECESSÁRIO
        if (produtoIdEmEdicao === produto.id) {
            cancelarEdicao();
        }

        // ATUALIZAR TABELA
        await carregarProdutos();

    } catch (erro) {

        avisar(`Não foi possível excluir: ${erro.message}`);
    }
}


// ==========================================
// BLOCO G - EVENTOS DOS BOTÕES
// ==========================================

// BOTÃO CANCELAR
document.querySelector("#cancelar").addEventListener(
    "click",
    cancelarEdicao
);

// BOTÃO ATUALIZAR
document.querySelector("#atualizar").addEventListener(
    "click",
    carregarProdutos
);

campoBusca.addEventListener("input", renderizarProdutos);

selecionarTodasLojas.addEventListener("click", () => {
    listaSelecaoLojas.querySelectorAll("input").forEach((checkbox) => {
        checkbox.checked = true;
    });
});

limparLojas.addEventListener("click", () => {
    listaSelecaoLojas.querySelectorAll("input").forEach((checkbox) => {
        checkbox.checked = false;
    });
});

abrirLojasSelecionadas.addEventListener("click", async () => {
    lojasSelecionadas = [...listaSelecaoLojas.querySelectorAll("input:checked")]
        .map((checkbox) => Number(checkbox.value));
    if (lojasSelecionadas.length === 0) {
        statusFormulario(
            mensagemSelecaoLojas,
            "Selecione ao menos uma loja para continuar."
        );
        return;
    }

    atualizarFormularioPermissoes();
    atualizarResumoLojas();
    statusFormulario(mensagemSelecaoLojas, "");
    atualizarResumoLojas();
    seletorLojas.hidden = true;
    areaSistema.hidden = false;
    mostrarAba("estoque");
    await carregarProdutos();
});

voltarPainel.addEventListener("click", () => {
    seletorLojas.hidden = true;
    areaSistema.hidden = false;
    statusFormulario(mensagemSelecaoLojas, "");
});

botoesFiltroStatus.forEach((botao) => {
    botao.addEventListener("click", () => {
        filtroStatus = botao.dataset.filtro;
        botoesFiltroStatus.forEach((filtro) => {
            const ativo = filtro === botao;
            filtro.classList.toggle("ativo", ativo);
            filtro.setAttribute("aria-pressed", String(ativo));
        });
        renderizarProdutos();
    });
});

ordenacaoMobile.addEventListener("change", () => {
    colunaOrdenacao = ordenacaoMobile.value;
    ordemOrdenacao = "asc";
    atualizarIndicadoresOrdenacao();
    renderizarProdutos();
});

document.querySelectorAll(".ordenar-coluna").forEach((botao) => {
    botao.addEventListener("click", () => {
        const novaColuna = botao.dataset.campo;
        if (colunaOrdenacao === novaColuna) {
            ordemOrdenacao = ordemOrdenacao === "asc" ? "desc" : "asc";
        } else {
            colunaOrdenacao = novaColuna;
            ordemOrdenacao = "asc";
        }
        atualizarIndicadoresOrdenacao();
        renderizarProdutos();
    });
});

atualizarIndicadoresOrdenacao();

function mostrarAba(nome) {
    const visoes = {
        estoque: visaoEstoque,
        produtos: visaoProdutos,
        administracao: visaoAdministracao,
    };
    if (nome === "administracao" && !ehAdministrador()) return;
    if (
        nome === "produtos" &&
        !temPermissaoGerenciarProdutos() &&
        produtoIdEmEdicao === null
    ) return;

    for (const [aba, visao] of Object.entries(visoes)) {
        const ativa = aba === nome;
        visao.hidden = !ativa;
        const botao = document.querySelector(`[data-aba="${aba}"]`);
        botao.classList.toggle("ativa", ativa);
        botao.setAttribute("aria-pressed", String(ativa));
    }
}

document.querySelectorAll(".aba-sistema").forEach((botao) => {
    botao.addEventListener("click", () => mostrarAba(botao.dataset.aba));
});

atalhoCadastrar.addEventListener("click", () => {
    mostrarAba("produtos");
    rolarPara(visaoProdutos);
    campoCodigo.focus({ preventScroll: true });
});

atalhoTrocarLojas.addEventListener("click", async () => {
    await carregarLojas();
    atualizarFormularioPermissoes();
    areaSistema.hidden = true;
    seletorLojas.hidden = false;
    statusFormulario(mensagemSelecaoLojas, "");
});

formularioLoja.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    statusFormulario(mensagemLoja, "Cadastrando loja...");
    try {
        const loja = await solicitar("/lojas", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                nome: document.querySelector("#nova-loja-nome").value.trim(),
                localizacao: document.querySelector("#nova-loja-localizacao").value.trim(),
            }),
        });
        formularioLoja.reset();
        await carregarLojas();
        produtoLoja.value = String(loja.id);
        contaLoja.value = String(loja.id);
        statusFormulario(mensagemLoja, `Loja "${loja.nome}" cadastrada.`, true);
        await carregarProdutos();
    } catch (erro) {
        statusFormulario(mensagemLoja, `Não foi possível cadastrar a loja: ${erro.message}`);
    }
});

formularioUsuario.addEventListener("submit", async (evento) => {
    evento.preventDefault();
    statusFormulario(mensagemUsuario, "Criando conta...");
    try {
        const resposta = await solicitar("/usuarios", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                usuario: document.querySelector("#novo-usuario").value.trim(),
                senha: document.querySelector("#nova-senha").value,
                nivel_id: Number(nivelConta.value),
                loja_id: Number(contaLoja.value),
            }),
        });
        formularioUsuario.reset();
        statusFormulario(mensagemUsuario, resposta.mensagem || "Conta criada.", true);
    } catch (erro) {
        statusFormulario(mensagemUsuario, `Não foi possível criar a conta: ${erro.message}`);
    }
});


// ==========================================
// BLOCO H - INICIAR O SISTEMA
// ==========================================

async function iniciar() {
    try {
        await Promise.all([carregarCategorias(), carregarLojas()]);
        if (ehAdministrador()) {
            await carregarNiveisConta();
            areaSistema.hidden = true;
            seletorLojas.hidden = false;
            abrirLojasSelecionadas.disabled = false;
            statusFormulario(mensagemSelecaoLojas, "");
            return;
        }
        seletorLojas.hidden = true;
        areaSistema.hidden = false;
        atualizarFormularioPermissoes();
        mostrarAba("estoque");
        await carregarProdutos();
    } catch (erro) {
        if (ehAdministrador()) {
            abrirLojasSelecionadas.disabled = true;
            statusFormulario(
                mensagemSelecaoLojas,
                `Não foi possível carregar as lojas: ${erro.message}`
            );
        } else {
            areaSistema.hidden = false;
            avisar(`Erro ao iniciar: ${erro.message}`);
        }
    }
}

document.addEventListener("usuario-logou", (evento) => {
    nivelAtual = evento.detail?.nivel || "";
    lojasSelecionadas = evento.detail?.loja_id
        ? [Number(evento.detail.loja_id)]
        : [];
    atualizarResumoLojas();
    areaSistema.hidden = true;
    cancelarEdicao();
    if (ehAdministrador()) {
        seletorLojas.hidden = false;
        abrirLojasSelecionadas.disabled = true;
        listaSelecaoLojas.replaceChildren();
        statusFormulario(mensagemSelecaoLojas, "Carregando lojas...");
    } else {
        seletorLojas.hidden = true;
    }
    iniciar();
});

document.addEventListener("usuario-saiu", () => {
    nivelAtual = "";
    lojasSelecionadas = [];
    lojasDisponiveis = [];
    cancelarEdicao();
    produtosAtuais = [];
    campoBusca.value = "";
    listaSelecaoLojas.replaceChildren();
    seletorLojas.hidden = true;
    areaSistema.hidden = true;
    filtroStatus = "todos";
    botoesFiltroStatus.forEach((botao) => {
        const ativo = botao.dataset.filtro === "todos";
        botao.classList.toggle("ativo", ativo);
        botao.setAttribute("aria-pressed", String(ativo));
    });
    atualizarResumo(produtosAtuais);
    corpo.replaceChildren();
    avisar("");
    statusFormulario(mensagemLoja, "");
    statusFormulario(mensagemUsuario, "");
    statusFormulario(mensagemSelecaoLojas, "");
});

// Preparar a interface; os dados protegidos são carregados após autenticação.
atualizarFormularioPermissoes();
