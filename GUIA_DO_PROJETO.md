# Guia do projeto IFQUEST

Este documento explica a organização do IFQUEST, o papel dos arquivos principais e o caminho que uma requisição percorre. Os caminhos abaixo são relativos à pasta que contém `manage.py`.

## 1. Visão geral

O IFQUEST é uma aplicação web em Django. O navegador envia uma requisição; as URLs encaminham essa requisição para uma view; a view consulta ou altera os models e escolhe um template; o template gera o HTML, que recebe os estilos e scripts estáticos.

```text
Navegador
  -> setup/urls.py
  -> jogo/urls.py ou cadastro/urls.py
  -> jogo/views.py ou cadastro/views.py
  -> jogo/models.py e banco SQLite
  -> templates HTML
  -> jogo/static/
```

O app `jogo` concentra as funcionalidades e os dados de estudo. O app `cadastro` contém o formulário de criação de conta. A conta de autenticação é o `User` padrão do Django; os dados acadêmicos do aluno ficam no model `Aluno`, em `jogo/models.py`.

## 2. Mapa de pastas

```text
IFQUEST/
├── manage.py
├── requirements.txt
├── README.md
├── GUIA_DO_PROJETO.md
├── setup/                 Configuração Django do projeto
├── cadastro/              Fluxo de criação de conta
│   ├── migrations/
│   └── templates/cadastro/
├── jogo/                  Funcionalidades principais
│   ├── migrations/        Histórico do esquema do banco
│   ├── static/jogo/       CSS e JavaScript
│   └── templates/jogo/    Páginas HTML
├── db.sqlite3             Banco local de desenvolvimento
├── venv/                  Ambiente Python local
└── arquivos/pastas na raiz que são scaffolding legado
```

`venv/`, `db.sqlite3`, `__pycache__/` e arquivos compilados não são código-fonte para editar. O banco contém dados locais; não o apague para atualizar o esquema. O `.gitignore` indica arquivos locais ou gerados que não devem ser incluídos no Git.

## 3. Arquivos da raiz

| Caminho | Função |
|---|---|
| `manage.py` | Comando de entrada do Django. Define `setup.settings` como configuração e encaminha comandos como `runserver`, `migrate` e `test`. |
| `requirements.txt` | Lista de pacotes Python necessários. |
| `README.md` | Instruções de instalação, execução, administração e uso das funcionalidades. |
| `GUIA_DO_PROJETO.md` | Este guia de arquitetura e arquivos. |
| `.gitignore` | Evita versionar banco SQLite, ambiente virtual, caches e outros arquivos locais. |
| `db.sqlite3` | Banco SQLite usado no desenvolvimento. O Django cria/atualiza suas tabelas pelas migrations. |
| `venv/` | Ambiente virtual local com Python e dependências instaladas; não deve ser editado nem enviado ao Git. |

### Arquivos e pastas legados na raiz

Também existem `admin.py`, `apps.py`, `models.py`, `tests.py`, `urls.py`, `views.py`, `migrations/` e `templates/` diretamente na raiz. Eles são arquivos de scaffold/rascunho e **não são os módulos ativos do site**. A configuração efetiva é `setup.settings`, que instala os apps `cadastro` e `jogo`, e `setup.urls`, que inclui os arquivos `cadastro/urls.py` e `jogo/urls.py`.

Por isso, ao mudar uma view, model, URL ou template, use os arquivos dentro de `cadastro/` ou `jogo/`. A pasta raiz `templates/` não está listada em `TEMPLATES['DIRS']`; já os templates dentro de `cadastro/templates/` e `jogo/templates/` são encontrados por `APP_DIRS=True`. Não apague os arquivos legados sem confirmar que nenhum script externo depende deles.

