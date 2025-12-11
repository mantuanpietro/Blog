from werkzeug.security import generate_password_hash,check_password_hash

senha = "123"
hash = generate_password_hash(senha)
print(hash)
senha_informada = "123"

if check_password_hash(hash, senha_informada):
    print("Senha correta!")
else:
    print("Senha incorreta!")