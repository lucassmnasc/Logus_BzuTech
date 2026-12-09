"""
Catálogo oficial de dispositivos IoT Bzu Tech, segmentos e perfis de maturidade.

Alinhado às folhas de dados oficiais da Bzu Tech (rev. outubro/2026):
EP101.1, EP111, EP121, EP200, EP400, EP500 e Bzu Gateway V1.4 (4 portas RJ45).

NOTA: Os valores de referência internos abaixo são usados exclusivamente como índice
de benchmark para cálculo percentual de ROI e tempo de Payback — o orçamento comercial
de implementação nunca é exibido automaticamente ao cliente (regra de 48h úteis).
"""

from __future__ import annotations

from typing import Any, Dict, List

DISPOSITIVOS_BZU: Dict[str, Dict[str, Any]] = {
    "EP101": {
        "codigo": "EP101",
        "nome": "Bzu Endpoint EP101.1 — Sensor Ambiental",
        "categoria": "Temperatura, Umidade e Luminosidade",
        "resumo": "Sensor multiparâmetro (0 a +60 °C) para acompanhamento contínuo de microclima e iluminação em ambientes internos (até 50 m do gateway).",
        "aplicacoes": [
            "Controle térmico e de umidade em áreas de produção, escritórios e estoques secos",
            "Identificação de iluminação acesa fora de expediente e uso racional de HVAC",
            "Conforto ambiental em lojas, escolas, clínicas e instalações prediais",
        ],
        "variaveis_monitoradas": ["Temperatura (0 a +60 °C)", "Umidade relativa", "Luminosidade"],
        "custo_unitario_brl": 460.0,
        "instalacao_unitaria_brl": 120.0,
        "mensalidade_saas_brl": 32.0,
        "economia_mensal_base_brl": 195.0,
        "reducao_energia_pct": 13.0,
        "reducao_paradas_pct": 12.0,
        "segmentos_ideais": ["predial", "varejo", "logistica", "autocentro"],
        "dores_ideais": ["clima", "energia", "visibilidade"],
    },
    "EP111": {
        "codigo": "EP111",
        "nome": "Bzu Endpoint EP111 — Sonda Externa para Cadeia Fria",
        "categoria": "Câmaras Frias, Freezers e Ultracongelados",
        "resumo": "Endpoint com sonda externa em aço inox (−40 a +125 °C) projetado para freezers, câmaras frias e conservação de perecíveis e termolábeis.",
        "aplicacoes": [
            "Monitoramento contínuo de câmaras frias, balcões refrigerados e freezers",
            "Prevenção de perdas de alimentos, medicamentos, vacinas e insumos",
            "Automação de relatórios de conformidade sanitária (ANVISA / MAPA)",
        ],
        "variaveis_monitoradas": ["Temperatura (−40 a +125 °C)", "Umidade"],
        "custo_unitario_brl": 590.0,
        "instalacao_unitaria_brl": 150.0,
        "mensalidade_saas_brl": 38.0,
        "economia_mensal_base_brl": 290.0,
        "reducao_energia_pct": 15.0,
        "reducao_paradas_pct": 28.0,
        "segmentos_ideais": ["alimentacao", "saude", "logistica", "varejo"],
        "dores_ideais": ["perdas", "clima", "energia"],
    },
    "EP121": {
        "codigo": "EP121",
        "nome": "Bzu Endpoint EP121 — Abertura de Porta + Ambiente",
        "categoria": "Controle de Portas/Janelas e Infiltração Térmica",
        "resumo": "Combina sensor magnético de abertura (porta/janela aberta ou fechada) com leitura de temperatura, umidade e luminosidade (até 50 m do gateway).",
        "aplicacoes": [
            "Detecção de portas de câmaras frias ou docas esquecidas abertas",
            "Redução de infiltração térmica e sobrecarga em sistemas de refrigeração",
            "Monitoramento de acesso e abertura em salas restritas e estoques",
        ],
        "variaveis_monitoradas": ["Status porta/janela", "Tempo de abertura", "Temperatura", "Umidade", "Luminosidade"],
        "custo_unitario_brl": 540.0,
        "instalacao_unitaria_brl": 140.0,
        "mensalidade_saas_brl": 35.0,
        "economia_mensal_base_brl": 250.0,
        "reducao_energia_pct": 14.0,
        "reducao_paradas_pct": 20.0,
        "segmentos_ideais": ["alimentacao", "logistica", "predial", "saude"],
        "dores_ideais": ["portas", "perdas", "energia"],
    },
    "EP200": {
        "codigo": "EP200",
        "nome": "Bzu Endpoint EP200 — Qualidade do Ar Interior",
        "categoria": "eCO₂, Compostos Voláteis (TVOC) e Material Particulado",
        "resumo": "Monitor multiparâmetro de qualidade do ar (eCO₂, TVOC, PM1.0 a PM10, temperatura e umidade), instalado a até 2 m do Bzu Gateway.",
        "aplicacoes": [
            "Renovação de ar sob demanda em hospitais, salas de aula, escritórios e indústrias",
            "Monitoramento de poeira, partículas suspensas e compostos voláteis",
            "Conformidade de qualidade do ar interior e saúde ocupacional",
        ],
        "variaveis_monitoradas": ["eCO₂", "TVOC", "PM1.0 / PM2.5 / PM4.0 / PM10", "Temperatura", "Umidade"],
        "custo_unitario_brl": 890.0,
        "instalacao_unitaria_brl": 180.0,
        "mensalidade_saas_brl": 48.0,
        "economia_mensal_base_brl": 310.0,
        "reducao_energia_pct": 12.0,
        "reducao_paradas_pct": 18.0,
        "segmentos_ideais": ["saude", "predial", "industria"],
        "dores_ideais": ["ar", "clima", "produtividade"],
    },
    "EP400": {
        "codigo": "EP400",
        "nome": "Bzu Endpoint EP400 — Medidor de Energia Trifásico",
        "categoria": "Consumo e Qualidade de Energia Elétrica",
        "resumo": "Medidor trifásico com neutro (até 100 A/fase e 390 V, instalação NR-10) para monitorar kWh, potência, tensão, corrente e frequência por circuito ou máquina.",
        "aplicacoes": [
            "Rateio e auditoria de consumo elétrico (kWh) por quadro, setor ou equipamento",
            "Identificação de máquinas/compressores ligados sem carga e picos de demanda",
            "Acompanhamento elétrico contínuo de motores, bombas, fornos e HVAC",
        ],
        "variaveis_monitoradas": ["Tensão e corrente por fase/neutro", "Potência ativa/reativa/aparente", "Energia (kWh)", "Frequência"],
        "custo_unitario_brl": 980.0,
        "instalacao_unitaria_brl": 260.0,
        "mensalidade_saas_brl": 55.0,
        "economia_mensal_base_brl": 440.0,
        "reducao_energia_pct": 19.0,
        "reducao_paradas_pct": 26.0,
        "segmentos_ideais": ["industria", "autocentro", "alimentacao", "predial"],
        "dores_ideais": ["energia", "paradas", "produtividade"],
    },
    "EP500": {
        "codigo": "EP500",
        "nome": "Bzu Endpoint EP500 — Pressão Diferencial",
        "categoria": "Pressurização de Salas Limpas, Filtros e Dutos",
        "resumo": "Transdutor de pressão diferencial (−125 a +125 Pa) para ar e gases não agressivos em salas limpas, hospitais e sistemas de filtragem (até 50 m do gateway).",
        "aplicacoes": [
            "Garantia de cascata de pressão positiva/negativa em salas limpas e laboratórios",
            "Detecção precoce de saturação/entupimento de filtros em sistemas de ventilação",
            "Controle ambiental rigoroso em áreas farmacêuticas, hospitalares e industriais",
        ],
        "variaveis_monitoradas": ["Pressão diferencial (−125 a +125 Pa)"],
        "custo_unitario_brl": 920.0,
        "instalacao_unitaria_brl": 210.0,
        "mensalidade_saas_brl": 52.0,
        "economia_mensal_base_brl": 360.0,
        "reducao_energia_pct": 13.0,
        "reducao_paradas_pct": 25.0,
        "segmentos_ideais": ["saude", "industria"],
        "dores_ideais": ["pressao", "paradas", "ar"],
    },
}

