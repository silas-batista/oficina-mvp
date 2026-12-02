# Oficina MVP

Sistema web simples para uma oficina mecânica de bairro: cadastro de clientes e veículos,
ordens de serviço com histórico por placa e lembretes de revisão vencida com aviso pelo WhatsApp.

Projeto da disciplina **Projeto de Software** (CST em Análise e Desenvolvimento de Sistemas).
ODS relacionado: **ODS 8 – Trabalho decente e crescimento econômico**.

## Funcionalidades (MVP)
- Cadastro de cliente + veículo (placa única)
- Busca por placa e histórico de serviços do veículo
- Registro de ordem de serviço (serviço, peças, valor, KM, status, próxima revisão)
- Painel com últimos serviços
- Lista de revisões vencidas com link pronto para o WhatsApp do cliente

## Tecnologias
Python 3.12 · Flask · SQLite · pytest · GitHub Actions (CI) · Render (deploy)

## Como rodar localmente
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
flask --app app run --debug
```
Acesse http://127.0.0.1:5000. O banco é criado automaticamente em `instance/oficina.sqlite`.
Para zerar o banco: `flask --app app init-db`.

## Testes
```powershell
pytest -v
```
Os testes rodam automaticamente a cada push/PR pelo GitHub Actions (`.github/workflows/ci.yml`).

## Deploy
O arquivo `render.yaml` permite publicar no Render (plano gratuito): New → Blueprint → selecionar este repositório.
Obs.: no plano gratuito o disco não é persistente; para uso real, trocar SQLite por um banco gerenciado.

## Estrutura
```
app/
  __init__.py      # create_app
  db.py            # conexão SQLite
  schema.sql       # tabelas: clientes, veiculos, ordens
  routes.py        # telas e regras
  templates/       # HTML
  static/style.css
tests/             # pytest
```
