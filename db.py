import mysql.connector
from werkzeug.security import check_password_hash
from config import * # importando as variáveis do config.py


# Função para se conectar ao Banco de Dados SQL
def conectar():
    conexao = mysql.connector.connect(
        host=HOST,   # variável do config.py
        user=USER,   # variável do config.py
        password=PASSWORD,   # variável do config.py
        database=DATABASE   # variável do config.py
    )
    if conexao.is_connected():
        print("Conexão com BD OK!")
    
    return conexao

# Listar usuários
def listar_usuarios():
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            cursor.execute("SELECT * FROM usuario")
            return cursor.fetchall()
    except mysql.connector.Error as erro:
        print(f"Erro de BD! Erro: {erro}")
        return []

# Listar posts
def listar_post():
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            cursor.execute("""
                SELECT p.*, u.user, u.foto 
                FROM post p 
                INNER JOIN usuario u ON u.idUsuario = p.idUsuario 
                WHERE u.ativo = 1
                ORDER BY idPost DESC
            """)
            return cursor.fetchall()
    except mysql.connector.Error as erro:
        print(f"Erro de BD! Erro: {erro}")
        return []

# Adicionar post
def adicionar_post(titulo, conteudo, idUsuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO post (titulo, conteudo, idUsuario) VALUES (%s, %s, %s)"
            cursor.execute(sql, (titulo, conteudo, idUsuario))
            conexao.commit()
            return True
    except mysql.connector.Error as erro:
        print(f"Erro de BD! Erro: {erro}")
        return False

# Adicionar usuário
def adicionar_usuario(nome, user, senha, foto):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "INSERT INTO usuario (nome, user, senha, foto) VALUES (%s, %s, %s, %s)"
            cursor.execute(sql, (nome, user, senha, foto ))
            conexao.commit()
            return True, "ok"
    except mysql.connector.Error as erro:
        print(f"Erro de BD! Erro: {erro}")
        return False, erro

# Verificar usuário
def verificar_usuario(user, senha):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            sql = "SELECT * FROM usuario WHERE user = %s"
            cursor.execute(sql, (user,))
            usuario_encontrado = cursor.fetchone()

            if usuario_encontrado:

                if usuario_encontrado['senha'] == '1234' and senha == '1234':
                    return True, usuario_encontrado
                
                if check_password_hash(usuario_encontrado['senha'], senha):
                    return True, usuario_encontrado
            return False, None
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! {erro}")
        return False, None

# Alterar status (ativo/inativo)
def alterar_status(idUsuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)

            # Verifica status atual do usuário
            sql = "SELECT ativo FROM usuario WHERE idUsuario = %s"
            cursor.execute(sql, (idUsuario,))
            status = cursor.fetchone()

            if not status:
                print("Usuário não encontrado!")
                return False

            # Alterna o status: se ativo → desativa; se inativo → ativa
            if status['ativo']:
                novo_status = 0
            else:
                novo_status = 1

            # Atualiza no banco
            sql = "UPDATE usuario SET ativo = %s WHERE idUsuario = %s"
            cursor.execute(sql, (novo_status, idUsuario))
            conexao.commit()

            print(f"Status do usuário {idUsuario} atualizado para {novo_status}")
            return True
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! {erro}")
        return False
    
        
def reset_senha(idUsuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE usuario SET senha = '1234' WHERE idUsuario = %s"
            cursor.execute(sql, (idUsuario,))
            conexao.commit()
            return True
        
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! {erro}")
        return False

def atualizar_post(titulo, conteudo, idPost):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE post SET titulo = %s, conteudo = %s WHERE idPost = %s"
            cursor.execute(sql, (titulo, conteudo, idPost))
            conexao.commit()
            return True
        
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! {erro}")
        return False
        
def alterar_senha(senha_hash, idUsuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            sql = "UPDATE usuario SET senha = %s WHERE idUsuario = %s"
            cursor.execute(sql, (senha_hash, idUsuario))
            conexao.commit()
            return True
        
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! {erro}")
        return False

def atualizar_perfil(nome, user, nome_foto, idUsuario):
    try:
        with conectar() as conexao:
            cursor = conexao.cursor()

            if nome_foto:
                sql = """
                    UPDATE usuario 
                    SET nome = %s, user = %s, foto = %s 
                    WHERE idUsuario = %s
                """
                cursor.execute(sql, (nome, user, nome_foto, idUsuario))
            else:
                sql = """
                    UPDATE usuario 
                    SET nome = %s, user = %s 
                    WHERE idUsuario = %s
                """
                cursor.execute(sql, (nome, user, idUsuario))

            # o commit PRECISA estar dentro do WITH
            conexao.commit()

        return True

    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! {erro}")
        return False
