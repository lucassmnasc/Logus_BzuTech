"""Views das páginas e APIs da Bizu AI (simulação, chat e relatório PDF)."""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any, Dict

from django.contrib.auth import authenticate, get_user_model, login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import DatabaseError, IntegrityError, transaction
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import DadosConta, MensagemChat, RespostaQuestionario, Simulacao, SimulacaoLead
from .services.catalog import FATOR_COLETA, MODOS_OPERACAO, SEGMENTOS, listar_dispositivos
from .services.chatbot import responder_chat
from .services.estimativas import ROTULO_SETOR, calcular_estimativas
from .services.questionario import PERGUNTAS_POR_SETOR, RespostaInvalida, validar_questionario
from .services.recomendacao import recomendar_dispositivos
from .services.roi_engine import analisar_operacao
from .services.simulacao import executar_simulacao, reservar_para_execucao

logger = logging.getLogger(__name__)

SESSAO_SIM = "bzu_ultima_simulacao"
SESSAO_CTX = "bzu_contexto_operacao"
SIM_PADRAO = {"qtd_dispositivos": 80, "segmento": "industria", "coleta_atual": "planilha-manual"}


def _parse_json_body(request: HttpRequest) -> Dict[str, Any]:
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
        return data if isinstance(data, dict) else {}
    except (ValueError, UnicodeDecodeError):
        return {}


def _salvar_sessao(request: HttpRequest, simulacao: Dict[str, Any], contexto: Dict[str, Any] | None = None) -> None:
    try:
        request.session[SESSAO_SIM] = simulacao
        request.session[SESSAO_CTX] = contexto if contexto is not None else simulacao["parametros"]
    except DatabaseError:
        pass


def _simulacao_sessao(request: HttpRequest) -> Dict[str, Any]:
    try:
        sim = request.session.get(SESSAO_SIM)
    except DatabaseError:
        sim = None
    return sim or analisar_operacao(SIM_PADRAO)


def _session_id(request: HttpRequest) -> str:
    if not request.session.session_key:
        try:
            request.session.create()
        except DatabaseError:
            return uuid.uuid4().hex[:16]
    return request.session.session_key or uuid.uuid4().hex[:16]


def _opcoes_formulario() -> Dict[str, Any]:
    return {
        "segmentos": [(k, v["rotulo"]) for k, v in SEGMENTOS.items()],
        "modos": [(k, v["rotulo"]) for k, v in MODOS_OPERACAO.items()],
        "coletas": [(k, v["rotulo"]) for k, v in FATOR_COLETA.items()],
    }


# ----------------------------------------------------------------- páginas


def login_page(request: HttpRequest) -> HttpResponse:
    """Autentica usuários usando e-mail e senha."""
    next_url = request.POST.get("next") or request.GET.get("next") or ""
    contexto: Dict[str, Any] = {"next": next_url}

    if request.method == "POST":
        email = str(request.POST.get("email", "")).strip()
        senha = str(request.POST.get("senha", ""))
        contexto["email"] = email

        user = None
        if email and senha:
            try:
                User = get_user_model()
                for candidato in User.objects.filter(email__iexact=email):
                    user = authenticate(request, username=candidato.get_username(), password=senha)
                    if user is not None:
                        break
                if user is None:
                    user = authenticate(request, username=email, password=senha)
            except DatabaseError:
                contexto["erro"] = "Não foi possível validar as credenciais no momento."
                return render(request, "meu_app/login.html", contexto)

        if user is not None:
            auth_login(request, user)
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("home")

        contexto["erro"] = "E-mail ou senha inválidos."

    return render(request, "meu_app/login.html", contexto)


