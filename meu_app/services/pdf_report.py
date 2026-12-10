"""Geração do relatório PDF da Bizu AI (ReportLab)."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime
from io import BytesIO
from pathlib import Path
from typing import Any, Dict
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .roi_engine import formatar_brl

ROXO = colors.HexColor("#610f6e")
ROXO_VIVO = colors.HexColor("#bb1dd4")
LILAS = colors.HexColor("#f3d9fa")
TEAL = colors.HexColor("#12a19b")
ESCURO = colors.HexColor("#0b0f19")
CINZA = colors.HexColor("#5b5b6b")


def nome_arquivo(simulacao: Dict[str, Any]) -> str:
    empresa = simulacao.get("parametros", {}).get("empresa") or "operacao"
    slug = unicodedata.normalize("NFKD", empresa).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^A-Za-z0-9]+", "_", slug).strip("_") or "operacao"
    return f"Bizu_AI_Relatorio_{slug[:40]}.pdf"


def _estilos():
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle("titulo", parent=base["Title"], fontName="Helvetica-Bold", fontSize=20,
                                 textColor=ESCURO, alignment=TA_LEFT, spaceAfter=2),
        "sub": ParagraphStyle("sub", parent=base["Normal"], fontSize=10, textColor=CINZA, leading=14),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=13,
                             textColor=ROXO, spaceBefore=12, spaceAfter=6),
        "corpo": ParagraphStyle("corpo", parent=base["Normal"], fontSize=9.5, leading=13.5, textColor=ESCURO),
        "pequeno": ParagraphStyle("pequeno", parent=base["Normal"], fontSize=8, leading=11, textColor=CINZA),
        "kpi_rot": ParagraphStyle("kpi_rot", parent=base["Normal"], fontSize=8, textColor=CINZA, leading=10),
        "kpi_val": ParagraphStyle("kpi_val", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=15,
                                  textColor=ROXO, leading=18),
    }


def _p(texto: Any, estilo) -> Paragraph:
    return Paragraph(escape(str(texto if texto not in (None, "") else "—")), estilo)


LOGO_BIZU_PATH = Path(__file__).resolve().parent.parent / "static" / "meu_app" / "img" / "bizu_ai_logo.png"


def _cabecalho_rodape(canvas, doc):
    largura, altura = A4
    canvas.saveState()
    canvas.setFillColor(ESCURO)
    canvas.rect(0, altura - 22 * mm, largura, 22 * mm, fill=1, stroke=0)
    canvas.setFillColor(ROXO_VIVO)
    canvas.rect(0, altura - 23.2 * mm, largura, 1.2 * mm, fill=1, stroke=0)
    # marca
    if LOGO_BIZU_PATH.exists():
        canvas.drawImage(
            str(LOGO_BIZU_PATH),
            14 * mm,
            altura - 17.5 * mm,
            width=12 * mm,
            height=12 * mm,
            mask="auto",
            preserveAspectRatio=True,
        )
    else:
        canvas.setFillColor(ROXO_VIVO)
        canvas.circle(20 * mm, altura - 11 * mm, 5 * mm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 11)
        canvas.drawCentredString(20 * mm, altura - 12.4 * mm, "B")
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 14)
    canvas.drawString(28 * mm, altura - 10 * mm, '"Bizu" AI')
    canvas.setFont("Helvetica", 8.5)
    canvas.setFillColor(LILAS)
    canvas.drawString(28 * mm, altura - 15 * mm, "Diagnóstico IoT · Bzu Tech")
    canvas.drawRightString(largura - 15 * mm, altura - 12 * mm, datetime.now().strftime("Gerado em %d/%m/%Y %H:%M"))
    # rodapé
    canvas.setFillColor(CINZA)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(15 * mm, 10 * mm, "Estimativas de simulação — valores sujeitos a validação técnica e comercial da Bzu Tech.")
    canvas.drawRightString(largura - 15 * mm, 10 * mm, f"Página {doc.page}")
    canvas.restoreState()


def _tabela(dados, larguras, cabecalho=True):
    t = Table(dados, colWidths=larguras, hAlign="LEFT")
    estilo = [
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1 if cabecalho else 0), (-1, -1), [colors.white, colors.HexColor("#faf3fc")]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, colors.HexColor("#e6d3ec")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if cabecalho:
        estilo += [
            ("BACKGROUND", (0, 0), (-1, 0), ROXO),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ]
    t.setStyle(TableStyle(estilo))
    return t


def _grafico_fluxo(fluxo):
    d = Drawing(170 * mm, 62 * mm)
    ch = VerticalBarChart()
    ch.x, ch.y = 14 * mm, 8 * mm
    ch.width, ch.height = 150 * mm, 46 * mm
    ch.data = [[v / 1000.0 for v in fluxo]]
    ch.categoryAxis.categoryNames = [f"M{m}" for m in range(len(fluxo))]
    ch.categoryAxis.labels.fontSize = 7
    ch.valueAxis.labels.fontSize = 7
    ch.valueAxis.labelTextFormat = lambda v: f"{v:,.0f}k".replace(",", ".")
    ch.bars[0].fillColor = ROXO_VIVO
    ch.bars[0].strokeColor = None
    for i, v in enumerate(fluxo):
        if v >= 0:
            ch.bars[(0, i)].fillColor = TEAL
    d.add(ch)
    d.add(String(14 * mm, 58 * mm, "Fluxo de caixa acumulado (R$ mil) — roxo: recuperando investimento · verde: lucro",
                 fontSize=7.5, fillColor=CINZA))
    return d


def gerar_pdf(simulacao: Dict[str, Any]) -> bytes:
    """Gera o relatório PDF completo da simulação e retorna os bytes."""
    est = _estilos()
    p = simulacao["parametros"]
    fin = simulacao["financeiro"]
    fmt = simulacao["formatado"]
    empresa = p.get("empresa") or "Sua operação"

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=30 * mm, bottomMargin=18 * mm,
        title=f"Bizu AI — Relatório {empresa}", author="Bizu AI · Bzu Tech",
    )
    larg = A4[0] - 30 * mm
    h = []

    h.append(_p(f"Relatório de oportunidade IoT — {empresa}", est["titulo"]))
    h.append(_p(simulacao.get("subtitulo_cenario", ""), est["sub"]))
    h.append(Spacer(1, 8))

    # KPIs (sem expor custo fechado de implementação IoT)
    kpis = [
        ("Economia anual estimada", fmt["economia_anual"]),
        ("ROI referencial (12m)", fmt["roi_12m"]),
        ("Payback estimado", fmt["payback"]),
        ("Redução média de energia", fmt["reducao_energia"]),
    ]
    cel = [[[_p(r, est["kpi_rot"]), _p(v, est["kpi_val"])] for r, v in kpis]]
    tk = Table(cel, colWidths=[larg / 4] * 4)
    tk.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#faf3fc")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#e0b8ea")),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#e0b8ea")),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    h.append(tk)

    # Dados da empresa
    h.append(_p("Dados da empresa e da operação", est["h2"]))
    energia = formatar_brl(p["custo_energia_mensal"]) + "/mês" if p.get("custo_energia_mensal") else "Não informado"
    manut = formatar_brl(p["custo_manutencao_mensal"]) + "/mês" if p.get("custo_manutencao_mensal") else "Não informado"
    linhas = [
        ["Empresa", p.get("empresa") or "—", "Responsável", p.get("responsavel") or "—"],
        ["Segmento", p["segmento_rotulo"], "Cidade/UF", p.get("cidade") or "—"],
        ["Modo de operação", p["modo_rotulo"], "Coleta de dados atual", p["coleta_rotulo"]],
        ["Pontos monitorados", str(p["qtd_dispositivos"]), "Pacote recomendado", simulacao["pacote_recomendado"]],
        ["Conta de energia", energia, "Gasto com manutenção", manut],
    ]
    linhas = [[_p(c, est["corpo"]) for c in l] for l in linhas]
    t = _tabela(linhas, [larg * 0.18, larg * 0.32, larg * 0.2, larg * 0.3], cabecalho=False)
    t.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold")]))
    h.append(t)
    if p.get("descricao_operacao"):
        h.append(Spacer(1, 6))
        h.append(_p("Descrição da operação informada:", est["pequeno"]))
        for par in str(p["descricao_operacao"]).splitlines():
            if par.strip():
                h.append(_p(par.strip(), est["corpo"]))

    # Dispositivos
    h.append(_p("Dispositivos Bzu Tech sugeridos", est["h2"]))
    disp = [["Endpoint", "Categoria", "Qtd.", "Mix", "Variáveis monitoradas"]]
    for d in simulacao["dispositivos_sugeridos"]:
        vars_txt = ", ".join(d.get("variaveis_monitoradas") or [])
        disp.append([
            d["codigo"], _p(d["categoria"], est["corpo"]), str(d["quantidade"]), f"{d['percentual_mix']}%",
            _p(vars_txt, est["pequeno"]),
        ])
    h.append(_tabela(disp, [larg * 0.12, larg * 0.34, larg * 0.08, larg * 0.08, larg * 0.38]))
    h.append(Spacer(1, 4))
    h.append(_p(f"Inclui {simulacao['qtd_gateways']} Bzu Gateway(s) V1.4 e cobertura estimada de {simulacao['cobertura_pct']}% dos pontos.", est["pequeno"]))

    # Indicadores estimados
    h.append(_p("Indicadores estimados para o investidor", est["h2"]))
    fin_rows = [
        ["Indicador", "Estimativa"],
        ["Economia mensal potencial", fmt["economia_mensal"]],
        ["Economia anual potencial", fmt["economia_anual"]],
        ["ROI referencial em 12 meses", fmt["roi_12m"]],
        ["Payback estimado", f"{fin['payback_meses']} meses"],
        ["Redução média de energia", fmt["reducao_energia"]],
        ["Redução de paradas não planejadas", f"{fin['reducao_paradas_pct']}%"],
        ["Orçamento de implementação IoT", "Sob medida — retorno do Comercial Bzu em até 48h úteis"],
    ]
    h.append(_tabela(fin_rows, [larg * 0.5, larg * 0.5]))
    if simulacao.get("fluxo_caixa"):
        h.append(Spacer(1, 8))
        h.append(KeepTogether([_grafico_fluxo(simulacao["fluxo_caixa"])]))

    # Análises
    h.append(_p("Análise da Bizu AI", est["h2"]))
    rotulos = {"economia": "Economia", "roi": "ROI", "payback": "Payback", "eficiencia": "Eficiência energética"}
    for chave, rot in rotulos.items():
        txt = simulacao.get("analises", {}).get(chave)
        if txt:
            h.append(Paragraph(f"<b>{rot}:</b> {escape(str(txt))}", est["corpo"]))
            h.append(Spacer(1, 4))

    h.append(Spacer(1, 10))
    disclaimer_chat = Table([[Paragraph(
        "<b>Aviso importante:</b> Isto é apenas uma simulação, não representa ganhos reais ou quaisquer tipos de "
        "retorno garantido ao usuário, somente uma possível predição estimada com base nas informações fornecidas.",
        est["corpo"],
    )]], colWidths=[larg])
    disclaimer_chat.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff8e1")),
        ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#e0a800")),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    h.append(KeepTogether([disclaimer_chat]))
    h.append(Spacer(1, 8))
    h.append(_p(
        "Metodologia: valores de referência do catálogo Bzu Tech ajustados por segmento, modo de operação e "
        "maturidade de coleta de dados. Quando informados, a conta de energia e o gasto com manutenção são "
        "considerados diretamente no cálculo.", est["pequeno"]))

    doc.build(h, onFirstPage=_cabecalho_rodape, onLaterPages=_cabecalho_rodape)
    return buffer.getvalue()


def nome_arquivo_questionario(empresa: str, pk: int) -> str:
    slug = unicodedata.normalize("NFKD", empresa or "operacao").encode("ascii", "ignore").decode()
    slug = re.sub(r"[^A-Za-z0-9]+", "_", slug).strip("_") or "operacao"
    return f"Bizu_Simulacao_{pk}_{slug[:36]}.pdf"


def _grafico_projecao_5_anos(serie_anos):
    d = Drawing(175 * mm, 64 * mm)
    ch = VerticalBarChart()
    ch.x, ch.y = 16 * mm, 10 * mm
    ch.width, ch.height = 148 * mm, 44 * mm
    valores = [float(a["saldo_liquido_acumulado"]) / 1000.0 for a in serie_anos]
    ch.data = [valores]
    ch.categoryAxis.categoryNames = [a["rotulo"] for a in serie_anos]
    ch.categoryAxis.labels.fontSize = 8
    ch.valueAxis.labels.fontSize = 7.5
    ch.valueAxis.labelTextFormat = lambda v: f"R$ {v:,.0f}k".replace(",", ".")
    ch.bars[0].fillColor = ROXO_VIVO
    ch.bars[0].strokeColor = None
    for idx, v in enumerate(valores):
        if idx in (2, 4):  # destaca Ano 3 e Ano 5
            ch.bars[(0, idx)].fillColor = TEAL
    d.add(ch)
    d.add(String(
        16 * mm, 58 * mm,
        "Economia líquida acumulada em 5 anos (R$ mil) — destaque em verde para 3 e 5 anos",
        fontSize=8, fillColor=CINZA,
    ))
    return d


def gerar_pdf_questionario(
    empresa: str,
    responsavel: str,
    pk: int,
    estimativas: Dict[str, Any],
    analise: Dict[str, Any] | None = None,
    lacunas: list | None = None,
) -> bytes:
    """Gera o PDF oficial do Simulador IoT com todos os 9 itens obrigatórios (sem expor custo de IoT)."""
    est = _estilos()
    ctx = estimativas["contexto"]
    econ = estimativas["economia_operacional"]
    ener = estimativas["consumo_energetico"]
    perd = estimativas["perdas_desperdicios"]
    roi = estimativas["roi"]
    pay = estimativas["payback"]
    proj = estimativas["projecao"]
    prod = estimativas["produtividade"]
    nome_emp = empresa or "Sua Empresa"

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=30 * mm, bottomMargin=18 * mm,
        title=f'"Bizu" AI — Simulação #{pk} — {nome_emp}', author='"Bizu" AI · Bzu Tech',
    )
    larg = A4[0] - 30 * mm
    h = []

    h.append(_p(f"Relatório de Simulação IoT #{pk} — {nome_emp}", est["titulo"]))
    sub = (
        f"Setor analisado: {ctx['setor_rotulo']} · Área: {ctx['area_m2']} m² · "
        f"Porte: {ctx['porte_rotulo']} · Responsável: {responsavel or '—'}"
    )
    h.append(_p(sub, est["sub"]))
    h.append(Spacer(1, 6))

    disclaimer_tbl = Table([[Paragraph(
        "<b>Aviso importante:</b> Isto é apenas uma simulação, não representa ganhos reais ou quaisquer tipos de "
        "retorno garantido ao usuário, somente uma possível predição estimada com base nas informações fornecidas.",
        est["corpo"],
    )]], colWidths=[larg])
    disclaimer_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fff8e1")),
        ("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor("#e0a800")),
        ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    h.append(KeepTogether([disclaimer_tbl]))
    h.append(Spacer(1, 8))

    # 4 KPIs principais
    kpis = [
        ("Economia operacional anual", econ["anual_fmt"]),
        ("ROI referencial (12 meses)", roi["roi_12m_fmt"]),
        ("Payback estimado", pay["fmt"]),
        ("Saldo acumulado (5 anos)", proj["saldo_5_anos_fmt"]),
    ]
    cel = [[[_p(r, est["kpi_rot"]), _p(v, est["kpi_val"])] for r, v in kpis]]
    tk = Table(cel, colWidths=[larg / 4] * 4)
    tk.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#faf3fc")),
        ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#e0b8ea")),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#e0b8ea")),
        ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    h.append(tk)

    # 1. Dispositivos Bzu recomendados (sem preços de implementação)
    h.append(_p("1. Dispositivos Bzu Tech recomendados para a operação", est["h2"]))
    disp_rows = [["Código", "Dispositivo", "Qtd. mín.", "Variáveis monitoradas e justificativa"]]
    for d in estimativas["dispositivos"]:
        detalhe = f"Mede: {', '.join(d['mede'])}. " + (" ".join(d["motivos"]) if d["motivos"] else "")
        disp_rows.append([d["codigo"], _p(d["nome"], est["corpo"]), f"{d['quantidade']} un.", _p(detalhe, est["corpo"])])
    h.append(_tabela(disp_rows, [larg * 0.13, larg * 0.30, larg * 0.11, larg * 0.46]))

    # 2 a 8. Tabela consolidada dos indicadores simulados
    h.append(_p("2 a 8. Estimativas financeiras, energéticas e de produtividade", est["h2"]))
    ind_rows = [
        ["Indicador simulado", "Resultado estimado", "Base / Metodologia"],
        ["2. Economia operacional potencial", f"{econ['mensal_fmt']}/mês · {econ['anual_fmt']}/ano",
         "Soma de energia, redução de perdas e horas operacionais"],
        ["3. Redução de consumo energético",
         f"{ener['kwh_mes_fmt']} ({ener['reducao_pct_fmt']}) · {ener['economia_anual_fmt']}/ano",
         _p(ener["origem"], est["pequeno"])],
        ["4. Redução de perdas e desperdícios",
         f"{perd['anual_fmt']}/ano (redução est. {perd['reducao_pct_fmt']})",
         "Mitigação de desvios térmicos, portas abertas e falhas"],
        ["5. ROI (Retorno sobre Investimento)",
         f"{roi['roi_12m_fmt']} (12m) · {roi['roi_36m_fmt']} (36m)",
         roi["formula"]],
        ["6. Payback (Tempo de retorno)", pay["fmt"], pay["formula"]],
        ["7. Economia líquida acumulada",
         f"3 anos: {proj['saldo_3_anos_fmt']} · 5 anos: {proj['saldo_5_anos_fmt']}",
         "Descontando custos recorrentes e benchmark inicial"],
        ["8. Ganhos de produtividade",
         f"{prod['horas_mes_fmt']} ({prod['horas_ano_fmt']}) · {prod['equivalente_anual_fmt']}/ano",
         "Redução de rondas/inspeções manuais e tempo de diagnóstico"],
    ]
    ind_rows_fmt = [ind_rows[0]] + [
        [_p(r[0], est["corpo"]), _p(r[1], est["corpo"]), r[2] if isinstance(r[2], Paragraph) else _p(r[2], est["pequeno"])]
        for r in ind_rows[1:]
    ]
    h.append(_tabela(ind_rows_fmt, [larg * 0.32, larg * 0.34, larg * 0.34]))

    if proj.get("serie_5_anos"):
        h.append(Spacer(1, 8))
        h.append(KeepTogether([_grafico_projecao_5_anos(proj["serie_5_anos"])]))

    # 9. Melhorias operacionais identificadas
    h.append(_p("9. Melhorias operacionais identificadas por tipo de monitoramento", est["h2"]))
    for m in estimativas["melhorias"]:
        h.append(Paragraph(
            f"<b>{escape(m['monitoramento'])} — {escape(m['titulo'])}:</b> {escape(m['descricao'])}",
            est["corpo"],
        ))
        h.append(Spacer(1, 4))

    if analise and analise.get("resumo"):
        h.append(_p('Parecer complementar da "Bizu" AI', est["h2"]))
        h.append(_p(analise["resumo"], est["corpo"]))

    if lacunas:
        h.append(_p("Pontos técnicos de atenção", est["h2"]))
        for lac in lacunas:
            h.append(_p(f"• {lac}", est["corpo"]))

    # Aviso comercial obrigatório (48h úteis — O que NÃO deve ser simulado)
    h.append(Spacer(1, 8))
    aviso_tbl = Table([[Paragraph(
        f"<b>Proposta Comercial Personalizada (retorno em até 48h úteis):</b> {escape(estimativas['aviso_comercial'])}",
        est["corpo"],
    )]], colWidths=[larg])
    aviso_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f3e6f8")),
        ("BOX", (0, 0), (-1, -1), 0.8, ROXO_VIVO),
        ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    h.append(KeepTogether([aviso_tbl]))

    # Bases públicas e metodologia
    h.append(_p("Metodologia e bases públicas de referência", est["h2"]))
    for f in estimativas["fontes_publicas"]:
        h.append(Paragraph(f"<b>{escape(f['sigla'])}:</b> {escape(f['nome'])} — {escape(f['uso'])}", est["pequeno"]))
        h.append(Spacer(1, 2))

    doc.build(h, onFirstPage=_cabecalho_rodape, onLaterPages=_cabecalho_rodape)
    return buffer.getvalue()
