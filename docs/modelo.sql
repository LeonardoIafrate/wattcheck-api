-- Modelo do banco (SQLite). Gerado por scripts/gerar_ddl.py

CREATE TABLE tentativa_login (
	email VARCHAR(120) NOT NULL, 
	falhas INTEGER NOT NULL, 
	travado_ate DATETIME, 
	PRIMARY KEY (email)
);

CREATE TABLE usuario (
	id INTEGER NOT NULL, 
	cpf VARCHAR(11) NOT NULL, 
	email VARCHAR(120) NOT NULL, 
	nome VARCHAR(100) NOT NULL, 
	data_nascimento DATE NOT NULL, 
	senha_hash VARCHAR(60) NOT NULL, 
	papel VARCHAR(10) NOT NULL, 
	ativo BOOLEAN NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_usuario_cpf UNIQUE (cpf), 
	CONSTRAINT uq_usuario_email UNIQUE (email), 
	CONSTRAINT ck_usuario_papel CHECK (papel IN ('cliente', 'admin'))
);

CREATE TABLE residencia (
	id INTEGER NOT NULL, 
	nome VARCHAR(60) NOT NULL, 
	endereco VARCHAR(150) NOT NULL, 
	uf VARCHAR(2), 
	distribuidora_id VARCHAR(60), 
	dono_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT fk_residencia_dono FOREIGN KEY(dono_id) REFERENCES usuario (id) ON DELETE CASCADE
);

CREATE INDEX ix_residencia_dono_id ON residencia (dono_id);

CREATE TABLE convite (
	id INTEGER NOT NULL, 
	residencia_id INTEGER NOT NULL, 
	convidado_id INTEGER NOT NULL, 
	status VARCHAR(10) NOT NULL, 
	criado_em DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	respondido_em DATETIME, 
	PRIMARY KEY (id), 
	CONSTRAINT ck_convite_status CHECK (status IN ('pendente', 'aceito', 'recusado', 'cancelado')), 
	CONSTRAINT fk_convite_residencia FOREIGN KEY(residencia_id) REFERENCES residencia (id) ON DELETE CASCADE, 
	CONSTRAINT fk_convite_convidado FOREIGN KEY(convidado_id) REFERENCES usuario (id) ON DELETE CASCADE
);

CREATE INDEX ix_convite_convidado_id ON convite (convidado_id);

CREATE INDEX ix_convite_residencia_id ON convite (residencia_id);

CREATE TABLE eletrodomestico (
	id INTEGER NOT NULL, 
	nome VARCHAR(60) NOT NULL, 
	marca VARCHAR(60) NOT NULL, 
	modelo VARCHAR(60) NOT NULL, 
	eficiencia VARCHAR(4) NOT NULL, 
	potencia_w FLOAT NOT NULL, 
	horas_uso_dia FLOAT, 
	residencia_id INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_eletro_residencia_modelo UNIQUE (residencia_id, modelo), 
	CONSTRAINT ck_eletro_potencia CHECK (potencia_w > 0), 
	CONSTRAINT ck_eletro_horas CHECK (horas_uso_dia IS NULL OR (horas_uso_dia >= 0 AND horas_uso_dia <= 24)), 
	CONSTRAINT fk_eletro_residencia FOREIGN KEY(residencia_id) REFERENCES residencia (id) ON DELETE CASCADE
);

CREATE INDEX ix_eletrodomestico_residencia_id ON eletrodomestico (residencia_id);

CREATE TABLE membro (
	residencia_id INTEGER NOT NULL, 
	usuario_id INTEGER NOT NULL, 
	entrou_em DATETIME DEFAULT CURRENT_TIMESTAMP NOT NULL, 
	PRIMARY KEY (residencia_id, usuario_id), 
	CONSTRAINT fk_membro_residencia FOREIGN KEY(residencia_id) REFERENCES residencia (id) ON DELETE CASCADE, 
	CONSTRAINT fk_membro_usuario FOREIGN KEY(usuario_id) REFERENCES usuario (id) ON DELETE CASCADE
);
