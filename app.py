from flask import Flask, render_template, request, redirect, flash, session
from db import *
import mysql.connector
import os
from werkzeug.security import generate_password_hash, check_password_hash
from config import *  # importando o arquivo config.py


#Acessar as variáveis
secret_key = SECRET_KEY   # variáveis do arquivo config.py
usuario_admin = USUARIO_ADMIN  # variáveis do arquivo config.py
senha_admin = SENHA_ADMIN   # variáveis do arquivo config.py


# Informa o tipo do app
app = Flask(__name__)
app.secret_key = secret_key

#configuar pastas de upload
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static/uploads')


#rota para página inical
@app.route ('/')
def index():
    postagens = listar_post()
    if 'idUsuario' in session:
        lista_usuarios = listar_usuarios()
        usuario = None

        for u in lista_usuarios:
            if u['idUsuario'] == session['idUsuario']:
                usuario = u
                break

        foto = usuario['foto']
        return render_template("index.html",postagens=postagens, foto=foto )
    else:
        return render_template("index.html", postagens=postagens)

@app.route('/novopost', methods = ['GET', 'POST'])
def novo_post():

    if request.method == 'GET':
        return redirect('/')
    else:
        titulo = request.form['titulo'].strip()
        conteudo = request.form['conteudo'].strip()
        idUsuario = session.get('idUsuario')
       

        if not titulo or not conteudo:
            flash ("Preencha todos os campos!")
            return redirect('/')
         
        post = adicionar_post(titulo, conteudo, idUsuario)

        if post:
            flash ("Post realizado com sucesso!")
        else: 
            flash ("ERRO! Falha ao postar!")

        return redirect('/')
    
    #Rota de edição de post
@app.route('/editarpost/<int:idPost>', methods=['GET','POST'])
def editarpost(idPost):
    # Se não estiver logado, redireciona
    if 'user' not in session and 'admin' not in session:
        return redirect('/')

    # Verificar autoria – mas permitir admin
    with conectar() as conexao:
        cursor = conexao.cursor(dictionary=True)
        cursor.execute("SELECT idUsuario FROM post WHERE idPost = %s", (idPost,))
        autor = cursor.fetchone()

        # Se não existir o post
        if not autor:
            print("Post inexistente.")
            return redirect('/')

        # Se for usuário comum, só pode editar seu próprio post
        if 'user' in session and autor['idUsuario'] != session.get('idUsuario'):
            print("Tentativa de edição inválida por usuário.")
            return redirect('/')

        # Admin pode tudo → não bloqueia

    # ------- MÉTODO GET -------
    if request.method == "GET":
        try:
            with conectar() as conexao:
                cursor = conexao.cursor(dictionary=True)
                cursor.execute("SELECT * FROM post WHERE idPost = %s", (idPost,))
                post = cursor.fetchone()
                postagens = listar_post()
                return render_template("index.html", postagens=postagens, post=post)
        except mysql.connector.Error as erro:
            print(f"Erro de BD! Erro: {erro}")
            flash("Houve um erro! Tente mais tarde!")
            return redirect('/')

    # ------- MÉTODO POST -------
    if request.method == "POST":
        titulo = request.form['titulo'].strip()
        conteudo = request.form['conteudo'].strip()

        if not titulo or not conteudo:
            flash("Preencha todos os campos!")
            return redirect(f'/editarpost/{idPost}')

        sucesso = atualizar_post(titulo, conteudo, idPost)

        if sucesso:
            flash("Post atualizado com sucesso!")
        else:
            flash("Erro ao atualizar o post! Tente mais tarde!")

        return redirect('/')


# Rota para excluir post
@app.route('/excluirpost/<int:idPost>')
def excluirpost(idPost):
    if not session:
        print("Usuário não autorizado tentando excluir este post.")
        return redirect('/')
   
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            if 'admin' in session:
                cursor.execute(f"SELECT idUsuario FROM post WHERE idPost = {idPost}")
                autor_post = cursor.fetchone()
                if autor_post['idUsuario'] != session.get('idUsuario'):
                    print("Tentativa de exclusão inválida.")
                    return redirect('/')
           
            cursor.execute(f"DELETE FROM post WHERE idPost = {idPost}")
            conexao.commit()
            flash("Post excluído com sucesso.")
            
            if 'admin' in session:
                return redirect('/areavip')
            else:
                return redirect('/')
       
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        flash("Ops! Tente mais tarde!")
        return redirect('/')