def criar_conta_page(request: HttpRequest) -> HttpResponse:
    next_url = request.POST.get("next") or request.GET.get("next") or ""
    contexto: Dict[str, Any] = {"next": next_url}

    if request.method == "POST":
        nome = str(request.POST.get("nome", "")).strip()
        email = str(request.POST.get("email", "")).strip()
        empresa = str(request.POST.get("empresa", "")).strip()
        senha = str(request.POST.get("senha", ""))
        confirmar_senha = str(request.POST.get("confirmar_senha", ""))
        contexto.update({"nome": nome, "email": email, "empresa": empresa})

        if not nome or len(nome) > 150:
            contexto["erro"] = "Informe um nome com até 150 caracteres."
        elif not empresa or len(empresa) > 150:
            contexto["erro"] = "Informe o nome da empresa com até 150 caracteres."
        elif senha != confirmar_senha:
            contexto["erro"] = "As senhas não conferem."
        else:
            User = get_user_model()
            try:
                validate_email(email)
                validate_password(senha, user=User(username=email, email=email, first_name=nome))
                if User.objects.filter(email__iexact=email).exists():
                    contexto["erro"] = "Este e-mail já está cadastrado."
                    return render(request, "meu_app/conta.html", contexto)

                with transaction.atomic():
                    user = User.objects.create_user(
                        username=uuid.uuid4().hex, email=email, password=senha, first_name=nome
                    )
                    DadosConta.objects.create(usuario=user, nome_empresa=empresa)
                auth_login(request, user)
                if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                    return redirect(next_url)
                return redirect("home")
            except ValidationError as error:
                contexto["erro"] = " ".join(error.messages)
            except IntegrityError:
                contexto["erro"] = "Este e-mail já está cadastrado."
            except DatabaseError:
                contexto["erro"] = "Não foi possível criar a conta no momento."

    return render(request, "meu_app/conta.html", contexto)


@login_required(login_url="login")
def perfil_page(request: HttpRequest) -> HttpResponse:
    from .services.estimativas import ROTULO_SETOR

    simulacoes_qs = Simulacao.objects.filter(usuario=request.user).order_by("-criado_em")
    historico_simulacoes = []
    for sim in simulacoes_qs:
        aguardando = sim.status in (Simulacao.PENDENTE, Simulacao.PROCESSANDO)
        _, _, estimativas = (None, None, None) if aguardando else _garantir_estimativas(sim)
        respostas = sim.respostas or {}
        setor_cod = respostas.get("setor_analisado") or "energia"
        historico_simulacoes.append(
            {
                "pk": sim.pk,
                "criado_em": sim.criado_em,
                "aguardando": aguardando,
                "setor_rotulo": (
                    estimativas["contexto"]["setor_rotulo"]
                    if estimativas
                    else ROTULO_SETOR.get(setor_cod, setor_cod)
                ),
                "area_m2": respostas.get("area_m2"),
                "economia_anual_fmt": (
                    estimativas["economia_operacional"]["anual_fmt"] if estimativas else None
                ),
                "payback_fmt": estimativas["payback"]["fmt"] if estimativas else None,
                "roi_fmt": estimativas["roi"]["roi_12m_fmt"] if estimativas else None,
            }
        )
    return render(
        request,
        "meu_app/perfil.html",
        {
            "dados_conta": getattr(request.user, "dados_conta", None),
            "simulacoes": historico_simulacoes,
        },
    )


@require_POST
def logout_page(request: HttpRequest) -> HttpResponse:
    auth_logout(request)
    return redirect("home")


SITUACAO_PARA_SETORES = {
    "energia": ["energia", "maquinas"],
    "desperdicio": ["temperatura", "maquinas"],
    "temperatura": ["temperatura"],
    "ar": ["ar", "gases"],
    "falhas": ["maquinas"],
    "ambientes": ["temperatura", "ar"],
    "portas": ["portas"],
    "informacao": ["maquinas", "energia"],
    "condicoes": ["temperatura", "luminosidade"],
    "outro": ["outras"],
}


def _setores_candidatos_questionario(respostas_campos: Dict[str, Any]) -> list[str]:
    """Retorna a lista de setores selecionados na P8 ou sugeridos pela P8.1."""
    setores = list(respostas_campos.get("setores") or [])
    if "nao-sei" in setores:
        pontos: Dict[str, float] = {}
        for ordem, sit in enumerate(respostas_campos.get("situacoes") or []):
            for peso, s in enumerate(SITUACAO_PARA_SETORES.get(sit, [])):
                pontos[s] = pontos.get(s, 0.0) + 10 - peso - ordem * 0.01
        return sorted(pontos, key=lambda k: pontos[k], reverse=True)[:3]
    return [s for s in setores if s in PERGUNTAS_POR_SETOR]


