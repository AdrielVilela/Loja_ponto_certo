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

let codigoEmEdicao = null;
let produtosAtuais = [];


// ==========================================
// BLOCO B - MENSAGENS E COMUNICAÇÃO COM API
// ==========================================

function avisar(texto) {
    mensagem.textContent = texto;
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


// ==========================================
// BLOCO D - CRIAR CÉLULAS DA TABELA
// ==========================================

function celula(linha, texto) {

    const td = document.createElement("td");

    td.textContent = String(texto);

    linha.appendChild(td);
}


// ==========================================
// BLOCO E - LISTAR PRODUTOS (GET)
// COM BOTÕES EDITAR E EXCLUIR
// ==========================================

async function carregarProdutos() {

    try {

        const produtos = await solicitar("/produtos");

        produtosAtuais = produtos;

        // LIMPAR A TABELA
        corpo.replaceChildren();

        for (const p of produtos) {

            const tr = document.createElement("tr");

            // DADOS DO PRODUTO
            celula(tr, p.codigo);
            celula(tr, p.nome);
            celula(tr, `R$ ${Number(p.preco).toFixed(2)}`);
            celula(tr, p.quantidade);
            celula(tr, p.categoria);

            // CRIAR COLUNA DE AÇÕES
            const tdAcoes = document.createElement("td");

            // BOTÃO EDITAR
            const editar = document.createElement("button");

            editar.textContent = "Editar";
            editar.type = "button";

            editar.addEventListener("click", () => {
                iniciarEdicao(p.codigo);
            });

            tdAcoes.appendChild(editar);

            // BOTÃO EXCLUIR
            const excluir = document.createElement("button");

            excluir.textContent = "Excluir";
            excluir.type = "button";
            excluir.className = "botao-excluir";

            excluir.addEventListener("click", () => {
                excluirProduto(p.codigo);
            });

            tdAcoes.appendChild(excluir);

            // ADICIONAR BOTÕES À LINHA
            tr.appendChild(tdAcoes);

            // ADICIONAR LINHA À TABELA
            corpo.appendChild(tr);
        }

        avisar(`${produtos.length} produto(s) encontrado(s).`);

    } catch (erro) {

        avisar(`Falha na listagem: ${erro.message}`);
    }
}


// ==========================================
// BLOCO F - CANCELAR EDIÇÃO
// ==========================================

function cancelarEdicao() {

    codigoEmEdicao = null;

    form.reset();

    campoCodigo.readOnly = false;

    document.querySelector("#titulo-form").textContent =
        "Cadastrar produto";

    document.querySelector("#salvar").textContent =
        "Cadastrar";
}


// ==========================================
// BLOCO E1 - INICIAR EDIÇÃO
// ==========================================

function iniciarEdicao(codigo) {

    const p = produtosAtuais.find(
        item => item.codigo === codigo
    );

    if (!p) {
        return;
    }

    codigoEmEdicao = p.codigo;

    // PREENCHER OS CAMPOS DO FORMULÁRIO
    campoCodigo.value = p.codigo;
    campoCodigo.readOnly = true;

    document.querySelector("#nome").value = p.nome;
    document.querySelector("#preco").value = p.preco;
    document.querySelector("#quantidade").value = p.quantidade;

    campoCategoria.value = p.categoria_codigo;

    // ALTERAR TÍTULO E BOTÃO
    document.querySelector("#titulo-form").textContent =
        "Editar produto";

    document.querySelector("#salvar").textContent =
        "Salvar alterações";

    // ROLAR ATÉ O FORMULÁRIO
    form.scrollIntoView({
        behavior: "smooth"
    });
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

    try {

        if (codigoEmEdicao === null) {

            // CADASTRAR NOVO PRODUTO - POST
            dados.codigo = Number(campoCodigo.value);

            await solicitar("/produtos", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(dados)
            });

        } else {

            // ATUALIZAR PRODUTO - PUT
            await solicitar(`/produtos/${codigoEmEdicao}`, {

                method: "PUT",

                headers: {
                    "Content-Type": "application/json"
                },

                body: JSON.stringify(dados)
            });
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

async function excluirProduto(codigo) {

    // PEDIR CONFIRMAÇÃO
    if (!confirm(`Excluir o produto ${codigo}?`)) {
        return;
    }

    try {

        // SOLICITAR EXCLUSÃO NA API
        await solicitar(`/produtos/${codigo}`, {
            method: "DELETE"
        });

        // CANCELAR EDIÇÃO SE NECESSÁRIO
        if (codigoEmEdicao === codigo) {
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


// ==========================================
// BLOCO H - INICIAR O SISTEMA
// ==========================================

async function iniciar() {
    try {
        await carregarCategorias();
        await carregarProdutos();
    } catch (erro) {
        avisar(`Erro ao iniciar: ${erro.message}`);
    }
}

document.addEventListener("usuario-logou", () => {
    cancelarEdicao();
    iniciar();
});

document.addEventListener("usuario-saiu", () => {
    cancelarEdicao();
    corpo.replaceChildren();
    avisar("");
});

// EXECUTAR AO ABRIR A PÁGINA
iniciar();
