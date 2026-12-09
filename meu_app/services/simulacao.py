"""Orquestra o motor da simulação: regras → IA → salva o resultado.

Hoje executar_simulacao() roda de forma síncrona, dentro da requisição. O campo Simulacao.status
(pendente → processando → pronta/erro) já permite levar isso para uma fila em segundo plano
(Celery, Django-Q, RQ...) sem mudar a página de resultado, que só lê o status.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import DatabaseError, transaction

from ..models import Simulacao, SimulacaoLead
from .calculos import calcular_base
from .ia import IAIndisponivel, gerar_analise

logger = logging.getLogger(__name__)


def _encaminhar_para_comercial(simulacao: Simulacao, base: dict) -> None:
    """Registra e notifica o comercial da Bzu Tech (contato em até 48h úteis)."""
    usuario = simulacao.usuario
    nome = (getattr(usuario, "first_name", "") or "") if usuario else ""
    email = (getattr(usuario, "email", "") or "") if usuario else ""
    dados_conta = getattr(usuario, "dados_conta", None) if usuario else None
    empresa = getattr(dados_conta, "nome_empresa", "") if dados_conta else ""

    est = base.get("estimativas") or {}
    econ_anual = float((est.get("economia_operacional") or {}).get("anual") or 0.0)
    roi_12m = int((est.get("roi") or {}).get("roi_12m_pct") or 0)
    payback = float((est.get("payback") or {}).get("meses") or 0.0)
    red_energia = round(float((est.get("consumo_energetico") or {}).get("reducao_pct") or 0.0))
    qtd_disp = int((est.get("contexto") or {}).get("qtd_endpoints") or 1)
    setor = str((est.get("contexto") or {}).get("setor_codigo") or "energia")

    try:
        SimulacaoLead.objects.create(
            nome=nome[:150],
            email=email[:254],
            empresa=empresa[:150],
            segmento=setor[:50],
            qtd_dispositivos=qtd_disp,
            economia_anual_brl=econ_anual,
            roi_12m_pct=roi_12m,
            payback_meses=payback,
            reducao_energia_pct=red_energia,
            resultado_json={"simulacao_id": simulacao.pk, "estimativas": est},
        )
    except DatabaseError:
        logger.warning("Não foi possível registrar SimulacaoLead para simulação %s", simulacao.pk)

    try:
        send_mail(
            subject=f"[Simulador Bzu] Nova simulação #{simulacao.pk} — {empresa or nome or 'Cliente'}",
            message=(
                f"Nova simulação concluída no Simulador IoT Bzu Tech (retorno comercial em até 48h úteis).\n\n"
                f"Simulação: #{simulacao.pk}\n"
                f"Empresa: {empresa or '—'}\n"
                f"Responsável: {nome or '—'} ({email or '—'})\n"
                f"Setor analisado: {(est.get('contexto') or {}).get('setor_rotulo', setor)}\n"
                f"Economia anual estimada: {(est.get('economia_operacional') or {}).get('anual_fmt', '—')}\n"
                f"Payback referencial: {(est.get('payback') or {}).get('fmt', '—')}\n"
                f"ROI referencial (12m): {(est.get('roi') or {}).get('roi_12m_fmt', '—')}\n"
            ),
            from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "simulador@bzutech.com"),
            recipient_list=[getattr(settings, "BZU_COMERCIAL_EMAIL", "bzu@bzutech.com")],
            fail_silently=True,
        )
    except Exception:
        pass


def reservar_para_execucao(simulacao_id: int) -> bool:
    """Muda pendente → processando de forma atômica. Devolve False se outra requisição já pegou."""
    return bool(
        Simulacao.objects.filter(pk=simulacao_id, status=Simulacao.PENDENTE).update(status=Simulacao.PROCESSANDO)
    )


def executar_simulacao(simulacao: Simulacao) -> Simulacao:
    """Roda as regras e depois a IA, salvando o que der certo.

    - Regras falharam: status "erro", sem resultado (não há o que mostrar).
    - IA falhou: status "erro", mas o resultado guarda o cálculo base para a página mostrar algo.
    - Tudo certo: status "pronta" com base + análise.
    """
    try:
        base = calcular_base(simulacao.respostas)
    except Exception:  # erro de programação ou catálogo quebrado: registra e marca erro
        logger.exception("Falha nas regras da simulação %s", simulacao.pk)
        return _salvar(simulacao, Simulacao.ERRO, None)

    _encaminhar_para_comercial(simulacao, base)

    try:
        analise = gerar_analise(simulacao.respostas, base)
    except IAIndisponivel as erro:
        logger.warning("Análise da IA indisponível na simulação %s: %s", simulacao.pk, erro)
        return _salvar(simulacao, Simulacao.ERRO, {"base": base, "analise": None, "comercial_notificado": True})

    return _salvar(simulacao, Simulacao.PRONTA, {"base": base, "analise": analise, "comercial_notificado": True})


def _salvar(simulacao: Simulacao, status: str, resultado: dict | None) -> Simulacao:
    with transaction.atomic():
        simulacao.status = status
        simulacao.resultado = resultado
        simulacao.save(update_fields=["status", "resultado"])
    return simulacao