def _reconstruir_respostas_base(sim: Simulacao) -> Dict[str, Any]:
    """Recupera o dicionário de respostas do front-end (Bloco 1, Bloco 2, P9 e P10) de uma simulação anterior."""
    if sim.questionario and isinstance(sim.questionario.respostas, dict) and sim.questionario.respostas:
        bruto = sim.questionario.respostas
        chaves_comuns = (
            "segmento", "conhece-iot", "usa-iot", "uso-iot", "acompanhamento-atual",
            "porte", "unidades", "horario", "setor", "situacoes", "funcionarios", "area",
        )
        return {k: bruto[k] for k in chaves_comuns if k in bruto}

    c = sim.respostas or {}
    usa_iot = bool(c.get("usa_iot"))
    resp: Dict[str, Any] = {
        "segmento": {"valor": c.get("segmentos") or ["industria-manufatura"], "outro": c.get("segmento_outro") or ""},
        "conhece-iot": {"valor": c.get("conhece_iot") or "sim"},
        "usa-iot": {"valor": "sim" if usa_iot else "nao"},
        "porte": {"valor": c.get("porte") or "pequena"},
        "unidades": {"valor": c.get("unidades") or "1"},
        "horario": {
            "dias": c.get("dias_operacao") or "seg-sex",
            "horario": c.get("horario_operacao") or "comercial",
            "horario_outro": c.get("horario_outro") or "",
        },
        "setor": {"valor": c.get("setores") or [c.get("setor_analisado") or "energia"], "outro": c.get("setor_outro") or ""},
        "funcionarios": {"valor": c.get("funcionarios") or "6-20"},
        "area": {"valor": int(c.get("area_m2") or 100)},
    }
    if usa_iot:
        usos = [u for u in str(c.get("uso_iot") or "").split(",") if u] or ["maquinas"]
        resp["uso-iot"] = {"valor": usos, "outro": c.get("uso_iot_outro") or ""}
    else:
        resp["acompanhamento-atual"] = {"valor": c.get("acompanhamento_atual") or "manual"}
    if c.get("situacoes"):
        resp["situacoes"] = {"valor": c["situacoes"], "outro": c.get("situacao_outro") or ""}
    return resp


@login_required(login_url="login")
def questionario_page(request: HttpRequest) -> HttpResponse:
    """Renderiza o questionário. Se vier `?continuar=<pk>&setor=<cod>`, pré-carrega Blocos 1 e 2."""
    continuar_pk = request.GET.get("continuar")
    novo_setor = (request.GET.get("setor") or "").strip()
    contexto: Dict[str, Any] = {}

    if continuar_pk and continuar_pk.isdigit() and novo_setor in PERGUNTAS_POR_SETOR:
        sim_base = (
            Simulacao.objects.filter(pk=int(continuar_pk), usuario=request.user)
            .select_related("questionario")
            .first()
        )
        if sim_base:
            respostas_base = _reconstruir_respostas_base(sim_base)
            # Garante que o setor escolhido conste nos candidatos válidos
            setores_atuais = list((respostas_base.get("setor") or {}).get("valor") or [])
            if "nao-sei" not in setores_atuais and novo_setor not in setores_atuais:
                setores_atuais.append(novo_setor)
                respostas_base["setor"] = {**(respostas_base.get("setor") or {}), "valor": setores_atuais}
            respostas_base["prioridade"] = {"valor": novo_setor}

            usa_sim = (respostas_base.get("usa-iot") or {}).get("valor") == "sim"
            historico = [
                "segmento",
                "conhece-iot",
                "usa-iot",
                "uso-iot" if usa_sim else "acompanhamento-atual",
                "porte",
                "unidades",
                "horario",
                "setor",
            ]
            if "nao-sei" in setores_atuais:
                historico.append("situacoes")
            if len(setores_atuais) > 1 or "nao-sei" in setores_atuais:
                historico.append("prioridade")
            historico.append("funcionarios")

            contexto["continuar_estado"] = {"historico": historico, "respostas": respostas_base}
            contexto["continuar_setor_rotulo"] = ROTULO_SETOR.get(novo_setor, novo_setor)

    return render(request, "meu_app/questionario.html", contexto)


