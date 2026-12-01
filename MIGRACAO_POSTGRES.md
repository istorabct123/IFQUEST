# Runbook de migração do IFQUEST para PostgreSQL

## Estado desta etapa

O projeto está preparado para receber uma URL PostgreSQL, mas **nenhuma conexão PostgreSQL, migration ou transferência real foi executada**. `db.sqlite3` continua sendo o banco local. O deploy e a troca do banco dependem de aprovação manual.

No SQLite local, as migrations `jogo.0001` a `jogo.0009` estão aplicadas e
`jogo.0010_aluno_conquistas_publicas_and_more` está pendente. O estado do banco
de produção não foi consultado; confira-o no próprio ambiente antes de planejar
qualquer aplicação de migrations.

## Escolha o procedimento correto

### PostgreSQL de produção já existente

Use este procedimento para atualizar um banco que já contém usuários ou dados
de jogo. **Não exporte nem importe fixtures, não esvazie tabelas e não execute
o comando de remoção de conquistas descrito na seção de banco novo.**

1. Faça e verifique um backup PostgreSQL antes do deploy e da migration.
   Mantenha `DATABASE_URL` fornecida por um ambiente seguro, sem incluí-la em
   comandos salvos, arquivos do repositório ou logs:

   ```powershell
   pg_dump --format=custom --no-owner --no-acl --file="C:\backups\ifquest-pre-deploy.dump" $env:DATABASE_URL
   if ($LASTEXITCODE -ne 0) { throw "pg_dump falhou" }
   pg_restore --list "C:\backups\ifquest-pre-deploy.dump" | Select-Object -First 10
   ```

2. Implante o código sem executar migrations automaticamente no build ou na
   inicialização. Confirme no serviço que `DEBUG=False`, `DATABASE_URL` aponta
   para o PostgreSQL existente e as variáveis de produção estão configuradas.
3. No ambiente conectado ao banco correto, execute `python manage.py
   showmigrations jogo` e `python manage.py migrate --plan`. Confirme que a
   migration anterior `0009` está aplicada e revise todas as operações
   pendentes. Se houver migrations pendentes além da esperada, pare e avalie
   cada uma antes de prosseguir.
4. Após o backup verificado e a autorização operacional, aplique as migrations
   pendentes com `python manage.py migrate --noinput`. A migration `0010`
   adiciona campos de privacidade com valores padrão e tabelas sociais novas;
   ela não apaga ou transforma usuários, questões, respostas, sessões, metas,
   pontuação, ranking ou conquistas existentes.
5. Valide o serviço e compare contagens/relacionamentos importantes com os
   registros do backup. Se precisar reverter o código, mantenha o PostgreSQL
   como fonte de verdade; não reverta a migration nem restaure um backup antigo
   sem um plano explícito para preservar gravações feitas depois dele.

### PostgreSQL novo e vazio (migração de dados do SQLite)

O procedimento de exportação/importação abaixo é somente para migrar uma cópia
SQLite para um **destino PostgreSQL novo, isolado e comprovadamente vazio**.
Não é um procedimento de atualização de produção existente. Faça primeiro um
ensaio em staging e mantenha cópias e fixtures fora do repositório, com acesso
restrito.

## Modelos, migrations e dependências

Os modelos ativos ficam em `jogo/models.py`; `cadastro/models.py` não define modelos próprios. O cadastro de autenticação usa `auth.User`. Os modelos do jogo abrangem alunos, disciplinas, questões, sessões de jogo, respostas, metas, ranking, conteúdos, progresso e conquistas.

As migrations `0001` a `0009` de `jogo` estão aplicadas no SQLite local; a
`0010` está pendente. As migrations usam operações Django portáveis, sem SQL
específico de SQLite. A migration `0005_achievements` cria oito conquistas
iniciais com `get_or_create`; isso só precisa ser considerado ao importar para
um destino novo e vazio.

Foram adicionados `dj-database-url==3.1.2` e `psycopg2-binary==2.9.13` a `requirements.txt`. Ambos instalaram no ambiente local (Python 3.15.2), incluindo wheel do driver PostgreSQL. O parsing de uma URL PostgreSQL foi validado, mas não houve conexão a um servidor PostgreSQL.

## Configuração da aplicação

- Sem `DATABASE_URL`, `DEBUG=True` continua usando `db.sqlite3`.
- Com `DATABASE_URL`, Django usa a URL; conexões persistentes duram até 600 segundos e têm health checks.
- Em produção (`DEBUG=False`), `DATABASE_URL` é obrigatório e deve apontar para PostgreSQL. Uma URL SQLite é rejeitada.
- Em produção, a conexão solicita SSL. Use a URL interna PostgreSQL fornecida pelo Render quando a aplicação estiver no Render.