| Caminho legado na raiz | Situação atual |
|---|---|
| `admin.py` | Scaffold de administração; o arquivo ativo é `jogo/admin.py`. |
| `apps.py` | Configuração antiga; as configurações ativas ficam em `cadastro/apps.py` e `jogo/apps.py`. |
| `models.py` | Scaffold vazio; os models em uso ficam em `jogo/models.py`. |
| `tests.py` | Scaffold vazio; os testes ficam nos apps. |
| `urls.py` | Rota duplicada antiga; o roteador principal é `setup/urls.py`. |
| `views.py` | Cópia antiga do cadastro; o fluxo ativo está em `cadastro/views.py`. |
| `migrations/` | Contém apenas o inicializador; migrations de domínio ficam em `jogo/migrations/`. |
| `templates/cadastro/cadastro.html` | Cópia fora das pastas de templates dos apps; não é a tela ativa. |

## 4. Configuração do projeto: `setup/`

| Caminho | Função |
|---|---|
| `setup/__init__.py` | Marca `setup` como pacote Python. |
| `setup/settings.py` | Configura apps instalados, middleware, templates, SQLite, idioma, fuso horário, arquivos estáticos e autenticação. Também carrega variáveis de `.env` quando disponíveis. |
| `setup/urls.py` | Roteador principal. Envia `/admin/` ao admin do Django, as demais rotas do jogo a `jogo.urls` e `/cadastro/` a `cadastro.urls`. |
| `setup/asgi.py` | Ponto de entrada ASGI para servidores compatíveis com aplicações assíncronas. |
| `setup/wsgi.py` | Ponto de entrada WSGI para servidores web tradicionais. |

Em desenvolvimento, `DEBUG` assume `True` e hosts locais são permitidos por padrão. O `.env` opcional é lido da raiz do projeto; em produção, configure `SECRET_KEY`, `DEBUG=False`, `ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS` no ambiente. Sem `SECRET_KEY`, a configuração de produção falha intencionalmente.

## 5. App de cadastro: `cadastro/`

| Caminho | Função |
|---|---|
| `cadastro/__init__.py` | Marca o diretório como pacote Python. |
| `cadastro/apps.py` | Define `CadastroConfig`, a configuração do app `cadastro`. |
| `cadastro/urls.py` | Declara a rota do formulário de cadastro (`cadastro:cadastro`). |
| `cadastro/views.py` | A função `index` valida os dados, impede nomes de usuário/matrículas duplicados e cria o `User` e o `Aluno` numa transação. |
| `cadastro/models.py` | Atualmente não define models próprios. O perfil acadêmico pertence ao app `jogo`; a autenticação usa `django.contrib.auth.models.User`. |
| `cadastro/admin.py` | Atualmente não registra models próprios no admin. |
| `cadastro/tests.py` | Testa cadastro válido, aviso verde de sucesso e conflitos de nome de usuário. |
| `cadastro/migrations/__init__.py` | Marca a pasta de migrations do app. Não há models próprios do cadastro para migrar neste momento. |
| `cadastro/templates/cadastro/cadastro.html` | Formulário ativo para criar uma conta de aluno. |

Fluxo de cadastro: `/cadastro/` → `cadastro/urls.py` → `cadastro.views.index` → criação de `User` e `jogo.Aluno` → redirecionamento para o login.

## 6. App principal: `jogo/`

### Arquivos Python

| Caminho | O que faz |
|---|---|
| `jogo/__init__.py` | Marca `jogo` como pacote Python. |
| `jogo/apps.py` | Declara `JogoConfig` com `name = 'jogo'`. É a configuração do app para o Django; **não contém regras do jogo**. |
| `jogo/models.py` | Define as entidades do sistema, relações, validações e estados persistidos no banco. |
| `jogo/views.py` | Implementa as páginas e ações HTTP: login, início, tabuleiro, trilha, quiz, respostas, resultado, perfil, metas e ranking. |
| `jogo/urls.py` | Associa endereços nomeados às views do jogo. |
| `jogo/admin.py` | Registra disciplinas, questões, conteúdos, progresso, conquistas e outras entidades no painel `/admin/`. |
| `jogo/achievement_service.py` | Calcula critérios das conquistas, atualiza o progresso individual e concede XP uma única vez, sincronizando o ranking existente. |
| `jogo/tests.py` | Testa vidas/streak, trilha, conquistas, isolamento entre alunos e opções do admin de questões. |