# Bzu Gateway V1.4 possui 4 portas RJ45 para endpoints
CUSTO_GATEWAY_BRL = 1650.0
DISPOSITIVOS_POR_GATEWAY = 4

FATOR_COLETA: Dict[str, Dict[str, Any]] = {
    "nao-coletamos": {
        "rotulo": "Não coletamos dados atualmente",
        "multiplicador_economia": 1.18,
        "bonus_energia_pct": 2.5,
        "descricao": "Alto potencial de ganho rápido ao eliminar pontos cegos operacionais e desperdícios invisíveis.",
    },
    "planilha-manual": {
        "rotulo": "Controle por planilha manual",
        "multiplicador_economia": 1.10,
        "bonus_energia_pct": 1.5,
        "descricao": "Ganho expressivo em velocidade de decisão, redução de rondas manuais e alertas em tempo real.",
    },
    "sensoriamento": {
        "rotulo": "Já possui sensoriamento parcial",
        "multiplicador_economia": 0.92,
        "bonus_energia_pct": 0.0,
        "descricao": "Foco em centralização na Bzu Cloud, cobertura de ativos críticos e alertas automáticos.",
    },
    "ia": {
        "rotulo": "Já utiliza IA / analytics",
        "multiplicador_economia": 0.88,
        "bonus_energia_pct": 0.0,
        "descricao": "Otimização fina alimentando modelos de gestão com telemetria IoT de alta frequência.",
    },
}

