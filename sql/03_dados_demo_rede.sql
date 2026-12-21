-- Cria quatro lojas de demonstração e replica o estoque da matriz.
-- Pode ser executado novamente sem duplicar lojas ou produtos.
USE loja_ponto_certo;
SET NAMES utf8mb4;

UPDATE lojas
SET nome = 'Loja Ponto Certo 1', localizacao = 'Matriz'
WHERE id = 1;

INSERT INTO lojas (nome, localizacao) VALUES
    ('Loja Ponto Certo 2', 'Zona Norte'),
    ('Loja Ponto Certo 3', 'Centro'),
    ('Loja Ponto Certo 4', 'Zona Sul')
ON DUPLICATE KEY UPDATE nome = VALUES(nome);

INSERT IGNORE INTO produtos
    (loja_id, codigo, nome, preco, quantidade, categoria_codigo)
SELECT destino.id, origem.codigo, origem.nome, origem.preco,
       origem.quantidade, origem.categoria_codigo
FROM produtos AS origem
CROSS JOIN lojas AS destino
WHERE origem.loja_id = 1
  AND destino.nome IN (
      'Loja Ponto Certo 2',
      'Loja Ponto Certo 3',
      'Loja Ponto Certo 4'
  );
