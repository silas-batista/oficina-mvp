DROP TABLE IF EXISTS itens;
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
    modelo TEXT
);

-- Ficha / ordem de serviço. "aberta" = carro na oficina (orçamento ou em execução)
CREATE TABLE ordens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    veiculo_id INTEGER NOT NULL REFERENCES veiculos(id),
    aberta_em TEXT NOT NULL,
    entregue_em TEXT,
    km INTEGER,
    status TEXT NOT NULL DEFAULT 'aberta' CHECK (status IN ('aberta', 'entregue')),
    proxima_revisao TEXT
);

-- Cada peça ou mão de obra lançada na ficha (pode ser adicionada a qualquer momento enquanto aberta)
CREATE TABLE itens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ordem_id INTEGER NOT NULL REFERENCES ordens(id) ON DELETE CASCADE,
    tipo TEXT NOT NULL CHECK (tipo IN ('peca', 'mao_de_obra')),
    descricao TEXT NOT NULL,
    valor REAL NOT NULL CHECK (valor >= 0)
);
