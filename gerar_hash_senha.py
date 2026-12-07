"""Gera o hash da senha da oficina para a variável OFICINA_SENHA_HASH.

Uso:  python gerar_hash_senha.py
A senha é digitada sem aparecer na tela e nunca é gravada; só o hash é exibido.
Copie o hash para o painel do Render (Environment > OFICINA_SENHA_HASH)
e depois apague a variável antiga OFICINA_SENHA.
"""
from getpass import getpass

from werkzeug.security import generate_password_hash

senha = getpass("Senha da oficina: ")
if not senha or senha != getpass("Repita a senha: "):
    raise SystemExit("As senhas não conferem (ou estão vazias).")
print("\nOFICINA_SENHA_HASH=" + generate_password_hash(senha))
