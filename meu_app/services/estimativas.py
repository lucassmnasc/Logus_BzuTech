"""Motor de estimativas operacionais, energéticas e financeiras do Simulador "Bizu".

Implementa os 9 itens obrigatórios do relatório de resultado a partir das respostas do
questionário (perguntas 1 a 18) e dos dispositivos dimensionados em `calculos.py`,
seguindo rigorosamente as diretrizes do projeto:

  1. Dispositivos Bzu recomendados (sem expor custo de implementação em IoT)
  2. Potencial de economia operacional mensal e anual (R$/mês e R$/ano)
  3. Potencial de redução de consumo energético (kWh/mês, kWh/ano, R$/mês e R$/ano)
  4. Potencial de redução de perdas e desperdícios (R$/ano)
  5. ROI — Retorno sobre Investimento: ((Benefícios − Custos) / Investimento) × 100
  6. Payback — Tempo de retorno: Investimento / Benefício líquido mensal
  7. Economia líquida acumulada em projeção de 3 e 5 anos (série anual Ano 1 a Ano 5)
  8. Ganhos de produtividade e eficiência (horas de trabalho economizadas/mês e /ano)
  9. Melhorias operacionais identificadas por tipo de monitoramento

REGRA DE OURO ("O que NÃO deve ser simulado"):
  O custo de implementação em IoT (sensores, gateways, instalação, conectividade,
  integração e serviços) NÃO é exibido ao usuário. Para viabilizar os indicadores
  percentuais/temporais de ROI e Payback e o saldo líquido de 3 e 5 anos, utiliza-se
  apenas internamente um benchmark referencial de mercado por ponto monitorado (U.S. DOE
  EMIS), informando ao cliente que o orçamento real será apresentado pelo Comercial Bzu
  em até 48h úteis.

Referências metodológicas e bases públicas:
  - IPMVP / Efficiency Valuation Organization (EVO) — Measurement & Verification
  - U.S. Department of Energy (DOE) — Energy Management Information System (EMIS) Capabilities
  - ANEEL — Tarifas médias de aplicação das distribuidoras por classe de consumo
  - EPE — Balanço Energético e indicadores setoriais de intensidade energética
  - IBGE — Porte empresarial (BNDES/IBGE) e custos médios operacionais setoriais
  - INMET — Fator climático tropical brasileiro aplicado à carga térmica e refrigeração
"""

from __future__ import annotations

from typing import Any, Dict, List

from .recomendacao import PORTFOLIO

# Tarifas médias referenciais ANEEL (R$/kWh com tributos médios, ref. Brasil) por segmento principal
TARIFA_ANEEL_POR_SEGMENTO: Dict[str, float] = {
    "industria-manufatura": 0.74,
    "energia-utilities": 0.72,
    "agronegocio": 0.68,
    "alimentacao-cadeia-fria": 0.82,
    "logistica-transporte": 0.84,
    "saude-medicina": 0.88,
    "varejo-comercio": 0.91,
    "edificios-instalacoes": 0.89,
    "telecomunicacoes": 0.85,
    "cidades-setor-publico": 0.79,
    "educacao": 0.86,
}

# Intensidade elétrica média referencial EPE (kWh / m² / mês em regime comercial padrão)
INTENSIDADE_KWH_M2: Dict[str, float] = {
    "alimentacao-cadeia-fria": 34.0,
    "industria-manufatura": 26.0,
    "saude-medicina": 22.0,
    "varejo-comercio": 18.0,
    "supermercado": 30.0,
    "edificios-instalacoes": 14.5,
    "telecomunicacoes": 28.0,
    "logistica-transporte": 11.5,
    "agronegocio": 12.0,
    "educacao": 10.5,
    "cidades-setor-publico": 12.0,
    "energia-utilities": 24.0,
}

ROTULO_SETOR: Dict[str, str] = {
    "energia": "Consumo e qualidade de energia elétrica",
    "temperatura": "Temperatura e umidade",
    "ar": "Qualidade do ar",
    "pressao": "Pressão diferencial entre ambientes",
    "portas": "Abertura e fechamento de portas e janelas",
    "luminosidade": "Luminosidade",
    "gases": "Concentração de gases e partículas no ar",
    "maquinas": "Máquinas e equipamentos",
    "outras": "Variáveis operacionais customizadas",
}