Não há configuração de migrations automáticas no comando de build ou de inicialização.

## Compatibilidade e riscos encontrados

- As relações usam `ForeignKey`, `OneToOneField`, constraints únicas, `BigAutoField`, campos numéricos, datas e texto usuais do Django. A importação de fixture preservou chaves primárias e relações no ensaio local.
- SQLite é menos estrito que PostgreSQL quanto a limites de `CharField` e inteiros. Uma verificação sobre cópia do banco examinou 505 valores: não encontrou textos acima dos limites dos campos nem violações de faixa inteira. Isso descreve apenas a cópia testada; repita a verificação antes da migração definitiva.
- `PRAGMA integrity_check` e `PRAGMA foreign_key_check` passaram na cópia. PostgreSQL aplicará as constraints durante a importação; dados inconsistentes interromperão o processo.
- `select_for_update()` em `achievement_service.py` terá bloqueio efetivo no PostgreSQL, diferentemente da semântica limitada de SQLite. Faça testes de concorrência em staging.
- O SQLite pode tolerar valores que não satisfazem as escolhas declaradas em `choices`; essas escolhas não são necessariamente constraints no banco. Verifique valores fora das opções antes de ativar a aplicação.
- A migration `0005` já cria conquistas no destino. O procedimento abaixo remove **somente essas linhas recém-criadas em um destino vazio**, depois do teste explícito, para evitar colisões de IDs/códigos e poder importar os valores atuais do SQLite. Nunca execute essa limpeza em um destino com dados de alunos.
- O fixture exclui as sessões internas do Django (`sessions.Session`) e os logs do admin; os registros de sessões de jogo (`jogo.SessaoJogo`) são incluídos. Alunos precisarão autenticar-se novamente após a troca.

## Procedimento: transferir SQLite para um PostgreSQL novo e vazio

Execute primeiro em staging. Faça uma janela sem gravações durante a cópia/exportação para obter um estado consistente. Guarde backups e fixtures fora do repositório, com acesso restrito: eles contêm dados pessoais e hashes de senha.

### 1. Fazer e conferir uma cópia de segurança SQLite

Use o backup API do SQLite, em vez de copiar um banco que possa estar aberto. Substitua o caminho de destino por uma pasta segura com espaço disponível:

```powershell
python -c "import sqlite3; src=sqlite3.connect('db.sqlite3'); dst=sqlite3.connect(r'C:\backups\ifquest.sqlite3'); src.backup(dst); dst.close(); src.close()"
```

Confirme na cópia:

```powershell
python -c "import sqlite3; c=sqlite3.connect(r'C:\backups\ifquest.sqlite3'); print(c.execute('PRAGMA integrity_check').fetchone()[0]); print(c.execute('PRAGMA foreign_key_check').fetchall()); c.close()"
```

O resultado esperado é `ok` e uma lista vazia. Confirme também que `showmigrations` não mostra migrations pendentes na origem.

### 2. Exportar a cópia, preservando IDs

Use `DATABASE_URL` apenas no terminal/processo de exportação para apontar à cópia. No exemplo, o arquivo de fixture também fica fora do repositório:

```powershell
$env:DATABASE_URL = "sqlite:///C:/backups/ifquest.sqlite3"
python manage.py dumpdata --natural-foreign --exclude=contenttypes --exclude=auth.permission --exclude=sessions --exclude=admin.logentry --output="C:\backups\ifquest-data.json"
Remove-Item Env:DATABASE_URL
```

`--natural-foreign` permite resolver referências a permissões e tipos de conteúdo recriados pelas migrations, enquanto a ausência de `--natural-primary` mantém as chaves primárias dos registros. Não exclua `jogo.SessaoJogo`, respostas, progresso ou conquistas.

### 3. Preparar um PostgreSQL vazio

Crie um PostgreSQL gerenciado no Render e mantenha a URL de conexão como segredo. Antes de importar, configure no ambiente de execução:

- `DATABASE_URL`: URL PostgreSQL do Render;
- `DEBUG=False`;
- `SECRET_KEY`, `ALLOWED_HOSTS` e `CSRF_TRUSTED_ORIGINS` conforme o domínio.

Confirme que `DATABASE_URL` é o banco de destino correto e vazio. Só então rode manualmente:

```powershell
python manage.py check
python manage.py migrate --noinput
```

Esses comandos criam o esquema e as permissões no destino; não os execute na origem SQLite.