### Models em `jogo/models.py`

| Model/classe | Responsabilidade |
|---|---|
| `Disciplina` | Matéria, como Matemática ou História. Relaciona questões e conteúdos. |
| `Questao` | Enunciado, quatro alternativas, alternativa correta, nível, origem e, opcionalmente, conteúdo da trilha. Os valores internos da resposta correta são `a`, `b`, `c` e `d`. |
| `SessaoJogo` | Uma sessão de quiz do aluno em uma disciplina: início/fim, pontos, nota e tempo médio. |
| `RespostaAluno` | Resposta dada em uma sessão, indicando alternativa escolhida, acerto e tempo. |
| `Aluno` | Perfil acadêmico ligado a um `User`: matrícula, curso, XP, vidas e sequência de dias. Também calcula streak, recupera vidas e registra atividade. |
| `Conteudo` | Etapa curricular de uma disciplina, com ordem, material, exemplos e pré-requisito opcional. |
| `ProgressoConteudo` | Estado individual de um aluno num conteúdo, tentativas, aproveitamento, conclusão e contadores de respostas. A combinação aluno/conteúdo é única. |
| `Conquista` | Catálogo configurável de medalhas, categorias, critérios, quantidade e recompensa. |
| `ConquistaAluno` | Progresso e desbloqueio de uma conquista para um aluno. A combinação aluno/conquista é única. |
| `Meta` | Nota-alvo que o aluno definiu para uma disciplina. |
| `Ranking` | Pontuação acumulada e tempo médio usados na classificação. Sincronizado com o XP do aluno. |

### Funções importantes em `jogo/views.py`

- `_disciplinas_com_progresso`: prepara questões respondidas e percentual por disciplina.
- `_notificar_conquistas`: transforma novos desbloqueios em mensagens para a interface.
- `inicio`, `tabuleiro`, `mapa_estudos`, `conquistas`: carregam os painéis e seus resumos.
- `conteudo`: mostra teoria e exercícios; registra prática/avaliação e conclui a etapa a partir de 80%.
- `quiz`, `responder`, `resultado`: criam a sessão, recebem respostas e finalizam pontos, nota e ranking.
- `perfil`, `desempenho`, `metas`, `ranking`: mostram e atualizam as outras áreas do aluno.
- `login_view`, `logout_view`: usam o sistema de autenticação do Django.

As páginas do aluno usam `@login_required` e procuram o `Aluno` correspondente ao usuário autenticado. O serviço de conquistas é chamado nos eventos relevantes, não em todas as páginas.

### Serviço de conquistas

Em `jogo/achievement_service.py`:

- `_metricas_aluno` agrega respostas, conteúdos, disciplinas, streak e quizzes perfeitos.
- `atualizar_conquistas` atualiza somente os critérios solicitados pelo evento; cria ou atualiza `ConquistaAluno`; marca desbloqueios; soma a recompensa em `Aluno.pontuacao_total` e atualiza `Ranking`.

A migration `0005_achievements.py` inclui oito conquistas iniciais. Os critérios, limites e recompensas são administráveis; os tipos de critério disponíveis são definidos em `Conquista.Criterio`.

## 7. URLs principais

As rotas completas são declaradas em `jogo/urls.py` e `cadastro/urls.py`:

