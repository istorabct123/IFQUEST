# IFQuest

Plataforma web de estudos gamificada, desenvolvida em Django. O aluno escolhe uma disciplina, responde questões, acumula pontos e acompanha vidas, sequência de dias, conquistas, metas, ranking e desempenho.

Este guia leva do zero (computador sem nada instalado) até o sistema rodando no navegador. Os comandos são para Windows (PowerShell); no final há as diferenças para Linux e macOS.

Para entender a arquitetura e o papel de cada arquivo, pasta, model, view e template, consulte o [Guia do projeto](./GUIA_DO_PROJETO.md).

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

Se o arquivo `requirements.txt` não estiver disponível, instale o Django diretamente:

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
| `/mapa-de-estudos/` | Trilhas e progresso por disciplina |
| `/conteudo/<id>/` | Material, prática e avaliação de um conteúdo |
| `/conquistas/` | Medalhas, desafios e progresso das conquistas |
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
4. A migration cria oito conquistas iniciais automaticamente. Em **Conquistas**, um administrador pode alterar a descrição, o critério, a quantidade necessária, a recompensa em XP e o estado ativo. A relação de cada aluno com cada conquista é criada quando houver progresso e não permite desbloqueio duplicado.

### Trilha de Conhecimento

As migrations da trilha são aditivas: elas criam as tabelas de conteúdo e progresso e acrescentam a relação opcional entre questão e conteúdo, sem apagar disciplinas, questões ou sessões já existentes. Depois de atualizar o projeto, aplique as migrations:

```powershell
python manage.py migrate
```

O mapa usa o conteúdo curricular cadastrado no admin; nenhum assunto didático fictício é criado automaticamente. Para preparar as trilhas:

1. Em **Conteúdos**, crie cada etapa informando disciplina, título, ordem, material teórico e, se necessário, exemplos práticos.
2. Para liberar etapas em sequência, selecione um **pré-requisito** da mesma disciplina, com ordem anterior. Etapas sem pré-requisito ficam disponíveis.
3. Em **Questões**, associe cada questão à disciplina e ao **conteúdo** correspondente. Essas questões serão usadas na prática e na avaliação da etapa.
4. Acesse `/mapa-de-estudos/` com uma conta de aluno. O progresso é individual; praticar mostra correção sem contar tentativa, enquanto enviar a avaliação registra o resultado. O conteúdo é concluído a partir de 80% e a primeira conclusão concede XP pelas respostas corretas.

### Conquistas

As conquistas consideram respostas do quiz e das atividades da trilha. A conclusão de uma sessão verifica quizzes sem erros; avaliações verificam conteúdos concluídos e aproveitamento por disciplina. Os eventos atualizam apenas os critérios relacionados, e recompensas são somadas à pontuação e ao ranking existentes.

| Conquista inicial | Como testar |
|---|---|
| Primeiro passo | Responda a uma questão do quiz ou da trilha. |
| Em chamas | Registre atividade em três dias consecutivos. |
| Estudioso | Conclua dez conteúdos com pelo menos 80%. |
| Mente brilhante | Acerte vinte questões. |
| Especialista | Alcance o aproveitamento configurado em uma disciplina. |
| Polivalente | Responda questões em cinco disciplinas diferentes. |
| Perfeccionista | Termine uma sessão de quiz sem erros. |
| Incansável | Responda a cem questões. |

Para validar a página, progresso individual, critérios e recompensas:

```powershell
python manage.py test jogo.tests.AchievementTests
```

O cadastro de respostas individuais antigas da trilha não existia antes desta migration; por isso, os contadores adicionados começam em zero para registros existentes e passam a contar as respostas enviadas após a atualização.

Para validar as regras da trilha:

```powershell
python manage.py test jogo.tests.KnowledgeTrailTests
```

5. Crie a conta de aluno pelo formulário `/cadastro/`, e não pelo admin ou pelo shell. O formulário cria o usuário e o registro de aluno juntos. Uma conta sem registro de aluno gera erro 404 ao acessar o início ou o quiz.

O superusuário do admin é uma conta de administração. Para jogar, use uma conta criada em `/cadastro/`.

