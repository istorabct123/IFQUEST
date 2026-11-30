import hashlib
import json
import unicodedata
from collections import Counter

from django.db import transaction
from django.core.exceptions import ValidationError
from django.conf import settings

from jogo.models import (
    ImportacaoApostila,
    OrigemQuestao,
    Questao,
)


MAX_JSON_SIZE = getattr(settings, "JSON_IMPORT_MAX_SIZE", 50 * 1024 * 1024)
LETRAS = ("a", "b", "c", "d", "e")


class ImportadorQuestoesJson:
    def __init__(self, disciplina=None):
        self.disciplina = disciplina

    def analisar(self, uploaded_file):
        if not getattr(uploaded_file, "name", "").lower().endswith(".json"):
            raise ValueError("Envie um arquivo com extensão .json.")
        if uploaded_file.size > MAX_JSON_SIZE:
            raise ValueError("O arquivo excede o limite de 50 MB.")

        try:
            conteudo = uploaded_file.read(MAX_JSON_SIZE + 1)
            dados = json.loads(conteudo.decode("utf-8-sig"))
        except UnicodeDecodeError as exc:
            raise ValueError("O arquivo não está codificado em UTF-8.") from exc
        except json.JSONDecodeError as exc:
            raise ValueError(f"JSON inválido na linha {exc.lineno}, coluna {exc.colno}.") from exc

        if not isinstance(dados, dict):
            raise ValueError("O conteúdo raiz do JSON deve ser um objeto.")
        if dados.get("tipo_exportacao") not in (None, "apostila"):
            raise ValueError("Este JSON não é uma exportação de apostila.")

        apostila = dados.get("apostila")
        questoes = dados.get("questoes")
        if not isinstance(apostila, dict) or not isinstance(questoes, list):
            raise ValueError("O JSON precisa conter os objetos 'apostila' e 'questoes'.")

        materia = apostila.get("materia") or {}
        materia_nome = materia.get("nome", "").strip() if isinstance(materia, dict) else ""
        apostila_id = str(apostila.get("id") or hashlib.sha256(conteudo).hexdigest())
        nome_apostila = str(apostila.get("nome") or "Apostila sem nome").strip()

        preview = []
        bancas = []
        for indice, raw in enumerate(questoes, start=1):
            resultado = self._validar_questao(raw, indice, apostila_id)
            if resultado["banca"]:
                bancas.append(resultado["banca"])
            preview.append(resultado)

        predominant_banca = None
        if bancas:
            predominant_banca = Counter(bancas).most_common(1)[0][0]

        return {
            "apostila_id": apostila_id,
            "nome_apostila": nome_apostila,
            "materia_nome": materia_nome,
            "exportado_em": dados.get("exportado_em"),
            "banca_predominante": predominant_banca,
            "preview": preview,
            "total": len(preview),
        }

    def _normalizar_texto(self, texto):
        texto = unicodedata.normalize("NFKC", str(texto or "")).strip()
        return " ".join(texto.lower().split())

    def _hash_conteudo(self, enunciado, alternativas):
        conteudo = [self._normalizar_texto(enunciado)]
        conteudo.extend(self._normalizar_texto(item.get("texto")) for item in alternativas)
        return hashlib.sha256("\n".join(conteudo).encode("utf-8")).hexdigest()

    def _validar_questao(self, raw, indice, apostila_id=None):
        erros = []
        situacoes = []
        if not isinstance(raw, dict):
            raw = {}
            erros.append("A questão não é um objeto JSON.")

        enunciado = str(raw.get("enunciado") or "").strip()
        if not enunciado:
            erros.append("Enunciado vazio.")

        alternativas_raw = raw.get("alternativas")
        alternativas = alternativas_raw if isinstance(alternativas_raw, list) else []
        if not alternativas:
            erros.append("A questão não possui alternativas.")
        if len(alternativas) not in (4, 5):
            erros.append("O modelo do IFQuest exige quatro ou cinco alternativas (A-D ou A-E).")

        alternativas_normalizadas = []
        letras = {}
        for posicao, alternativa in enumerate(alternativas):
            if not isinstance(alternativa, dict):
                erros.append("Existe uma alternativa inválida.")
                continue
            letra = str(alternativa.get("letra") or "").strip().upper()
            texto = str(alternativa.get("texto") or "").strip()
            valor_correta = alternativa.get("correta", False)
            correta = valor_correta is True or valor_correta == 1
            if letra not in ("A", "B", "C", "D", "E"):
                erros.append("A alternativa possui uma letra inválida.")
            elif letra in letras:
                erros.append("Letras de alternativas repetidas.")
            letras[letra] = posicao
            if not texto:
                erros.append(f"A alternativa {letra or '?'} está vazia.")
            alternativas_normalizadas.append({"letra": letra, "texto": texto, "correta": correta})

        letras_requeridas = set("ABCDE"[:len(alternativas_normalizadas)])
        if set(letras) != letras_requeridas:
            erros.append("As alternativas devem ser consecutivas e conter de A até a última letra.")

        indice_gabarito = raw.get("alternativa_correta")
        gabarito_campo = None
        if (
            isinstance(indice_gabarito, int)
            and not isinstance(indice_gabarito, bool)
            and 0 <= indice_gabarito < len(alternativas_normalizadas)
        ):
            gabarito_campo = LETRAS[indice_gabarito]
        elif indice_gabarito is not None:
            erros.append(
                f"Índice do gabarito inválido; use um valor inteiro entre 0 e {len(alternativas_normalizadas) - 1}."
            )

        alternativas_corretas = [
            item["letra"].lower()
            for item in alternativas_normalizadas
            if item["correta"]
        ]
        gabarito_alternativas = alternativas_corretas[0] if len(alternativas_corretas) == 1 else None
        if gabarito_alternativas is None:
            erros.append("Não foi possível identificar exatamente uma alternativa marcada como correta.")
        if gabarito_campo and gabarito_alternativas and gabarito_campo != gabarito_alternativas:
            erros.append("O índice alternativa_correta diverge do campo correta das alternativas.")

        if gabarito_campo is None:
            situacoes.append("sem gabarito")
        if not erros:
            situacoes.append("válida")

        externo = str(raw.get("id") or f"preview-{indice}")
        hash_conteudo = self._hash_conteudo(enunciado, alternativas_normalizadas)
        duplicate_externa = False
        duplicate_conteudo = False
        if self.disciplina:
            duplicate_externa = OrigemQuestao.objects.filter(
                sistema_origem="REVISOR",
                id_apostila_externo=apostila_id,
                id_questao_externo=externo,
            ).exists()
            duplicate_conteudo = Questao.objects.filter(
                disciplina=self.disciplina,
                enunciado__iexact=enunciado,
            ).exists()

        if duplicate_externa:
            situacoes.append("duplicada por origem")
        if duplicate_conteudo:
            situacoes.append("possível duplicata por conteúdo")

        return {
            "numero": indice,
            "id_externo": externo,
            "assunto": str(raw.get("assunto") or "").strip(),
            "enunciado": enunciado,
            "banca": str(raw.get("banca") or "").strip(),
            "ano": raw.get("ano"),
            "tipo": str(raw.get("tipo") or "").strip(),
            "alternativas": alternativas_normalizadas,
            "gabarito": gabarito_campo,
            "gabarito_alternativas": gabarito_alternativas,
            "erros": erros,
            "situacoes": situacoes,
            "valida": not erros,
            "duplicada": duplicate_externa or duplicate_conteudo,
            "hash_conteudo": hash_conteudo,
        }

    @transaction.atomic
    def importar(self, analise, disciplina, usuario):
        relatorio = {
            "apostila": analise["nome_apostila"],
            "disciplina": disciplina.nome,
            "total": analise["total"],
            "importadas": 0,
            "duplicadas": 0,
            "rejeitadas": 0,
            "sem_gabarito": 0,
            "erros": [],
        }

        importacao, criada = ImportacaoApostila.objects.get_or_create(
            sistema_origem="REVISOR",
            id_apostila_externo=analise["apostila_id"],
            defaults={
                "nome_apostila": analise["nome_apostila"],
                "disciplina": disciplina,
                "criado_por": usuario,
            },
        )

        for item in analise["preview"]:
            if not item["valida"]:
                relatorio["rejeitadas"] += 1
                relatorio["erros"].append({
                    "numero": item["numero"],
                    "id_externo": item["id_externo"],
                    "erros": item["erros"],
                })
                if "sem gabarito" in item["situacoes"]:
                    relatorio["sem_gabarito"] += 1
                continue

            origem_existente = OrigemQuestao.objects.filter(
                sistema_origem="REVISOR",
                id_apostila_externo=analise["apostila_id"],
                id_questao_externo=item["id_externo"],
            ).exists()
            if origem_existente:
                relatorio["duplicadas"] += 1
                continue

            mesma_questao = Questao.objects.filter(
                disciplina=disciplina,
                enunciado__iexact=item["enunciado"],
            ).first()
            if mesma_questao:
                relatorio["duplicadas"] += 1
                continue

            ano = item["ano"]
            if not isinstance(ano, int) or ano < 1:
                relatorio["rejeitadas"] += 1
                relatorio["erros"].append({
                    "numero": item["numero"],
                    "id_externo": item["id_externo"],
                    "erros": ["ano_prova: ano da questão ausente ou inválido no JSON do REVISOR."],
                })
                continue
            edicao = item["banca"] or analise["materia_nome"] or analise["nome_apostila"]
            if item["assunto"]:
                edicao = f"{edicao} · {item['assunto']}"
            edicao = str(edicao or "").strip()
            if not edicao:
                relatorio["rejeitadas"] += 1
                relatorio["erros"].append({
                    "numero": item["numero"],
                    "id_externo": item["id_externo"],
                    "erros": ["edicao_prova: banca, matéria ou nome da apostila não informado."],
                })
                continue

            questao = Questao(
                disciplina=disciplina,
                enunciado=item["enunciado"],
                alternativa_a=next((x["texto"] for x in item["alternativas"] if x["letra"] == "A"), ""),
                alternativa_b=next((x["texto"] for x in item["alternativas"] if x["letra"] == "B"), ""),
                alternativa_c=next((x["texto"] for x in item["alternativas"] if x["letra"] == "C"), ""),
                alternativa_d=next((x["texto"] for x in item["alternativas"] if x["letra"] == "D"), ""),
                alternativa_e=next((x["texto"] for x in item["alternativas"] if x["letra"] == "E"), ""),
                resposta_correta=item["gabarito"],
                nivel="medio",
                ano_prova=ano,
                edicao_prova=edicao[:100],
                fonte=analise["nome_apostila"][:255],
            )
            try:
                questao.full_clean()
                questao.save()
            except ValidationError as exc:
                relatorio["rejeitadas"] += 1
                detalhes = []
                for campo, mensagens in exc.message_dict.items():
                    detalhes.extend(f"{campo}: {mensagem}" for mensagem in mensagens)
                if not detalhes:
                    detalhes.extend(str(mensagem) for mensagem in exc.messages)
                relatorio["erros"].append({
                    "numero": item["numero"],
                    "id_externo": item["id_externo"],
                    "erros": detalhes,
                })
                continue
            OrigemQuestao.objects.create(
                questao=questao,
                sistema_origem="REVISOR",
                id_apostila_externo=analise["apostila_id"],
                id_questao_externo=item["id_externo"],
                importacao=importacao,
            )
            relatorio["importadas"] += 1

        return relatorio
