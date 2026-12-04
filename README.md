# Oficina MVP

Sistema web simples (para usar no celular) para uma oficina mecânica de bairro: ficha rápida por placa,
lançamento de peças e mão de obra durante o serviço, orçamento e lembrete de revisão pelo WhatsApp,
histórico por placa e resumo do mês.

Projeto da disciplina **Projeto de Software** (CST em Análise e Desenvolvimento de Sistemas).
ODS relacionado: **ODS 8 – Trabalho decente e crescimento econômico**.

## Funcionalidades (MVP)
- Acesso protegido por senha da oficina (dados de clientes não ficam públicos)
- Ficha rápida: placa, nome e telefone (carro que volta já é reconhecido pela placa)
- Lançamento de itens a qualquer momento enquanto o carro está na oficina, separando peça e mão de obra
- Orçamento organizado (itens + totais) enviado ao WhatsApp do cliente com um toque
- Entrega do carro com próxima revisão sugerida para 6 meses
- Painel com os carros na oficina e o total de cada um
- Histórico completo por placa (o que foi feito, quanto custou, quando volta)
- Lembretes de revisão vencida com aviso pelo WhatsApp
- Resumo do mês: mão de obra × peças

## Tecnologias
Python 3.12 · Flask · SQLite · pytest · GitHub Actions (CI) · Render (deploy)

## Como rodar localmente
```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
$env:OFICINA_SENHA = "escolha-uma-senha"
flask --app app run --debug
```
Acesse http://127.0.0.1:5000 e entre com a senha definida em `OFICINA_SENHA`
(sem senha configurada ninguém consegue entrar). Em produção use `OFICINA_SENHA_HASH` (ver Deploy). O banco é criado automaticamente em `instance/oficina.sqlite`.
Para zerar o banco: `flask --app app init-db`.

## Testes
```powershell
pytest -v
```
Os testes rodam automaticamente a cada push/PR pelo GitHub Actions (`.github/workflows/ci.yml`).

## Deploy
O arquivo `render.yaml` permite publicar no Render (plano gratuito): New → Blueprint → selecionar este repositório.
Senha: rode `python gerar_hash_senha.py`, copie o hash gerado para a variável `OFICINA_SENHA_HASH`
no painel do Render (Environment) e apague a variável antiga `OFICINA_SENHA`, se existir.
A senha nunca fica em texto: o login compara com `check_password_hash` (Werkzeug, scrypt com salt).
Se só `OFICINA_SENHA` existir, o app ainda funciona, mas converte para hash na inicialização e descarta o texto.
Obs.: no plano gratuito o disco não é persistente; para uso real, trocar SQLite por um banco gerenciado.

## Estrutura
```
app/
  __init__.py      # create_app
  db.py            # conexão SQLite
  auth.py          # login por senha
  schema.sql       # tabelas: clientes, veiculos, ordens, itens
  routes.py        # telas e regras
  templates/       # HTML
  static/style.css
tests/             # pytest
```