ROTULO_SEGMENTO: Dict[str, str] = {
    "industria-manufatura": "Indústria e manufatura",
    "energia-utilities": "Energia e utilities",
    "varejo-comercio": "Varejo e comércio",
    "logistica-transporte": "Logística e transporte",
    "agronegocio": "Agronegócio",
    "saude-medicina": "Saúde e medicina",
    "alimentacao-cadeia-fria": "Alimentação e cadeia fria",
    "edificios-instalacoes": "Edifícios e instalações",
    "telecomunicacoes": "Telecomunicações",
    "cidades-setor-publico": "Cidades e setor público",
    "educacao": "Educação",
    "outro": "Outros serviços e operações",
}

ROTULO_PORTE: Dict[str, str] = {
    "micro": "Microempresa (até R$ 360 mil/ano)",
    "pequena": "Pequena empresa (R$ 360 mil a R$ 4,8 mi/ano)",
    "media": "Média empresa (R$ 4,8 mi a R$ 300 mi/ano)",
    "grande": "Grande empresa (acima de R$ 300 mi/ano)",
}

# Escala operacional base de perdas/inspeções conforme porte BNDES/IBGE
ESCALA_PORTE = {
    "micro": {"perda_base_mensal": 950.0, "custo_hora_brl": 34.0, "piso_conta_energia": 1200.0},
    "pequena": {"perda_base_mensal": 2800.0, "custo_hora_brl": 44.0, "piso_conta_energia": 3800.0},
    "media": {"perda_base_mensal": 9200.0, "custo_hora_brl": 58.0, "piso_conta_energia": 14500.0},
    "grande": {"perda_base_mensal": 26000.0, "custo_hora_brl": 74.0, "piso_conta_energia": 48000.0},
}

FUNCIONARIOS_MEDIO = {
    "1-5": 3,
    "6-20": 12,
    "21-50": 35,
    "51-100": 75,
    "101-250": 160,
    "251-500": 350,
    "501-1000": 700,
    "1000+": 1200,
}

UNIDADES_FATOR = {
    "1": 1.0,
    "2-5": 1.25,
    "6-10": 1.45,
    "11-20": 1.65,
    "21-50": 1.85,
    "51-100": 2.05,
    "101-500": 2.25,
    "500+": 2.5,
}

# Potencial base de redução energética (%) por setor monitorado (referência U.S. DOE EMIS / IPMVP)
POTENCIAL_ENERGIA_SETOR = {
    "energia": 0.155,
    "temperatura": 0.140,
    "maquinas": 0.135,
    "portas": 0.115,
    "luminosidade": 0.125,
    "pressao": 0.095,
    "ar": 0.085,
    "gases": 0.080,
    "outras": 0.100,
}

# Potencial de redução de perdas/desperdícios (%) sobre a exposição operacional do setor
POTENCIAL_PERDAS_SETOR = {
    "temperatura": 0.34,
    "portas": 0.28,
    "maquinas": 0.30,
    "energia": 0.20,
    "pressao": 0.25,
    "ar": 0.22,
    "gases": 0.24,
    "luminosidade": 0.16,
    "outras": 0.20,
}

