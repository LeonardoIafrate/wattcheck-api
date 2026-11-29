-- Modelo do banco (SQLite). Gerado por scripts/gerar_ddl.py

CREATE TABLE admin (
	cpf VARCHAR(11) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	nome VARCHAR(100) NOT NULL, 
	senha_hash VARCHAR(60) NOT NULL, 
	PRIMARY KEY (cpf), 
	CONSTRAINT uq_admin_email UNIQUE (email)
);

CREATE TABLE cliente (
	cpf VARCHAR(11) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	nome VARCHAR(100) NOT NULL, 
	endereco VARCHAR(150) NOT NULL, 
	data_nascimento DATE NOT NULL, 
	PRIMARY KEY (cpf), 
	CONSTRAINT uq_cliente_email UNIQUE (email)
);

CREATE TABLE eletrodomestico (
	id INTEGER NOT NULL, 
	nome VARCHAR(60) NOT NULL, 
	marca VARCHAR(60) NOT NULL, 
	modelo VARCHAR(60) NOT NULL, 
	eficiencia VARCHAR(4) NOT NULL, 
	potencia_w FLOAT NOT NULL, 
	horas_uso_dia FLOAT, 
	cliente_cpf VARCHAR(11) NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_eletro_cliente_modelo UNIQUE (cliente_cpf, modelo), 
	CONSTRAINT ck_eletro_potencia CHECK (potencia_w > 0), 
	CONSTRAINT ck_eletro_horas CHECK (horas_uso_dia IS NULL OR (horas_uso_dia >= 0 AND horas_uso_dia <= 24)), 
	CONSTRAINT fk_eletro_cliente FOREIGN KEY(cliente_cpf) REFERENCES cliente (cpf) ON DELETE CASCADE
);

CREATE INDEX ix_eletrodomestico_cliente_cpf ON eletrodomestico (cliente_cpf);