@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == "GET":
        return render_template('login.html')
    elif request.method == "POST":
        usuario = request.form['user'].strip()
        senha = request.form['senha'].strip()
#Verificar se é um usuario cadastrado
    if usuario is None or senha is None:
        flash("Preencha todos os campos!")
        return redirect('/login')
#Verificar se o usuario é um ADM
    if usuario == usuario_adm and senha == senha_adm:    
        session['adm'] = True
        return redirect('/areavip')
    
    resultado, usuario_encontrado =  verificar_usuario (usuario, senha)
    if resultado:
        if usuario_encontrado['ativo']==0:
            flash("Usuário inativo! Contate o administrador.")
            return redirect('/login')
        if usuario_encontrado['senha'] == '1234':
            session['idUsuario'] = usuario_encontrado['idUsuario']
            flash("Por favor, altere sua senha.")
            return render_template('nova_senha.html')

        session['idUsuario'] = usuario_encontrado['idUsuario']
        session['user'] = usuario_encontrado['user']
        session['foto'] = usuario_encontrado['foto']
        flash("Login realizado com sucesso!")
        return redirect('/')
    else:
        flash("Usuario ou senha incorretas!!")
        return redirect('/login')
    
    

@app.route('/areavip')
def areavip():
    if not session or "adm" not in session:
            return redirect('/')
    
    usuarios = listar_usuarios()
    posts = listar_post()
    return render_template('areavip.html', posts=posts, usuarios=usuarios)

#rota do logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

#rota de cadastro
@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if request.method == "GET":
        return render_template('cadastro.html')

    elif request.method == "POST":
        nome = request.form['nome'].strip()
        user = request.form['user'].lower().strip()
        senha = request.form['senha'].strip()

        # Verificar campos vazios
        if not nome or not user or not senha:
            flash("Preencha todos os campos!")
            return redirect('/cadastro')

        # Validar nome (opcional — apenas letras e números)
        if not nome.replace(" ", "").isalnum():
            flash("O nome deve conter apenas letras e números!")
            return redirect('/cadastro')

        # Gerar hash da senha
        senha_hash = generate_password_hash(senha)

        foto = 'placeholder.jpg'  # Foto padrão

        # Chamar função que insere no banco
        resultado, erro = adicionar_usuario(nome, user, senha_hash, foto)

        if resultado:
            flash("Usuário cadastrado com sucesso!")
            return redirect('/login')
        else:
            # Código de erro 1062 = chave duplicada (usuário já existe)
            if hasattr(erro, "errno") and erro.errno == 1062:
                flash("Usuário já existe! Escolha outro nome de usuário.")
            else:
                flash("Erro ao cadastrar! Tente novamente mais tarde!")
            return redirect('/cadastro')

#Essa rota altera o status do usuario (ativo/inativo)
@app.route('/usuario/status/<int:idUsuario>')
def alterar_status_usuario(idUsuario):
    if not session:
        return redirect('/')
    
    sucesso = alterar_status(idUsuario)
    if sucesso:
        flash("Status do usuário alterado com sucesso!")
    else:
        flash("Erro ao alterar status do usuário. Tente novamente mais tarde.")

    return redirect('/areavip')

#Rota para excluir usuário
@app.route('/usuario/excluir/<int:idUsuario>')
def excluir_usuario(idUsuario):
    if not session or 'adm' not in session:
        return redirect('/')

    try:
        with conectar() as conexao:
            cursor = conexao.cursor()
            cursor.execute(f"DELETE FROM usuario WHERE idUsuario = {idUsuario}")
            conexao.commit()
            flash("Usuário excluído com sucesso.")
            return redirect('/areavip')
    except mysql.connector.Error as erro:
        print(f"ERRO DE BD! Erro: {erro}")
        flash("Ops! Tente mais tarde!")
        return redirect('/areavip')