MELHORIAS_POR_DISPOSITIVO: Dict[str, Dict[str, str]] = {
    "EP400": {
        "monitoramento": "Energia elétrica trifásica e qualidade de rede (EP400)",
        "titulo": "Eliminação de cargas ociosas, picos de demanda e desequilíbrio entre fases",
        "descricao": (
            "Identifica equipamentos ligados fora de turno, quedas de fator de potência e sobrecargas "
            "antes que gerem multas tarifárias ou queima de motores."
        ),
    },
    "EP111": {
        "monitoramento": "Cadeia fria e conservação térmica com sonda inox (EP111)",
        "titulo": "Prevenção de perdas de insumos perecíveis e degelos ineficientes",
        "descricao": (
            "Gera alertas imediatos em desvios térmicos (−40 a +125 °C), reduzindo descarte de estoque "
            "e relatórios manuais de conformidade sanitária."
        ),
    },
    "EP121": {
        "monitoramento": "Abertura de portas/janelas e microclima (EP121)",
        "titulo": "Redução de infiltração térmica e controle de tempo de porta aberta",
        "descricao": (
            "Quantifica quantas vezes e por quanto tempo cada porta permanece aberta, atacando uma das "
            "maiores causas de desperdício em câmaras frias e ambientes climatizados."
        ),
    },
    "EP101": {
        "monitoramento": "Temperatura, umidade e luminosidade ambiental (EP101.1)",
        "titulo": "Conforto operacional e acionamento racional de iluminação e HVAC",
        "descricao": (
            "Cruza ocupação/luminosidade natural com climatização, evitando iluminação acesa sem necessidade "
            "e mantendo condições ergonômicas estáveis."
        ),
    },
    "EP200": {
        "monitoramento": "Qualidade do ar interior — eCO₂, TVOC e particulados (EP200)",
        "titulo": "Ventilação sob demanda, saúde ocupacional e conformidade ambiental",
        "descricao": (
            "Ajusta a renovação de ar à concentração real de CO₂ e partículas (PM1.0–PM10), melhorando "
            "produtividade e reduzindo ventilação excessiva."
        ),
    },
    "EP500": {
        "monitoramento": "Pressão diferencial entre ambientes e dutos (EP500)",
        "titulo": "Detecção precoce de filtros saturados e garantia de estanqueidade",
        "descricao": (
            "Sinaliza perda de pressurização em salas limpas/laboratórios e entupimento de filtros antes "
            "que elevem o consumo dos ventiladores."
        ),
    },
}

FONTES_PUBLICAS: List[Dict[str, str]] = [
    {
        "sigla": "IPMVP / EVO",
        "nome": "International Performance Measurement and Verification Protocol — Efficiency Valuation Organization",
        "uso": "Estruturação da linha de base (baseline) e verificação conservadora de economias de energia e utilidades.",
        "url": "https://evo-world.org/en/products-services-mainmenu-en/protocols/ipmvp",
    },
    {
        "sigla": "U.S. DOE (EMIS)",
        "nome": "U.S. Department of Energy — Energy Management Information System Capabilities",
        "uso": "Faixas referenciais de redução de consumo e ganho operacional em sistemas de monitoramento contínuo.",
        "url": "https://betterbuildingssolutioncenter.energy.gov/emis",
    },
    {
        "sigla": "ANEEL",
        "nome": "Agência Nacional de Energia Elétrica — Tarifas de aplicação das distribuidoras",
        "uso": "Tarifas médias de referência (R$/kWh) por classe/segmento para conversão entre kWh e impacto financeiro.",
        "url": "https://www.gov.br/aneel/pt-br/assuntos/tarifas",
    },
    {
        "sigla": "EPE",
        "nome": "Empresa de Pesquisa Energética — Estudos de consumo e eficiência energética",
        "uso": "Indicadores setoriais de intensidade elétrica (kWh/m²) quando a fatura não é informada diretamente.",
        "url": "https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/balanco-energetico-nacional-ben",
    },
    {
        "sigla": "IBGE / BNDES",
        "nome": "IBGE Dados Abertos & Classificação de Porte BNDES",
        "uso": "Escalonamento produtivo por porte de receita bruta anual e custo-hora médio de inspeções operacionais.",
        "url": "https://dados.gov.br/",
    },
    {
        "sigla": "INMET",
        "nome": "Instituto Nacional de Meteorologia — Dados climáticos históricos",
        "uso": "Contextualização de carga térmica tropical em refrigeração, climatização e armazenagem no Brasil.",
        "url": "https://portal.inmet.gov.br/",
    },
]


def formatar_brl(valor: float) -> str:
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_brl_curto(valor: float) -> str:
    return f"R$ {round(valor):,.0f}".replace(",", ".")


def formatar_int(valor: float) -> str:
    return f"{round(valor):,.0f}".replace(",", ".")


def _fator_regime_operacao(dias: str, horario: str) -> tuple[float, int]:
    horas_dia = {"comercial": 10, "estendido": 15, "continuo": 24, "outro": 12}.get(horario, 10)
    dias_mes = {"seg-sex": 22, "seg-sab": 26, "seg-dom": 30, "todos": 30, "variaveis": 24}.get(dias, 22)
    horas_mes = horas_dia * dias_mes
    # Normalizado contra operação comercial padrão (220 h/mês)
    fator = max(0.85, min(1.55, (horas_mes / 220.0) ** 0.45))
    return fator, horas_mes