def configurar_page(request: HttpRequest) -> HttpResponse:
    """Link "SOLUÇÃO BZU" do menu: abre o último resultado do usuário ou o questionário."""
    if request.user.is_authenticated:
        ultima = Simulacao.objects.filter(usuario=request.user).first()  # ordering = -criado_em
        if ultima:
            return redirect("resultado", pk=ultima.pk)
    return redirect("questionario")


def _garantir_estimativas(simulacao: Simulacao) -> tuple[dict | None, dict | None, dict | None]:
    """Garante que `base['estimativas']` exista até para simulações antigas já salvas no banco."""
    resultado = simulacao.resultado or {}
    base = resultado.get("base")
    analise = resultado.get("analise")
    if base and not base.get("estimativas"):
        base["estimativas"] = calcular_estimativas(simulacao.respostas or {}, base.get("itens") or [])
        resultado["base"] = base
        try:
            Simulacao.objects.filter(pk=simulacao.pk).update(resultado=resultado)
        except DatabaseError:
            pass
    return base, analise, (base.get("estimativas") if base else None)


@login_required(login_url="login")
def resultado_page(request: HttpRequest, pk: int) -> HttpResponse:
    """Página de resultado (configurar.html). Cada usuário só vê as próprias simulações."""
    simulacao = get_object_or_404(Simulacao, pk=pk, usuario=request.user)
    aguardando = simulacao.status in (Simulacao.PENDENTE, Simulacao.PROCESSANDO)
    base, analise, estimativas = (None, None, None) if aguardando else _garantir_estimativas(simulacao)
    dados_conta = getattr(request.user, "dados_conta", None)
    empresa_nome = getattr(dados_conta, "nome_empresa", "") if dados_conta else ""

    # Identifica outras seções/setores marcados na Pergunta 8 / 8.1 para permitir simular todos
    respostas_sim = simulacao.respostas or {}
    candidatos = _setores_candidatos_questionario(respostas_sim)
    setor_atual = respostas_sim.get("setor_analisado") or ""
    outros_pendentes = []
    outros_concluidos = []
    if len(candidatos) > 1:
        # Mapa dos setores já simulados pelo usuário que compartilham a mesma seleção de setores
        ja_simulados: Dict[str, int] = {}
        for outra in Simulacao.objects.filter(usuario=request.user).order_by("-criado_em")[:20]:
            r_outra = outra.respostas or {}
            if _setores_candidatos_questionario(r_outra) == candidatos:
                s_cod = r_outra.get("setor_analisado")
                if s_cod and s_cod not in ja_simulados:
                    ja_simulados[s_cod] = outra.pk

        for cod in candidatos:
            if cod == setor_atual:
                continue
            item_setor = {"codigo": cod, "rotulo": ROTULO_SETOR.get(cod, cod)}
            if cod in ja_simulados:
                item_setor["simulacao_pk"] = ja_simulados[cod]
                outros_concluidos.append(item_setor)
            else:
                outros_pendentes.append(item_setor)

    return render(
        request,
        "meu_app/configurar.html",
        {
            "simulacao": simulacao,
            "base": base,
            "analise": analise,
            "estimativas": estimativas,
            "empresa_nome": empresa_nome,
            "aguardando": aguardando,
            "outros_setores_pendentes": outros_pendentes,
            "outros_setores_concluidos": outros_concluidos,
        },
    )


