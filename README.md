# IFQuest

Plataforma web de estudos gamificada, desenvolvida em Django. O aluno escolhe uma disciplina, responde questões, acumula pontos e acompanha vidas, sequência de dias, conquistas, metas, ranking e desempenho.

Este guia leva do zero (computador sem nada instalado) até o sistema rodando no navegador. Os comandos são para Windows (PowerShell); no final há as diferenças para Linux e macOS.

## Sumário

1. Requisitos
2. Instalar as ferramentas
3. Baixar o projeto do GitHub
4. Abrir o projeto no VS Code
5. Criar o ambiente virtual e instalar os pacotes
6. Preparar o banco de dados
7. Executar o sistema
8. Cadastrar o conteúdo inicial
9. Estrutura do projeto
10. Problemas comuns
11. Linux e macOS

## 1. Requisitos

| Ferramenta | Versão | Para que serve |
|---|---|---|
| Python | 3.12 ou superior (testado com 3.13 e 3.14) | Executa o Django |
| Git | qualquer versão recente | Baixa o projeto do GitHub |
| Visual Studio Code | qualquer versão recente | Editor de código |
| Navegador | Chrome, Edge ou Firefox | Acessa o sistema |

O Django e as demais bibliotecas Python são instalados dentro do projeto (passo 5), não precisam de instalação separada.

## 2. Instalar as ferramentas

### 2.1 Python

1. Acesse https://www.python.org/downloads/ e baixe a versão mais recente do Python 3.
2. Execute o instalador.
3. Na primeira tela, marque a opção **Add python.exe to PATH** antes de clicar em Install Now. Sem isso, o comando `python` não funciona no terminal.
4. Ao final, abra um PowerShell novo e confira:

```powershell
python --version
pip --version
```

Os dois comandos devem mostrar uma versão. Se aparecer "não reconhecido", reinstale o Python marcando a opção do PATH.

### 2.2 Git

1. Acesse https://git-scm.com/download/win e baixe o instalador.
2. Instale mantendo as opções padrão.
3. Confira em um PowerShell novo:

```powershell
git --version
```

### 2.3 Visual Studio Code

1. Acesse https://code.visualstudio.com/ e baixe o instalador.
2. Instale e, se aparecer a opção, marque "Adicionar ao PATH".

### 2.4 Extensões do VS Code

Abra o VS Code, clique no ícone de extensões na barra lateral (ou pressione `Ctrl+Shift+X`), pesquise cada nome abaixo e clique em Install.

| Extensão | Publicador | Função |
|---|---|---|
| Python | Microsoft | Suporte à linguagem, execução e depuração |
| Pylance | Microsoft | Autocompletar e verificação de código (costuma vir junto com a extensão Python) |
| Django | Baptiste Darthenay | Destaque de sintaxe dos templates `.html` do Django |
| SQLite Viewer | Florian Klampfer | Opcional. Permite abrir o `db.sqlite3` e ver as tabelas |

## 3. Baixar o projeto do GitHub

Escolha uma das duas formas.

### Opção A: git clone (recomendada)

Abra o PowerShell na pasta onde quer guardar o projeto (por exemplo `Documentos`) e execute:

```powershell
git clone https://github.com/istorabct123/IFQUEST.git
cd IFQUEST
```

Troque o endereço pelo link real do repositório (botão verde "Code" na página do projeto no GitHub, copiar a URL HTTPS).

### Opção B: baixar o ZIP

1. Na página do repositório, clique em **Code** e depois em **Download ZIP**.
2. Extraia o arquivo.
3. Atenção: o ZIP costuma criar uma pasta dentro de outra (`IFQUEST-main/IFQUEST-main`). Os comandos dos próximos passos devem ser executados na pasta que contém o arquivo `manage.py`.

## 4. Abrir o projeto no VS Code