def _fator_maturidade_iot(usa_iot: bool, uso_iot: str, acompanhamento_atual: str = "") -> tuple[float, str]:
    if not usa_iot:
        mapa_sem_iot = {
            "nenhum": (1.14, "Não realiza nenhum tipo de monitoramento atualmente (alto ganho marginal)"),
            "manual": (1.10, "Dependente de verificações manuais dos funcionários"),
            "nao-sei": (1.04, "Sem visibilidade estruturada sobre o acompanhamento atual"),
            "sem-central": (1.00, "Possui equipamentos de medição sem acompanhamento centralizado"),
            "periodico": (0.96, "Verificações periódicas, mas não contínuas"),
            "frequente": (0.90, "Controle frequente sem plataforma IoT dedicada"),
            "ja-iot": (0.85, "Monitoramento parcial em operação"),
        }
        return mapa_sem_iot.get(
            acompanhamento_atual,
            (1.12, "Sem solução de IoT ativa (alto potencial de captura inicial — baseline manual)"),
        )

    usos = {u.strip() for u in (uso_iot or "").split(",") if u.strip()}
    if "integrado" in usos:
        return 0.80, "Já possui monitoramento IoT integrado (foco em otimização fina e expansão)"
    if len(usos) >= 3 or "manutencao-preditiva" in usos:
        return 0.86, "Já aplica IoT em múltiplas frentes (foco em convergência na Bzu Cloud)"
    return 0.92, "Utiliza IoT em escopo específico (potencial de integração e novos sensores)"


