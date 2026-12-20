-- LOJA PONTO CERTO - Estrutura compatível com as aulas de MySQL
-- Executar no banco loja_ponto_certo. 
CREATE DATABASE IF NOT EXISTS loja_ponto_certo
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE loja_ponto_certo;

CREATE TABLE IF NOT EXISTS categorias (  
    codigo INT NOT NULL PRIMARY KEY,  
    nome VARCHAR(80) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS niveis_acesso (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    nome VARCHAR(80) NOT NULL UNIQUE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS usuarios (
    id INT NOT NULL AUTO_INCREMENT PRIMARY KEY,
    usuario VARCHAR(100) NOT NULL UNIQUE,
    senha VARCHAR(255) NOT NULL,
    nivel_id INT NOT NULL,
    token_recuperacao CHAR(6) NULL,
    CONSTRAINT fk_usuario_nivel FOREIGN KEY (nivel_id)
        REFERENCES niveis_acesso(id)
) ENGINE=InnoDB;

INSERT IGNORE INTO niveis_acesso (id, nome) VALUES
(1, 'Funcionário');

CREATE TABLE IF NOT EXISTS produtos (  
    codigo INT NOT NULL PRIMARY KEY,
    nome VARCHAR(120) NOT NULL UNIQUE,
    preco DECIMAL(10,2) NOT NULL,
    quantidade INT NOT NULL,
    categoria_codigo INT NOT NULL,
    CONSTRAINT ck_preco CHECK (preco > 0),
    CONSTRAINT ck_quantidade CHECK (quantidade >= 0),
    CONSTRAINT fk_categoria FOREIGN KEY (categoria_codigo)
     REFERENCES categorias(codigo)
) ENGINE=InnoDB;

SHOW TABLES;
DESCRIBE categorias;
DESCRIBE produtos;
