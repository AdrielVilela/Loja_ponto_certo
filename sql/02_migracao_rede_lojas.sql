-- Executar uma vez em bancos criados com a estrutura anterior.
USE loja_ponto_certo;
SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS lojas (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(120) NOT NULL,
    localizacao VARCHAR(180) NOT NULL,
    UNIQUE KEY uq_loja_nome_localizacao (nome, localizacao)
) ENGINE=InnoDB;

INSERT IGNORE INTO lojas (id, nome, localizacao) VALUES
(1, 'Loja Ponto Certo - Matriz', 'Matriz');

ALTER TABLE usuarios
    ADD COLUMN loja_id INT NULL AFTER nivel_id;

UPDATE usuarios AS u
JOIN niveis_acesso AS n ON n.id = u.nivel_id
SET u.loja_id = CASE
    WHEN LOWER(TRIM(n.nome)) = 'administrador' THEN NULL
    ELSE 1
END;

ALTER TABLE usuarios
    ADD CONSTRAINT fk_usuario_loja
    FOREIGN KEY (loja_id) REFERENCES lojas(id);

ALTER TABLE produtos
    ADD COLUMN id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT FIRST,
    ADD UNIQUE KEY uq_produto_id (id),
    ADD COLUMN loja_id INT NULL AFTER id;

UPDATE produtos SET loja_id = 1;

ALTER TABLE produtos
    MODIFY loja_id INT NOT NULL DEFAULT 1,
    DROP PRIMARY KEY,
    DROP INDEX nome,
    DROP INDEX uq_produto_id,
    ADD PRIMARY KEY (id),
    ADD UNIQUE KEY uq_produto_loja_codigo (loja_id, codigo),
    ADD UNIQUE KEY uq_produto_loja_nome (loja_id, nome),
    ADD CONSTRAINT fk_produto_loja
        FOREIGN KEY (loja_id) REFERENCES lojas(id);