SEGMENTOS: Dict[str, Dict[str, Any]] = {
    "industria": {
        "rotulo": "Indústria e Manufatura",
        "multiplicador_economia": 1.12,
        "foco": "consumo elétrico trifásico (EP400), pressurização/ventilação e ambiente fabril",
        "mix_padrao": [("EP400", 0.50), ("EP101", 0.30), ("EP500", 0.20)],
    },
    "alimentacao": {
        "rotulo": "Alimentação e Cadeia Fria",
        "multiplicador_economia": 1.14,
        "foco": "conservação em câmaras frias (EP111), controle de abertura de portas (EP121) e energia (EP400)",
        "mix_padrao": [("EP111", 0.45), ("EP121", 0.30), ("EP400", 0.25)],
    },
    "autocentro": {
        "rotulo": "Autocentros e Serviços Automotivos",
        "multiplicador_economia": 1.06,
        "foco": "consumo elétrico de elevadores/compressores (EP400), qualidade do ar (EP200) e ambiente (EP101)",
        "mix_padrao": [("EP400", 0.50), ("EP101", 0.35), ("EP200", 0.15)],
    },
    "saude": {
        "rotulo": "Saúde, Clínicas e Laboratórios",
        "multiplicador_economia": 1.10,
        "foco": "termoestabilidade de insumos/vacinas (EP111), pressão diferencial (EP500) e qualidade do ar (EP200)",
        "mix_padrao": [("EP111", 0.35), ("EP500", 0.35), ("EP200", 0.30)],
    },
    "logistica": {
        "rotulo": "Logística e Armazenagem",
        "multiplicador_economia": 1.05,
        "foco": "controle de docas/portas (EP121), microclima de galpões (EP101/EP111) e energia (EP400)",
        "mix_padrao": [("EP121", 0.40), ("EP101", 0.35), ("EP400", 0.25)],
    },
    "predial": {
        "rotulo": "Edifícios, Varejo e Instalações",
        "multiplicador_economia": 1.00,
        "foco": "eficiência energética em climatização e iluminação (EP400, EP101) e qualidade do ar (EP200)",
        "mix_padrao": [("EP101", 0.45), ("EP400", 0.35), ("EP200", 0.20)],
    },
    "frotas": {
        "rotulo": "Bases de Frota e Apoio Operacional",
        "multiplicador_economia": 1.04,
        "foco": "consumo energético de oficinas/garagens (EP400), portas de pátio/almoxarifado (EP121) e qualidade do ar (EP200)",
        "mix_padrao": [("EP400", 0.45), ("EP121", 0.35), ("EP200", 0.20)],
    },
}

MODOS_OPERACAO: Dict[str, Dict[str, Any]] = {
    "comercial": {
        "rotulo": "Horário comercial (até 10h/dia)",
        "horas_dia": 10,
        "multiplicador_economia": 1.0,
    },
    "dois-turnos": {
        "rotulo": "Dois turnos (até 16h/dia)",
        "horas_dia": 16,
        "multiplicador_economia": 1.2,
    },
    "continuo": {
        "rotulo": "Operação contínua 24/7",
        "horas_dia": 24,
        "multiplicador_economia": 1.4,
    },
}


def listar_dispositivos() -> List[Dict[str, Any]]:
    """Retorna a lista oficial de dispositivos do catálogo Bzu Tech."""
    return list(DISPOSITIVOS_BZU.values())