1. No VS Code, vá em **File > Open Folder** e selecione a pasta que contém o `manage.py`.
2. Abra o terminal integrado em **Terminal > New Terminal** (atalho `` Ctrl+` ``). Todos os comandos a seguir são digitados nele.
3. Confirme que está na pasta certa:

```powershell
dir
```

A lista deve mostrar `manage.py`, `requirements.txt`, e as pastas `setup`, `jogo` e `cadastro`.

## 5. Criar o ambiente virtual e instalar os pacotes

O ambiente virtual isola as bibliotecas do projeto das demais instaladas no computador.

### 5.1 Criar o ambiente virtual

```powershell
python -m venv venv
```

### 5.2 Ativar o ambiente virtual

```powershell
venv\Scripts\Activate.ps1
```

Quando estiver ativo, o terminal mostra `(venv)` no início da linha. Esse passo precisa ser repetido toda vez que abrir um terminal novo.

Se aparecer o erro "a execução de scripts foi desabilitada neste sistema", execute uma vez:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Confirme com `S` e ative novamente.

### 5.3 Selecionar o interpretador no VS Code

1. Pressione `Ctrl+Shift+P`.
2. Digite **Python: Select Interpreter**.
3. Escolha a opção que aponta para `venv` dentro da pasta do projeto.

### 5.4 Instalar as dependências

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Se o arquivo `requirements.txt` não existir ou estiver vazio, instale o Django diretamente:

```powershell
pip install django
python -m pip install python-dotenv
```

Confira a instalação:

```powershell
python -m django --version
```

## 6. Preparar o banco de dados

O projeto usa SQLite, um banco em arquivo (`db.sqlite3`) que fica na pasta do projeto. Ele é local de cada computador e não vem preenchido com os dados de outra máquina. Por isso, a criação das tabelas é obrigatória em toda cópia nova.

```powershell
python manage.py makemigrations
python manage.py migrate
```

Crie também um usuário administrador, usado para acessar o painel `/admin/`:

```powershell
python manage.py createsuperuser
```

Informe nome de usuário e senha (o e-mail pode ficar em branco). Ao digitar a senha, o terminal não mostra nenhum caractere, isso é normal.

## 7. Executar o sistema

```powershell
python manage.py runserver
```

Acesse no navegador: http://127.0.0.1:8000/

Para parar o servidor, pressione `Ctrl+C` no terminal.

Páginas principais:

| Endereço | Conteúdo |
|---|---|
| `/` | Login |
| `/cadastro/` | Criar conta de aluno |
| `/inicio/` | Tela inicial |
| `/tabuleiro/` | Escolha da matéria |
| `/ranking/` | Ranking geral |
| `/desempenho/` | Histórico de sessões |
| `/metas/` | Metas por disciplina |
| `/perfil/` | Perfil, vidas, sequência e conquistas |
| `/admin/` | Painel administrativo |

## 8. Cadastrar o conteúdo inicial

O sistema começa sem nenhuma matéria ou questão. O conteúdo é cadastrado pelo painel administrativo.

1. Acesse http://127.0.0.1:8000/admin/ e entre com o superusuário criado no passo 6.
2. Em **Disciplinas**, clique em Adicionar e crie ao menos uma (exemplo: Matemática). As questões da disciplina podem ser cadastradas na mesma tela.
3. Em **Questões** (ou dentro da disciplina), preencha enunciado, as quatro alternativas, a resposta correta (`a`, `b`, `c` ou `d`), o nível, o ano e a edição da prova.
4. Em **Conquistas**, cadastre as conquistas abaixo. O campo **código** precisa ser exatamente igual ao da tabela, porque o sistema usa esse código para conceder a conquista.

| Código | Nome | Descrição |
|---|---|---|
| `primeira_missao` | Primeiros passos | Complete sua primeira missão |
| `dez_missoes` | Persistente | Complete 10 missões |
| `sequencia_7_dias` | Uma semana de foco | Jogue 7 dias seguidos |
| `quinhentos_pontos` | Meio milhar | Alcance 500 pontos |

5. Crie a conta de aluno pelo formulário `/cadastro/`, e não pelo admin ou pelo shell. O formulário cria o usuário e o registro de aluno juntos. Uma conta sem registro de aluno gera erro 404 ao acessar o início ou o quiz.

O superusuário do admin é uma conta de administração. Para jogar, use uma conta criada em `/cadastro/`.

## 9. Estrutura do projeto

```
IFQUEST/
  manage.py            Comandos do Django
  requirements.txt     Dependências Python
  db.sqlite3           Banco de dados local (gerado pelo migrate)
  setup/               Configurações do projeto (settings.py, urls.py)
  cadastro/            App de cadastro de alunos
    templates/cadastro/
  jogo/                App principal: login, quiz, ranking, perfil
    models.py          Aluno, Disciplina, Questao, SessaoJogo, Meta, Ranking, Conquista
    views.py           Lógica das telas
    conquistas.py      Regras de desbloqueio de conquistas
    context_processors.py
    templates/jogo/    Páginas HTML
    static/jogo/       CSS e JavaScript
```

Configurações que o projeto espera encontrar em `setup/settings.py`:

- `'cadastro'` e `'jogo'` em `INSTALLED_APPS`
- `'jogo.context_processors.aluno_atual'` na lista `context_processors` dentro de `TEMPLATES`
- em `setup/urls.py`: `path('', include('jogo.urls'))` e `path('cadastro/', include('cadastro.urls'))`

## 10. Problemas comuns

| Erro | Causa | Solução |
|---|---|---|
| `python` não é reconhecido | Python fora do PATH | Reinstalar marcando "Add python.exe to PATH" |
| Script de ativação bloqueado | Política de execução do PowerShell | `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` |
| `No module named django` | Ambiente virtual desativado ou pacotes não instalados | Ativar o `venv` e rodar `pip install -r requirements.txt` |
| `no such table: auth_user` (ou outra tabela) | Banco sem migrations aplicadas | `python manage.py migrate` |
| `No Aluno matches the given query` | Usuário logado sem registro de aluno | Criar a conta pelo `/cadastro/` |
| `TemplateDoesNotExist` | Template fora de `templates/jogo/` ou `templates/cadastro/` | Conferir o caminho do arquivo |
| `'cadastro' is not a registered namespace` | Falta `app_name = 'cadastro'` em `cadastro/urls.py` ou o `include` em `setup/urls.py` | Conferir os dois arquivos |
| `ModuleNotFoundError: No module named 'jogo.urls'` | Arquivo `jogo/urls.py` ausente | Criar ou restaurar o arquivo |
| Página `/admin/` recusa o login | Usuário sem permissão de staff | Entrar com o superusuário criado pelo `createsuperuser` |
| Tabuleiro vazio | Nenhuma disciplina cadastrada | Cadastrar pelo `/admin/` |
| `Port 8000 is already in use` | Outro servidor rodando | Fechar o outro terminal ou usar `python manage.py runserver 8001` |

## 11. Linux e macOS

As diferenças estão apenas na instalação e na ativação do ambiente virtual.

```bash
# Instalar Python e Git (exemplo para Ubuntu/Debian)
sudo apt update
sudo apt install python3 python3-venv python3-pip git

# Baixar o projeto
git clone https://github.com/istorabct123/IFQUEST.git
cd IFQUEST

# Ambiente virtual
python3 -m venv venv
source venv/bin/activate

# Dependências e banco
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser

# Executar
python manage.py runserver
```

No macOS, o Python e o Git podem ser instalados pelo Homebrew (`brew install python git`).

## Observações para publicação

O SQLite é adequado para desenvolvimento e demonstração, mas cada computador tem o seu próprio arquivo de banco. Para que vários alunos compartilhem o mesmo progresso, o projeto precisa ser hospedado em um servidor, e é recomendável migrar para PostgreSQL. Antes de publicar, defina `DEBUG = False`, configure `ALLOWED_HOSTS` e mova `SECRET_KEY` e a senha do banco para variáveis de ambiente.