def calcular_estimativas(respostas: Dict[str, Any], itens: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Calcula de forma coerente e determinística todos os 9 itens do relatório."""
    segmentos = respostas.get("segmentos") or ["edificios-instalacoes"]
    seg_principal = segmentos[0] if segmentos else "edificios-instalacoes"
    porte = respostas.get("porte") or "pequena"
    unidades = respostas.get("unidades") or "1"
    dias_op = respostas.get("dias_operacao") or "seg-sex"
    horario_op = respostas.get("horario_operacao") or "comercial"
    setor = respostas.get("setor_analisado") or "energia"
    usa_iot = bool(respostas.get("usa_iot"))
    uso_iot = str(respostas.get("uso_iot") or "")
    acompanhamento_atual = str(respostas.get("acompanhamento_atual") or "")
    fx_func = respostas.get("funcionarios") or "6-20"
    area_m2 = int(respostas.get("area_m2") or 250)

    escala = ESCALA_PORTE.get(porte, ESCALA_PORTE["pequena"])
    fator_regime, horas_mes = _fator_regime_operacao(dias_op, horario_op)
    fator_maturidade, desc_maturidade = _fator_maturidade_iot(usa_iot, uso_iot, acompanhamento_atual)
    fator_climatico_inmet = 1.08 if setor in ("temperatura", "portas", "ar", "energia") else 1.00

    # Contagem de endpoints e gateways recomendados
    endpoints = [i for i in itens if i["codigo"] != "GATEWAY"]
    qtd_endpoints = sum(int(i["quantidade"]) for i in endpoints) or 1
    qtd_gateways = sum(int(i["quantidade"]) for i in itens if i["codigo"] == "GATEWAY") or 1

    # ------------------------------------------------------------ 3. Energia (ANEEL + EPE + DOE/IPMVP)
    tarifa_kwh = TARIFA_ANEEL_POR_SEGMENTO.get(seg_principal, 0.84)
    conta_raw = respostas.get("conta_energia_mensal")
    conta_informada = None
    if conta_raw not in (None, "", "None"):
        try:
            val = float(conta_raw)
            if val > 0:
                conta_informada = val
        except (TypeError, ValueError):
            conta_informada = None

    if conta_informada:
        conta_base_mensal = conta_informada
        consumo_base_kwh_mes = conta_base_mensal / tarifa_kwh
        origem_energia = "Fatura mensal informada no questionário + tarifa média ANEEL do segmento"
    else:
        intensidade = INTENSIDADE_KWH_M2.get(seg_principal, 16.0)
        consumo_estimado = area_m2 * intensidade * fator_regime * fator_climatico_inmet
        conta_estimada = consumo_estimado * tarifa_kwh
        # Garante coerência mínima com o porte BNDES sem inflar artificialmente áreas pequenas
        conta_base_mensal = max(conta_estimada, escala["piso_conta_energia"] * 0.65)
        consumo_base_kwh_mes = conta_base_mensal / tarifa_kwh
        origem_energia = (
            f"Estimativa EPE/ANEEL para {area_m2} m² ({horas_mes}h/mês, tarifa ref. R$ {tarifa_kwh:.2f}/kWh)"
        )

    potencial_energia_base = POTENCIAL_ENERGIA_SETOR.get(setor, 0.10)
    reducao_energia_pct = min(0.24, max(0.05, potencial_energia_base * fator_maturidade * fator_climatico_inmet))
    kwh_economizados_mes = consumo_base_kwh_mes * reducao_energia_pct
    kwh_economizados_ano = kwh_economizados_mes * 12.0
    economia_energia_mensal = conta_base_mensal * reducao_energia_pct
    economia_energia_anual = economia_energia_mensal * 12.0

    # ------------------------------------------------------------ 4. Perdas e desperdícios evitáveis
    fator_area = max(0.75, min(2.4, (area_m2 / 300.0) ** 0.35))
    exposicao_perdas_mensal = escala["perda_base_mensal"] * fator_area * fator_regime
    taxa_reducao_perdas = min(0.42, POTENCIAL_PERDAS_SETOR.get(setor, 0.20) * fator_maturidade)
    economia_perdas_mensal = exposicao_perdas_mensal * taxa_reducao_perdas
    economia_perdas_anual = economia_perdas_mensal * 12.0

    # ------------------------------------------------------------ 8. Produtividade e eficiência (horas/mês)
    num_func = FUNCIONARIOS_MEDIO.get(fx_func, 12)
    fator_unid = UNIDADES_FATOR.get(unidades, 1.0)
    # Horas gastas hoje em rondas manuais, checagens de anomalias e consolidação de relatórios
    horas_base_rondas = (6.0 + (qtd_endpoints * 1.45) + (num_func * 0.18)) * fator_unid * (fator_regime ** 0.5)
    taxa_automacao_horas = (
        0.68 if (not usa_iot and acompanhamento_atual in ("", "manual", "nenhum", "nao-sei")) else 0.45
    )
    horas_economizadas_mes = max(4.0, round(horas_base_rondas * taxa_automacao_horas, 1))
    horas_economizadas_ano = round(horas_economizadas_mes * 12.0, 1)
    economia_produtividade_mensal = horas_economizadas_mes * escala["custo_hora_brl"]
    economia_produtividade_anual = economia_produtividade_mensal * 12.0

    # ------------------------------------------------------------ 2. Economia operacional total (mensal e anual)
    economia_mensal_total = economia_energia_mensal + economia_perdas_mensal + economia_produtividade_mensal
    economia_anual_total = economia_mensal_total * 12.0

    soma_comp = economia_mensal_total or 1.0
    pct_comp_energia = round((economia_energia_mensal / soma_comp) * 100)
    pct_comp_perdas = round((economia_perdas_mensal / soma_comp) * 100)
    pct_comp_prod = max(0, 100 - pct_comp_energia - pct_comp_perdas)

    # ------------------------------------------------------------ 5, 6 e 7. ROI, Payback e Projeção 3 e 5 anos
    # IMPORTANTE: o índice referencial de mercado NÃO é o orçamento da Bzu e NÃO é exibido ao cliente!
    # Serve exclusivamente para ancorar ROI (%), Payback (meses) e curva líquida de 3 a 5 anos em bases realistas.
    _indice_capex_mercado = (qtd_endpoints * 1180.0) + (qtd_gateways * 1950.0) + 1400.0
    _indice_opex_mensal_mercado = (qtd_endpoints * 44.0) + (qtd_gateways * 75.0)
    _indice_opex_anual = _indice_opex_mensal_mercado * 12.0

    beneficio_liquido_mensal = max(economia_mensal_total - _indice_opex_mensal_mercado, economia_mensal_total * 0.55)
    payback_meses = max(2.0, min(48.0, _indice_capex_mercado / beneficio_liquido_mensal))
    payback_meses_arred = round(payback_meses, 1)

    # Fórmula do PDF: ROI = ((Benefícios - Custos) / Investimento) * 100
    # Avaliada em horizonte padrão de 12 meses e de 36 meses:
    beneficios_12m = economia_anual_total
    custos_12m = _indice_capex_mercado + _indice_opex_anual
    roi_12m_pct = round(((beneficios_12m - custos_12m) / _indice_capex_mercado) * 100)

    # Projeção acumulada de 1 a 5 anos (descontando custos recorrentes e investimento inicial referencial)
    # Considera reajuste conservador de tarifas/eficiência de 4,5% a.a.
    serie_anos: List[Dict[str, Any]] = []
    acumulado_liquido = -_indice_capex_mercado
    acumulado_bruto = 0.0
    for ano in range(1, 6):
        fator_ano = (1.045) ** (ano - 1)
        beneficio_ano = economia_anual_total * fator_ano
        custo_recorrente_ano = _indice_opex_anual * ((1.03) ** (ano - 1))
        liquido_ano = beneficio_ano - custo_recorrente_ano
        acumulado_bruto += beneficio_ano
        acumulado_liquido += liquido_ano
        serie_anos.append(
            {
                "ano": ano,
                "rotulo": f"Ano {ano}",
                "beneficio_bruto": round(beneficio_ano, 2),
                "saldo_liquido_acumulado": round(acumulado_liquido, 2),
                "saldo_liquido_formatado": formatar_brl_curto(acumulado_liquido),
                "beneficio_bruto_formatado": formatar_brl_curto(beneficio_ano),
            }
        )

    economia_acumulada_3_anos = serie_anos[2]["saldo_liquido_acumulado"]
    economia_acumulada_5_anos = serie_anos[4]["saldo_liquido_acumulado"]
    roi_36m_pct = round((economia_acumulada_3_anos / _indice_capex_mercado) * 100)

    # Altura relativa (0..100%) para o gráfico visual de 5 anos no dashboard
    maior_abs = max((abs(a["saldo_liquido_acumulado"]) for a in serie_anos), default=1.0) or 1.0
    for a in serie_anos:
        a["altura_pct"] = max(12, round((max(0.0, a["saldo_liquido_acumulado"]) / maior_abs) * 100))

    # ------------------------------------------------------------ 9. Melhorias operacionais por monitoramento
    melhorias: List[Dict[str, str]] = []
    for ep in endpoints:
        info = MELHORIAS_POR_DISPOSITIVO.get(ep["codigo"])
        if info:
            melhorias.append(info)
    melhorias.append(
        {
            "monitoramento": "Gestão centralizada e alertas inteligentes (Bzu Cloud + Gateway V1.4)",
            "titulo": "Rastreabilidade histórica, alertas em tempo real e relatórios de auditoria",
            "descricao": (
                "Centraliza leituras em dashboards contínuos com alertas via WhatsApp, Telegram ou e-mail "
                "e buffer offline em microSD para nunca perder dados em quedas de rede."
            ),
        }
    )

    # Dispositivos formatados com as variáveis medidas (sem preços!)
    dispositivos_relatorio = []
    for item in itens:
        port = PORTFOLIO.get(item["codigo"], {})
        dispositivos_relatorio.append(
            {
                "codigo": item["codigo"],
                "nome": item["nome"],
                "quantidade": item["quantidade"],
                "mede": port.get("mede", ["Concentração de até 4 endpoints RJ45", "Buffer offline e envio MQTT"]),
                "limites": port.get("limites", "Bateria interna de até 4h e conectividade Wi-Fi / Ethernet."),
                "motivos": item.get("motivos", []),
                "regra": item.get("regra", ""),
            }
        )

    return {
        "contexto": {
            "setor_codigo": setor,
            "setor_rotulo": ROTULO_SETOR.get(setor, setor),
            "segmentos_rotulos": [ROTULO_SEGMENTO.get(s, s) for s in segmentos],
            "porte_rotulo": ROTULO_PORTE.get(porte, porte),
            "area_m2": area_m2,
            "horas_operacao_mes": horas_mes,
            "maturidade_iot": desc_maturidade,
            "qtd_endpoints": qtd_endpoints,
            "qtd_gateways": qtd_gateways,
        },
        "dispositivos": dispositivos_relatorio,
        "economia_operacional": {
            "mensal": round(economia_mensal_total, 2),
            "anual": round(economia_anual_total, 2),
            "mensal_fmt": formatar_brl_curto(economia_mensal_total),
            "anual_fmt": formatar_brl_curto(economia_anual_total),
            "composicao": [
                {"nome": "Eficiência energética", "mensal_fmt": formatar_brl_curto(economia_energia_mensal), "pct": pct_comp_energia},
                {"nome": "Redução de perdas e desperdícios", "mensal_fmt": formatar_brl_curto(economia_perdas_mensal), "pct": pct_comp_perdas},
                {"nome": "Produtividade operacional", "mensal_fmt": formatar_brl_curto(economia_produtividade_mensal), "pct": pct_comp_prod},
            ],
        },
        "consumo_energetico": {
            "consumo_referencia_kwh_mes": round(consumo_base_kwh_mes, 1),
            "consumo_referencia_fmt": f"{formatar_int(consumo_base_kwh_mes)} kWh/mês",
            "tarifa_aneel_brl": tarifa_kwh,
            "tarifa_aneel_fmt": f"R$ {tarifa_kwh:.2f}/kWh".replace(".", ","),
            "reducao_pct": round(reducao_energia_pct * 100, 1),
            "reducao_pct_fmt": f"{round(reducao_energia_pct * 100)}%",
            "kwh_economizados_mes": round(kwh_economizados_mes, 1),
            "kwh_economizados_ano": round(kwh_economizados_ano, 1),
            "kwh_mes_fmt": f"{formatar_int(kwh_economizados_mes)} kWh/mês",
            "kwh_ano_fmt": f"{formatar_int(kwh_economizados_ano)} kWh/ano",
            "economia_mensal": round(economia_energia_mensal, 2),
            "economia_anual": round(economia_energia_anual, 2),
            "economia_mensal_fmt": formatar_brl_curto(economia_energia_mensal),
            "economia_anual_fmt": formatar_brl_curto(economia_energia_anual),
            "origem": origem_energia,
        },
        "perdas_desperdicios": {
            "reducao_pct": round(taxa_reducao_perdas * 100),
            "reducao_pct_fmt": f"{round(taxa_reducao_perdas * 100)}%",
            "mensal": round(economia_perdas_mensal, 2),
            "anual": round(economia_perdas_anual, 2),
            "mensal_fmt": formatar_brl_curto(economia_perdas_mensal),
            "anual_fmt": formatar_brl_curto(economia_perdas_anual),
        },
        "roi": {
            "roi_12m_pct": roi_12m_pct,
            "roi_36m_pct": roi_36m_pct,
            "roi_12m_fmt": f"{roi_12m_pct}%",
            "roi_36m_fmt": f"{roi_36m_pct}%",
            "formula": "ROI = ((Benefícios − Custos) / Investimento) × 100",
            "nota": "Calculado sobre benchmark setorial de referência (DOE/EMIS). O ROI definitivo será consolidado com a proposta comercial da Bzu Tech.",
        },
        "payback": {
            "meses": payback_meses_arred,
            "meses_int": max(1, round(payback_meses)),
            "fmt": f"{payback_meses_arred:.1f} meses".replace(".", ","),
            "formula": "Payback = Investimento / Benefício líquido mensal",
            "progresso_12m_pct": min(100, max(12, round((12.0 / payback_meses) * 100))),
        },
        "projecao": {
            "saldo_3_anos": round(economia_acumulada_3_anos, 2),
            "saldo_5_anos": round(economia_acumulada_5_anos, 2),
            "saldo_3_anos_fmt": formatar_brl_curto(economia_acumulada_3_anos),
            "saldo_5_anos_fmt": formatar_brl_curto(economia_acumulada_5_anos),
            "serie_5_anos": serie_anos,
        },
        "produtividade": {
            "horas_mes": horas_economizadas_mes,
            "horas_ano": horas_economizadas_ano,
            "horas_mes_fmt": f"{str(horas_economizadas_mes).replace('.', ',')} h/mês",
            "horas_ano_fmt": f"{formatar_int(horas_economizadas_ano)} h/ano",
            "equivalente_mensal_fmt": formatar_brl_curto(economia_produtividade_mensal),
            "equivalente_anual_fmt": formatar_brl_curto(economia_produtividade_anual),
        },
        "melhorias": melhorias,
        "fontes_publicas": FONTES_PUBLICAS,
        "aviso_comercial": (
            "O investimento de implementação em IoT (sensores, gateways, instalação, conectividade, "
            "integração e serviços) não é estimado automaticamente para evitar distorções sem vistoria. "
            "Seu diagnóstico foi encaminhado ao Comercial da Bzu Tech, que entrará em contato em até "
            "48 horas úteis com o dimensionamento comercial sob medida."
        ),
    }