@app.route('/usuario/reset_senha/<int:idUsuario>')
def reset(idUsuario):
    if not session or 'adm' not in session:
        return redirect('/')

    sucesso = reset_senha(idUsuario)
    if sucesso:
        flash(f"Senha do usuário redefinida para 1234.")
    else:
        flash("Ops! Tente mais tarde!")
    return redirect('/areavip')


@app.route('/usuario/nova_senha', methods=['POST', 'GET'])
def nova_senha():
    if 'idUsuario' not in session:
        return redirect('/')
    
    if request.method == 'GET':
        return render_template('nova_senha.html')

    if request.method == 'POST':
        senha = request.form['senha'].strip()
        confirmacao = request.form['confirmacao'].strip()

        if not senha or not confirmacao:
            flash("Preencha todos os campos!")
            return render_template('nova_senha.html')
        if senha != confirmacao:
            flash("As senhas não coincidem!")
            return render_template('nova_senha.html')
        if senha == '1234':
            flash("A nova senha não pode ser '1234'. Escolha outra senha.")
            return render_template('nova_senha.html')
        
        senha_hash = generate_password_hash(senha)
        idUsuario = session['idUsuario']
        sucesso = alterar_senha(senha_hash, idUsuario)
        if sucesso:
            flash("Senha alterada com sucesso!")
            if 'user' in session:
                return redirect('/perfil')
            else:
                return redirect('/login')
        else:
            flash("Erro ao alterar a senha. Tente novamente mais tarde.")
            return render_template('nova_senha.html')

@app.route('/perfil', methods=['GET', 'POST'])
def perfil():
    if 'user' not in session:
        return redirect('/')

    # -------------------------  GET  -------------------------
    if request.method == 'GET':
        lista_usuarios = listar_usuarios()
        usuario = None

        for u in lista_usuarios:
            if u['idUsuario'] == session['idUsuario']:
                usuario = u
                break

        return render_template(
            'perfil.html',
            nome=usuario['nome'],
            user=usuario['user'],
            foto=usuario['foto']
        )

    # -------------------------  POST  -------------------------
    if request.method == 'POST':
        nome = request.form['nome'].strip()
        user = request.form['user'].strip()
        foto = request.files['foto']
        idUsuario = session['idUsuario']
        nome_foto = None

        if not nome or not user:
            flash("Preencha todos os campos!")
            return redirect('/perfil')

        # Se enviou foto, valida e salva
        if foto and foto.filename != '':
            extensao = foto.filename.rsplit(".", 1)[-1].lower()

            if extensao not in ['jpg', 'png', 'webp']:
                flash("Formato de imagem inválido! Use jpg, png ou webp.")
                return redirect('/perfil')

            # valida tamanho
            foto_bytes = foto.read()
            if len(foto_bytes) > 2 * 1024 * 1024:
                flash("Imagem muito grande! Tamanho máximo: 2MB.")
                return redirect('/perfil')

            # resetar ponteiro
            foto.seek(0)

            # nome da imagem no servidor
            nome_foto = f"{idUsuario}.{extensao}"

            # salvar foto
            caminho_completo = os.path.join(app.config['UPLOAD_FOLDER'], nome_foto)
            foto.save(caminho_completo)

        else:
            # mantém a foto antiga
            nome_foto = listar_usuarios(idUsuario)['foto']

        # Atualizar no banco
        sucesso = atualizar_perfil(nome, user, nome_foto, idUsuario)

        if sucesso:
            flash("Perfil atualizado com sucesso!")
        else:
            flash("Erro ao atualizar o perfil!")

        return redirect('/perfil')






#Rotas de erro
@app.errorhandler(404)
def pagina_nao_encontrada(error):
    return render_template('erro404.html'), 404

@app.errorhandler(500)
def erro_servidor(error):
    return render_template('erro500.html'), 500



#Executar o app - final do arquivo
if __name__ == "__main__":
    app.run(debug=True)