@login_required(login_url="login")
@require_GET
def relatorio_simulacao_pdf(request: HttpRequest, pk: int) -> HttpResponse:
    """Baixa o relatório PDF completo da simulação do questionário (/resultado/<pk>/pdf/)."""
    from .services.calculos import calcular_base
    from .services.pdf_report import gerar_pdf_questionario, nome_arquivo_questionario

    simulacao = get_object_or_404(Simulacao, pk=pk, usuario=request.user)
    base, analise, estimativas = _garantir_estimativas(simulacao)
    if not estimativas:
        base = calcular_base(simulacao.respostas or {})
        estimativas = base["estimativas"]

    dados_conta = getattr(request.user, "dados_conta", None)
    empresa = getattr(dados_conta, "nome_empresa", "") if dados_conta else ""
    responsavel = request.user.first_name or request.user.email or ""
    pdf_bytes = gerar_pdf_questionario(
        empresa=empresa,
        responsavel=responsavel,
        pk=simulacao.pk,
        estimativas=estimativas,
        analise=analise,
        lacunas=(base or {}).get("lacunas"),
    )
    resp = HttpResponse(pdf_bytes, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{nome_arquivo_questionario(empresa, simulacao.pk)}"'
    return resp


def chat_page(request: HttpRequest):
    try:
        sim = request.session.get(SESSAO_SIM)
    except DatabaseError:
        sim = None
    return render(
        request,
        "meu_app/chat.html",
        {
            "simulacao": sim,
            **_opcoes_formulario(),
        },
    )


# ----------------------------------------------------------------- APIs


@require_POST
def api_questionario(request: HttpRequest) -> JsonResponse:
    """Salva as respostas do questionário do usuário logado. Recebe { respostas, setor_analisado }."""
    if not request.user.is_authenticated:
        return JsonResponse({"erro": "Faça login para enviar o questionário."}, status=401)

    payload = _parse_json_body(request)
    try:
        campos = validar_questionario(payload.get("respostas"), payload.get("setor_analisado"))
    except RespostaInvalida as erro:
        return JsonResponse({"erro": "Há respostas faltando ou inválidas.", "pergunta": str(erro)}, status=400)

    recomendacao = recomendar_dispositivos(campos)
    try:
        with transaction.atomic():
            registro = RespostaQuestionario.objects.create(usuario=request.user, recomendacao=recomendacao, **campos)
            # A simulação nasce "pendente"; a página de resultado dispara a execução.
            simulacao = Simulacao.objects.create(
                usuario=request.user, questionario=registro, respostas=_json_seguro(campos)
            )
    except DatabaseError:
        logger.exception("Falha ao salvar questionário do usuário %s", request.user.pk)
        return JsonResponse({"erro": "Não foi possível salvar suas respostas no momento."}, status=503)

    return JsonResponse(
        {
            "id": registro.pk,
            "simulacao_id": simulacao.pk,
            "url_resultado": reverse("resultado", args=[simulacao.pk]),
            "recomendacao": recomendacao,
        },
        status=201,
    )


def _json_seguro(campos: Dict[str, Any]) -> Dict[str, Any]:
    """Decimal não cabe em JSONField: a conta de energia vira texto ("1234.56")."""
    conta = campos.get("conta_energia_mensal")
    return {**campos, "conta_energia_mensal": str(conta) if conta is not None else None}


@require_POST
def api_executar_simulacao(request: HttpRequest, pk: int) -> JsonResponse:
    """Roda o motor da simulação (síncrono, pode levar até ~1 min por causa da busca na web)."""
    if not request.user.is_authenticated:
        return JsonResponse({"erro": "Faça login."}, status=401)
    simulacao = get_object_or_404(Simulacao, pk=pk, usuario=request.user)

    # Só uma requisição executa; se a página for recarregada no meio, a outra só espera.
    if reservar_para_execucao(simulacao.pk):
        simulacao.refresh_from_db()
        executar_simulacao(simulacao)
    else:
        simulacao.refresh_from_db()
    return JsonResponse({"status": simulacao.status})


@require_GET
def api_dispositivos(request: HttpRequest) -> JsonResponse:
    return JsonResponse({"dispositivos": listar_dispositivos()})


@csrf_exempt
@require_POST
def api_simular(request: HttpRequest) -> JsonResponse:
    """
    Calcula a simulação (dispositivos, Payback, ROI) a partir dos dados da empresa.
    Resposta rápida e determinística; os textos com Gemini são buscados depois em /api/analises-ia/.
    """
    payload = _parse_json_body(request)
    simulacao = analisar_operacao(payload)
    simulacao["modo_ia"] = "local"
    _salvar_sessao(request, simulacao)

    p, f = simulacao["parametros"], simulacao["financeiro"]
    try:
        SimulacaoLead.objects.create(
            nome=p["responsavel"],
            email=p["email"],
            empresa=p["empresa"],
            telefone=p["telefone"],
            cidade=p["cidade"],
            segmento=p["segmento"],
            coleta_atual=p["coleta_atual"],
            modo_operacao=p["modo_operacao"],
            descricao_operacao=p["descricao_operacao"],
            qtd_dispositivos=p["qtd_dispositivos"],
            endpoint_preferido=p["endpoint_preferido"],
            economia_anual_brl=f["economia_anual_brl"],
            roi_12m_pct=f["roi_12m_pct"],
            payback_meses=f["payback_meses"],
            reducao_energia_pct=f["reducao_energia_pct"],
            resultado_json=simulacao,
        )
    except DatabaseError:
        pass

    return JsonResponse(simulacao)


@csrf_exempt
@require_POST
def api_chat(request: HttpRequest) -> JsonResponse:
    """
    Recebe { mensagem, contexto, historico } e retorna
    { resposta, simulacao, contexto, modo_ia }.
    """
    payload = _parse_json_body(request)
    mensagem = str(payload.get("mensagem", "")).strip()[:4000]
    if not mensagem:
        return JsonResponse({"erro": "Envie uma mensagem válida."}, status=400)

    try:
        contexto_sessao = request.session.get(SESSAO_CTX) or {}
    except DatabaseError:
        contexto_sessao = {}
    contexto_req = payload.get("contexto") if isinstance(payload.get("contexto"), dict) else {}
    historico = payload.get("historico") if isinstance(payload.get("historico"), list) else []

    contexto_usuario: Dict[str, Any] = {}
    if request.user.is_authenticated:
        ultima = Simulacao.objects.filter(usuario=request.user).first()
        if ultima and ultima.status not in (Simulacao.PENDENTE, Simulacao.PROCESSANDO):
            _, _, est = _garantir_estimativas(ultima)
            if est:
                contexto_usuario["ultima_simulacao_questionario"] = {
                    "pk": ultima.pk,
                    "setor": est["contexto"]["setor_rotulo"],
                    "economia_mensal": est["economia_operacional"]["mensal_fmt"],
                    "economia_anual": est["economia_operacional"]["anual_fmt"],
                    "reducao_energia": est["consumo_energetico"]["reducao_pct_fmt"],
                    "roi_12m": est["roi"]["roi_12m_fmt"],
                    "payback": est["payback"]["fmt"],
                    "dispositivos": ", ".join(f"{d['quantidade']}x {d['codigo']}" for d in est["dispositivos"]),
                }

    resposta, simulacao, contexto, modo_ia = responder_chat(
        mensagem=mensagem,
        contexto={**contexto_sessao, **contexto_req},
        historico=historico,
        contexto_usuario=contexto_usuario,
    )
    if simulacao is not None:
        _salvar_sessao(request, simulacao, contexto)
    else:
        try:
            request.session[SESSAO_CTX] = contexto
        except DatabaseError:
            pass

    try:
        sid = _session_id(request)
        MensagemChat.objects.bulk_create(
            [
                MensagemChat(session_id=sid, papel="user", conteudo=mensagem, modo_ia=modo_ia),
                MensagemChat(session_id=sid, papel="assistant", conteudo=resposta, modo_ia=modo_ia),
            ]
        )
    except DatabaseError:
        pass

    return JsonResponse({"resposta": resposta, "simulacao": simulacao, "contexto": contexto, "modo_ia": modo_ia})


@csrf_exempt
@require_http_methods(["GET", "POST"])
def relatorio_pdf(request: HttpRequest) -> HttpResponse:
    """
    Baixa o relatório PDF.
    GET: usa a última simulação da sessão. POST: recebe { parametros, analises } do navegador.
    """
    from .services.pdf_report import gerar_pdf, nome_arquivo  # import tardio: só carrega ReportLab quando usado

    if request.method == "POST":
        payload = _parse_json_body(request)
        params = payload.get("parametros") if isinstance(payload.get("parametros"), dict) else {}
        simulacao = analisar_operacao(params) if params else _simulacao_sessao(request)
        analises = payload.get("analises")
        if isinstance(analises, dict):
            for chave in ("economia", "roi", "payback", "eficiencia"):
                if isinstance(analises.get(chave), str) and analises[chave].strip():
                    simulacao["analises"][chave] = analises[chave].strip()[:800]
    else:
        simulacao = _simulacao_sessao(request)

    resposta = HttpResponse(gerar_pdf(simulacao), content_type="application/pdf")
    resposta["Content-Disposition"] = f'attachment; filename="{nome_arquivo(simulacao)}"'
    return resposta