| Endereço | Nome da rota | Destino |
|---|---|---|
| `/` | `jogo:login` | Login |
| `/cadastro/` | `cadastro:cadastro` | Criar conta |
| `/inicio/` | `jogo:inicio` | Painel inicial |
| `/tabuleiro/` | `jogo:tabuleiro` | Seleção de disciplina |
| `/mapa-de-estudos/` | `jogo:mapa_estudos` | Trilha e filtros |
| `/conteudo/<id>/` | `jogo:conteudo` | Teoria, exercícios e avaliação |
| `/quiz/<disciplina_id>/` | `jogo:quiz` | Sessão de questões |
| `/responder/<questao_id>/` | `jogo:responder` | Registra uma resposta |
| `/resultado/<sessao_id>/` | `jogo:resultado` | Finaliza uma sessão |
| `/conquistas/` | `jogo:conquistas` | Catálogo e progresso individual |
| `/ranking/` | `jogo:ranking` | Classificação por pontuação |
| `/desempenho/` | `jogo:desempenho` | Histórico de sessões |
| `/perfil/` | `jogo:perfil` | Resumo do aluno |
| `/metas/` | `jogo:metas` | Metas por disciplina |
| `/admin/` | admin do Django | Cadastro de conteúdo e administração |

## 8. Templates e arquivos estáticos

`jogo/templates/jogo/base.html` é o layout compartilhado: inclui Bootstrap, menu desktop/mobile, mensagens e bloco onde cada página encaixa seu conteúdo.

| Caminho | Página/uso |
|---|---|
| `jogo/templates/jogo/login.html` | Entrar na plataforma. |
| `jogo/templates/jogo/cadastro.html` | Formulário antigo associado a uma view não ligada nas rotas atuais; o cadastro ativo está em `cadastro/templates/cadastro/cadastro.html`. |
| `jogo/templates/jogo/inicio.html` | Painel do aluno. |
| `jogo/templates/jogo/tabuleiro.html` | Lista de disciplinas para iniciar um quiz. |
| `jogo/templates/jogo/quiz.html` | Questão atual, vidas e feedback da resposta. |
| `jogo/templates/jogo/resultado.html` | Resumo de uma sessão finalizada. |
| `jogo/templates/jogo/mapa_estudos.html` | Conteúdos agrupados por disciplina, filtros e progresso. |
| `jogo/templates/jogo/conteudo.html` | Teoria, exemplos, prática, avaliação e progresso de uma etapa. |
| `jogo/templates/jogo/conquistas.html` | Medalhas, categorias e progresso das conquistas. |
| `jogo/templates/jogo/ranking.html` | Classificação dos alunos. |
| `jogo/templates/jogo/desempenho.html` | Desempenho e histórico. |
| `jogo/templates/jogo/perfil.html` | Dados e resumo de progresso do aluno. |
| `jogo/templates/jogo/metas.html` | Visualização e criação de metas. |
| `jogo/templates/jogo/materias.html` | Template legado, não renderizado pelas views atuais. |
| `jogo/templates/jogo/missoes.html` | Template legado, não renderizado pelas views atuais. |
| `jogo/templates/jogo/questao.html` | Template legado de questão, sem view atual que o renderize. |

| Caminho | Função |
|---|---|
| `jogo/static/jogo/css/style.css` | Identidade visual IFQUEST, layout responsivo, componentes e estilos de cada página. |
| `jogo/static/jogo/js/quiz.js` | Ponto de extensão JavaScript do quiz; atualmente contém apenas inicialização/placeholder. |

Os templates usam tags Django, por exemplo `{% url 'jogo:perfil' %}` para gerar um link a partir do nome da rota, `{% static ... %}` para arquivos estáticos e `{{ aluno.pontuacao_total }}` para imprimir dados do contexto.

## 9. Migrations e banco de dados

Migrations são versões incrementais do esquema do banco. As do app ativo ficam em `jogo/migrations/`:

