DROP TABLE IF EXISTS ordens;
DROP TABLE IF EXISTS veiculos;
DROP TABLE IF EXISTS clientes;

CREATE TABLE clientes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    telefone TEXT NOT NULL
);

CREATE TABLE veiculos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id INTEGER NOT NULL REFERENCES clientes(id),
    placa TEXT NOT NULL UNIQUE,
    modelo TEXT NOT NULL,
    ano INTEGER
);

CREATE TABLE ordens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    veiculo_id INTEGER NOT NULL REFERENCES veiculos(id),
    data TEXT NOT NULL,
    km INTEGER,
    descricao TEXT NOT NULL,
    pecas TEXT,
    valor REAL NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'aberta',
    proxima_revisao TEXT
);