## 9. Estrutura do projeto

```
IFQUEST/
  manage.py            Comandos do Django
  requirements.txt    Dependências Python
  GUIA_DO_PROJETO.md   Guia da estrutura e do código
  db.sqlite3           Banco de dados local (gerado pelo migrate)
  setup/               Configurações do projeto (settings.py, urls.py)
  cadastro/            App de cadastro de alunos
    templates/cadastro/
  jogo/                App principal: login, quiz, ranking, perfil
    models.py          Aluno, Disciplina, Conteudo, ProgressoConteudo, Conquista, Questao, SessaoJogo, Meta, Ranking
    views.py           Lógica das telas
    achievement_service.py Regras de progresso, desbloqueio e recompensa de conquistas
    templates/jogo/    Páginas HTML
    static/jogo/       CSS e JavaScript
```

Configurações que o projeto espera encontrar em `setup/settings.py`:

- `'cadastro'` e `'jogo'` em `INSTALLED_APPS`
- em `setup/urls.py`: `path('', include('jogo.urls'))` e `path('cadastro/', include('cadastro.urls'))`
- templates dentro dos apps carregados por `APP_DIRS = True`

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

## Comunidade e privacidade

A área social do aplicativo usa a API autenticada em `/api/v1/community/`.
Novos perfis começam privados; o próprio aluno pode alterar o nome público e
autorizar separadamente a visibilidade do perfil, das estatísticas e das
conquistas. Matrícula, e-mail, telefone, curso e nome legal não são incluídos
nos payloads públicos. Perfis privados não aparecem na busca nem podem ser
consultados ou seguidos; não há fluxo de solicitação de seguimento para contas
privadas.

Endpoints disponíveis:

- `GET /community/students/?search=<nome-ou-usuario>&page=<n>`: busca paginada
  dos perfis públicos.
- `GET /community/students/<id>/`: perfil público com estatísticas e conquistas
  apenas quando autorizadas pelo titular.
- `GET /community/students/<id>/followers/` e
  `/community/students/<id>/following/`: relações públicas paginadas.
- `POST` e `DELETE /community/students/<id>/follow/`: seguir e deixar de seguir.
- `GET` e `PATCH /community/privacy/`: preferências do próprio aluno.
- `POST` e `DELETE /community/students/<id>/block/` e
  `GET /community/blocked/`: bloquear, desbloquear e consultar bloqueios.
- `POST /community/students/<id>/report/`: registrar denúncia para análise no
  Django Admin.

Os campos e relacionamentos sociais são adicionados pela migração
`jogo/migrations/0010_aluno_conquistas_publicas_and_more.py`. Em implantação,
revise e aplique as migrações pelo procedimento operacional do ambiente; elas
não são executadas automaticamente no Render.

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

## Publicação no Render

O projeto usa `setup.wsgi:application` como ponto de entrada WSGI. No serviço Web do Render, configure:

**Build Command**

```sh
pip install -r requirements.txt && python manage.py collectstatic --noinput
```

**Start Command**

```sh
gunicorn setup.wsgi:application
```

Cadastre no Render as variáveis `SECRET_KEY` (gerada pelo Render ou um valor aleatório forte), `DEBUG=False`, `ALLOWED_HOSTS` (o domínio `.onrender.com` e domínios próprios, separados por vírgula) e `CSRF_TRUSTED_ORIGINS` (origens HTTPS completas, separadas por vírgula). Para enviar e-mails, configure também `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS` e `DEFAULT_FROM_EMAIL` com os dados do provedor SMTP; os valores do `.env.example` são apenas exemplos. O arquivo `.env.example` documenta os nomes e o formato para desenvolvimento local. Não execute migrations automaticamente no build ou na inicialização.

O desenvolvimento continua usando SQLite; em produção, configure `DATABASE_URL` com PostgreSQL. O disco local do Render não é armazenamento persistente garantido. O procedimento de backup, exportação, importação, validação e rollback está em [MIGRACAO_POSTGRES.md](./MIGRACAO_POSTGRES.md). Nenhuma transferência ou migration no banco original é feita automaticamente.