| Migration | Alteração principal |
|---|---|
| `0001_initial.py` | Estrutura inicial: aluno, disciplina, questão, sessão, resposta, meta e ranking. |
| `0002_alter_questao_fonte.py` | Ajusta o campo de fonte da questão. |
| `0003_aluno_lives_streak.py` | Acrescenta vidas e sequência de dias ao aluno. |
| `0004_knowledge_trail.py` | Cria conteúdos/progresso e associa questão a conteúdo. |
| `0005_achievements.py` | Cria catálogo e progresso de conquistas, contadores e conquistas iniciais. |
| `0006_alter_questao_resposta_correta.py` | Torna explícitos os rótulos “Alternativa A–D” no campo de resposta correta. |

Para aplicar alterações de esquema:

```powershell
python manage.py migrate
```

Não apague `db.sqlite3` para aplicar migrations: o Django preserva os dados compatíveis. O arquivo `migrations/` diretamente na raiz não é o histórico ativo do app `jogo`.

## 10. Testes e comandos úteis

Execute os comandos na pasta que contém `manage.py`, com o ambiente virtual ativado:

```powershell
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test cadastro.tests jogo.tests
python manage.py runserver
```

`check` valida configuração; `makemigrations --check --dry-run` verifica se os models e migrations estão sincronizados sem criar arquivos; `test` roda os testes de cadastro e jogo; `runserver` inicia o servidor local.

Para instalar dependências neste repositório, use o arquivo `requirements.txt`:

```powershell
python -m pip install -r requirements.txt
```

## 11. Conceitos do código e testes

- **Model:** classe Python que representa uma tabela e suas regras. `ForeignKey` liga registros, como uma questão à disciplina; `OneToOneField` limita a um registro relacionado, como o perfil `Aluno` de cada `User`.
- **View:** recebe a requisição HTTP, valida dados, chama models/serviços e retorna uma página (`render`) ou redirecionamento (`redirect`).
- **Template:** HTML com tags Django. `{% csrf_token %}` protege formulários POST; `{% url %}` usa o nome da rota para evitar URLs codificadas manualmente.
- **Migration:** alteração versionada do esquema. Editar `models.py` não altera a tabela até criar e aplicar uma migration.
- **`@login_required`:** exige usuário autenticado antes de permitir acesso a uma view.
- **Mensagens:** `django.contrib.messages` mostra confirmações e erros após ações, como cadastro, avaliação ou desbloqueio.

Os grupos de testes em `jogo/tests.py` são:

| Classe | O que cobre |
|---|---|
| `StreakAndLivesTests` | Vidas, respostas duplicadas, sequência diária, perfil, painel e progresso por matéria. |
| `KnowledgeTrailTests` | Filtros e privacidade, pré-requisitos, validações, avaliação de 80%, XP e recomendações de revisão. |
| `AchievementTests` | Critérios, desbloqueio, recompensa única, notificação e isolamento entre alunos. |
| `QuestionAdminTests` | Rótulos e valores das alternativas no formulário de administração. |
| `CadastroTests` em `cadastro/tests.py` | Cadastro válido, usuário duplicado e confirmação verde no login. |

## 12. Onde alterar uma funcionalidade

| Objetivo | Arquivos/pastas para começar |
|---|---|
| Criar ou alterar uma rota | `jogo/urls.py` ou `cadastro/urls.py`, depois a view correspondente. |
| Alterar regras de negócio/consultas | `jogo/views.py` ou `jogo/achievement_service.py`. |
| Criar ou mudar dados persistidos | `jogo/models.py`, depois criar migration e testar. |
| Alterar formulários de administração | `jogo/admin.py`. |
| Alterar conteúdo ou aparência de uma página | `jogo/templates/jogo/` e `jogo/static/jogo/css/style.css`. |
| Alterar autenticação/cadastro | `cadastro/views.py`, `cadastro/urls.py` e `cadastro/templates/cadastro/`. |
| Confirmar que algo não regrediu | `cadastro/tests.py` e `jogo/tests.py`. |

Uma mudança típica percorre: model (se houver dado novo) → migration → view/serviço → URL → template → CSS → teste.