### 4. Evitar conflito com as conquistas iniciais

`migrate` cria as oito conquistas padrão da migration `0005`. Antes de carregar o fixture, confirme que o destino está vazio para usuários e dados de jogo e contém **exatamente** as oito linhas padrão. Só no destino recém-criado, execute:

```powershell
python manage.py shell -c "from django.contrib.auth.models import Group, User; from jogo.models import Aluno, Conquista, ConquistaAluno, Conteudo, Disciplina, Meta, ProgressoConteudo, Questao, Ranking, RespostaAluno, SessaoJogo; models=(Aluno, ConquistaAluno, Conteudo, Disciplina, Meta, ProgressoConteudo, Questao, Ranking, RespostaAluno, SessaoJogo); expected={'primeiro-passo','em-chamas','estudioso','mente-brilhante','especialista','polivalente','perfeccionista','incansavel'}; assert not User.objects.exists() and not Group.objects.exists() and not any(m.objects.exists() for m in models); assert set(Conquista.objects.values_list('codigo', flat=True)) == expected; Conquista.objects.all().delete()"
```

Se qualquer assertion falhar, **pare** e não apague dados. Depois da conferência, carregue o fixture uma única vez:

```powershell
python manage.py loaddata "C:\backups\ifquest-data.json"
```

### 5. Validar dados e funcionalidades

Antes e depois da carga, gere uma tabela de contagens para `auth.User`, `auth.Group` e todos os modelos listados em `jogo/models.py`; compare cada modelo, não apenas o total geral. Confira também:

- IDs mínimo/máximo e quantidade de linhas por modelo;
- relações `Aluno.usuario`, `Ranking.aluno`, sessões/respostas, disciplina/questão/conteúdo, pré-requisitos, progresso e conquistas por aluno;
- memberships de grupos/permissões do Django;
- que a próxima inserção em cada tabela com sequência receba ID maior que o máximo importado;
- `python manage.py check` e `python manage.py test cadastro.tests jogo.tests`;
- em staging, login com conta importada, abrir quiz, responder questão, verificar sessão/resposta/pontuação, ranking, meta, conteúdo/progresso e desbloqueio de conquista.

Não use o arquivo SQLite original para esses testes; use staging e contas de teste controladas.

## Backup e rollback

1. Mantenha uma cópia SQLite verificada e imutável, além do fixture protegido.
2. Antes de abrir o sistema aos alunos, faça também um backup PostgreSQL e valide o restore em outro banco de teste. Estes comandos são apenas para a etapa futura, depois de criar PostgreSQL; mantenha os arquivos fora do repositório:

   ```powershell
   $env:DATABASE_URL = "<URL do PostgreSQL de origem>"
   pg_dump --format=custom --no-owner --file="C:\backups\ifquest-before-cutover.dump" $env:DATABASE_URL
   $env:RESTORE_DATABASE_URL = "<URL de um banco PostgreSQL de teste vazio>"
   pg_restore --no-owner --no-privileges --dbname="$env:RESTORE_DATABASE_URL" "C:\backups\ifquest-before-cutover.dump"
   Remove-Item Env:DATABASE_URL
   Remove-Item Env:RESTORE_DATABASE_URL
   ```

   O destino do restore precisa estar vazio; não use `--clean` contra o banco de produção.
3. Faça a troca em janela controlada. Se a carga falhar antes do tráfego, mantenha SQLite intacto e descarte/recrie apenas o destino PostgreSQL comprovadamente vazio.
4. Após haver gravações no PostgreSQL, **não** volte a apontar a aplicação para o SQLite antigo: isso perderia as novas respostas e progresso. Faça rollback do código mantendo o PostgreSQL como fonte de verdade; qualquer restauração do banco precisa reconciliar gravações posteriores ao backup.

## Teste feito nesta etapa

Foi feita uma cópia temporária do SQLite, exportada com o comando proposto e importada em outra base SQLite temporária com migrations aplicadas. O teste removeu as oito conquistas sem dependências **apenas na base de teste vazia**, carregou o fixture e comparou contagens, IDs, campos, chaves estrangeiras e relações muitos-para-muitos de usuário/grupo. Os hashes e contagens coincidiram para 13 modelos; `foreign_key_check` passou. Cópia, fixture e destino temporários foram removidos; o SQLite original permaneceu inalterado.

Isso valida o fluxo de fixtures no Django e os dados atuais, mas **não substitui um ensaio em PostgreSQL real**. A criação do banco gerenciado, conexão, importação em staging, backup/restore PostgreSQL e testes de login/jogo ainda dependem de intervenção manual.
