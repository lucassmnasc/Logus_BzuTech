"""
"Bizu" AI — chatbot especialista em IoT da Bzu Tech (Google Gemini API + motor inteligente local).

1. Responde dúvidas conceituais e técnicas sobre IoT, sensores Bzu Tech (EP101.1, EP111, EP121,
   EP200, EP400, EP500, Bzu Gateway V1.4 e Bzu Cloud), eficiência energética, cadeia fria,
   qualidade do ar, pressão diferencial e funcionamento do simulador;
2. Quando o usuário descreve dados da sua operação, extrai os parâmetros e calcula de forma
   determinística os dispositivos sugeridos, economia potencial, Payback e ROI;
3. Usa a API oficial Google Gemini (`google-genai`) sempre que `GEMINI_API_KEY` (ou `GOOGLE_API_KEY`)
   estiver configurada no `.env` ou nas variáveis de ambiente, adaptando-se livremente à pergunta.
"""

from __future__ import annotations

import json
import logging
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .catalog import DISPOSITIVOS_BZU
from .extracao import _RE_EP, extrair_parametros_mensagem, parse_valor_monetario  # noqa: F401
from .recomendacao import GATEWAY, PLATAFORMA, PORTFOLIO
from .roi_engine import analisar_operacao, formatar_brl

logger = logging.getLogger(__name__)

NOME_IA = '"Bizu" AI'
ARQUIVO_CONHECIMENTO = Path(__file__).resolve().parent.parent / "conhecimento" / "iot_empresas.txt"
ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"

_ENV_MTIME: float = -1.0
_CLIENTE_CACHE: Tuple[str, int, Any] = ("", 0, None)

_RE_SAUDACAO = re.compile(r"^(oi|ol[áa]|bom dia|boa tarde|boa noite|e a[ií]|hello|hi|opa|tudo bem)\b[!.,?\s]*")
_RE_PERGUNTA_CONCEITUAL = re.compile(
    r"\b(o que [eé]|me explique|explica|explicar|como funciona|para que serve|qual a diferen[çc]a|"
    r"quais s[ãa]o os sensores|quais dispositivos|quais endpoints|sobre iot|entender iot|"
    r"benef[íi]cios d[aeo] iot|vantagens d[aeo] iot|bzu cloud|gateway|ep\s?101|ep\s?111|ep\s?121|"
    r"ep\s?200|ep\s?300|ep\s?400|ep\s?500|ep\s?600)\b"
)

# Só considera que há uma operação para simular quando o cliente informou dados reais da empresa/planta
# (ignora `coleta_atual` isolado vindo do sessionStorage para não disparar diagnóstico falso!).
_CHAVES_OPERACAO_FORTE = (
    "qtd_dispositivos",
    "dispositivos",
    "segmento",
    "modo_operacao",
    "endpoint_preferido",
    "custo_energia_mensal",
    "custo_manutencao_mensal",
    "principal_dor",
    "empresa",
    "descricao_operacao",
)


def _carregar_env_local() -> None:
    """Recarrega o arquivo .env automaticamente sempre que ele for salvo/modificado."""
    global _ENV_MTIME
    if not ENV_PATH.exists():
        return
    try:
        mtime = ENV_PATH.stat().st_mtime
        if mtime == _ENV_MTIME:
            return
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and (not os.environ.get(key) or mtime != _ENV_MTIME):
                if value or key not in os.environ:
                    os.environ[key] = value
        _ENV_MTIME = mtime
    except OSError:
        pass


def _obter_api_key() -> str:
    _carregar_env_local()
    return (
        os.environ.get("GEMINI_API_KEY", "").strip()
        or os.environ.get("GOOGLE_API_KEY", "").strip()
    )


def _timeout_ms() -> int:
    try:
        return max(5000, int(os.environ.get("GEMINI_TIMEOUT_MS", "25000")))
    except ValueError:
        return 25000


def _modelo() -> str:
    _carregar_env_local()
    return os.environ.get("GEMINI_MODEL", "").strip() or "gemini-2.5-flash"


def _cliente_gemini():
    """Retorna cliente Gemini reutilizável; nunca faz cache permanente de `None`."""
    global _CLIENTE_CACHE
    api_key = _obter_api_key()
    if not api_key:
        return None
    timeout = _timeout_ms()
    chave_cache, timeout_cache, cliente = _CLIENTE_CACHE
    if cliente is not None and chave_cache == api_key and timeout_cache == timeout:
        return cliente
    try:
        from google import genai
        from google.genai import types

        novo = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=timeout))
        _CLIENTE_CACHE = (api_key, timeout, novo)
        return novo
    except Exception:
        logger.exception("Falha ao inicializar o cliente Gemini")
        return None


@lru_cache(maxsize=1)
def _base_conhecimento_bzu() -> str:
    texto_arq = ""
    try:
        if ARQUIVO_CONHECIMENTO.exists():
            texto_arq = ARQUIVO_CONHECIMENTO.read_text(encoding="utf-8").strip()
    except OSError:
        pass

    portfolio_oficial = [
        {"codigo": cod, "nome": d["nome"], "mede": d["mede"], "limites": d["limites"]}
        for cod, d in PORTFOLIO.items()
    ]
    return (
        f"{texto_arq}\n\n"
        f"PORTFÓLIO TÉCNICO OFICIAL BZU TECH:\n{json.dumps(portfolio_oficial, ensure_ascii=False)}\n"
        f"GATEWAY: {json.dumps(GATEWAY, ensure_ascii=False)}\n"
        f"PLATAFORMA: {json.dumps(PLATAFORMA, ensure_ascii=False)}"
    )


def _simulacao_resumida(sim: Dict[str, Any]) -> str:
    resumo = {
        "parametros": sim["parametros"],
        "pacote": sim["pacote_recomendado"],
        "gateways": sim["qtd_gateways"],
        "dispositivos_sugeridos": [
            {"codigo": d["codigo"], "quantidade": d["quantidade"], "categoria": d["categoria"]}
            for d in sim["dispositivos_sugeridos"]
        ],
        "formatado": {
            "economia_mensal": sim["formatado"]["economia_mensal"],
            "economia_anual": sim["formatado"]["economia_anual"],
            "roi_12m": sim["formatado"]["roi_12m"],
            "payback": sim["formatado"]["payback"],
            "reducao_energia": sim["formatado"]["reducao_energia"],
        },
    }
    return json.dumps(resumo, ensure_ascii=False)


def _montar_system_prompt(
    simulacao: Dict[str, Any],
    tem_dados: bool = False,
    contexto_usuario: Optional[Dict[str, Any]] = None,
) -> str:
    bloco_operacao = (
        f"DADOS DA OPERAÇÃO INFORMADOS PELO USUÁRIO (simulação calculada pelo motor Python):\n"
        f"{_simulacao_resumida(simulacao)}\n"
        if tem_dados
        else "O usuário AINDA NÃO descreveu os números de uma operação específica nesta conversa. "
        "NÃO invente nem apresente um diagnóstico de '80 pontos / autocentro' sem que ele peça ou informe dados.\n"
    )
    extra_questionario = ""
    if contexto_usuario and contexto_usuario.get("ultima_simulacao_questionario"):
        extra_questionario = (
            "\nÚLTIMA SIMULAÇÃO DO QUESTIONÁRIO DESTE USUÁRIO NA PLATAFORMA:\n"
            f"{json.dumps(contexto_usuario['ultima_simulacao_questionario'], ensure_ascii=False)}\n"
        )

    return (
        f'Você é a {NOME_IA}, assistente especialista em IoT e eficiência operacional da Bzu Tech.\n'
        "Seu objetivo é conversar de forma natural, inteligente e adaptativa sobre:\n"
        "- O que é IoT, como funciona na prática e onde gera retorno nas empresas;\n"
        "- Os sensores e soluções reais da Bzu Tech (EP101.1, EP111, EP121, EP200, EP400, EP500, "
        "Bzu Gateway V1.4 e Bzu Cloud) e como funcionam o questionário e a simulação da plataforma;\n"
        "- Diagnóstico operacional, recomendação de sensores, economia potencial, Payback e ROI quando o "
        "usuário informar dados da operação ou perguntar sobre sua simulação.\n\n"
        "REGRAS IMPORTANTES:\n"
        "1. ADAPTE-SE À PERGUNTA DO USUÁRIO: se ele pedir uma explicação conceitual (ex.: 'me explique sobre IoT', "
        "'o que faz o EP111?', 'como reduzir conta de energia com IoT?'), responda diretamente à dúvida dele de forma "
        "didática, clara e contextualizada à Bzu Tech — NÃO despeje relatório financeiro padronizado sem contexto.\n"
        "2. NÃO SIMULE PREÇO FECHADO DE IMPLEMENTAÇÃO IoT: conforme regra da Bzu Tech, o custo exato de sensores, "
        "gateways, instalação e conectividade não é orçado automaticamente; oriente que o Comercial da \"Bizu\" "
        "entra em contato em até 48h úteis para proposta sob medida.\n"
        "3. Quando houver dados da operação do usuário, utilize os números calculados abaixo sem inventar contas.\n"
        "4. Responda sempre em português do Brasil usando Markdown limpo (parágrafos curtos, negrito e listas quando útil), "
        "com até ~220 palavras.\n\n"
        f"CONHECIMENTO BZU TECH:\n{_base_conhecimento_bzu()}\n\n"
        f"{bloco_operacao}{extra_questionario}"
    )


def _chamar_gemini(
    mensagem: str,
    simulacao: Dict[str, Any],
    historico: Optional[List[Dict[str, str]]] = None,
    tem_dados: bool = False,
    contexto_usuario: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    client = _cliente_gemini()
    if client is None:
        return None
    from google.genai import types

    contents: List[Dict[str, Any]] = []
    for item in (historico or [])[-8:]:
        if not isinstance(item, dict):
            continue
        role = "model" if item.get("role") in ("assistant", "model", "bot") else "user"
        text = str(item.get("content") or item.get("text") or "").strip()[:2000]
        if not text or (not contents and role == "model"):
            continue
        if contents and contents[-1]["role"] == role:
            contents[-1]["parts"][0]["text"] += "\n\n" + text
        else:
            contents.append({"role": role, "parts": [{"text": text}]})
    if contents and contents[-1]["role"] == "user":
        contents.pop()
    contents.append({"role": "user", "parts": [{"text": mensagem[:4000]}]})

    modelos_tentativa = [_modelo()]
    if "gemini-2.0-flash" not in modelos_tentativa:
        modelos_tentativa.append("gemini-2.0-flash")

    instrucao = _montar_system_prompt(simulacao, tem_dados, contexto_usuario)
    for nome_modelo in modelos_tentativa:
        try:
            extra = {"thinking_config": types.ThinkingConfig(thinking_budget=0)} if "2.5-flash" in nome_modelo else {}
            response = client.models.generate_content(
                model=nome_modelo,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=instrucao,
                    temperature=0.45,
                    max_output_tokens=950,
                    **extra,
                ),
            )
            texto = (getattr(response, "text", None) or "").strip()
            if texto:
                return texto
        except Exception:
            logger.warning("Falha ao consultar modelo Gemini %s", nome_modelo, exc_info=True)
    return None


def _tem_dados_operacao(ctx: Dict[str, Any]) -> bool:
    return any(ctx.get(k) not in (None, "", 0) for k in _CHAVES_OPERACAO_FORTE)


def _eh_pergunta_conceitual_sem_dados(mensagem: str, ctx_novo: Dict[str, Any], ctx_anterior: Dict[str, Any]) -> bool:
    """Detecta perguntas conceituais ('me explique sobre IoT', 'quais sensores existem') sem dados operacionais."""
    adicionou_dados = any(
        ctx_novo.get(k) != (ctx_anterior or {}).get(k) and ctx_novo.get(k) not in (None, "", 0)
        for k in ("qtd_dispositivos", "custo_energia_mensal", "custo_manutencao_mensal", "empresa")
    )
    if adicionou_dados:
        return False
    return bool(_RE_PERGUNTA_CONCEITUAL.search(mensagem.lower()))


def _resposta_fallback_local(
    mensagem: str,
    simulacao: Dict[str, Any],
    tem_dados: bool = False,
    contexto_usuario: Optional[Dict[str, Any]] = None,
) -> str:
    """Motor conversacional inteligente local sobre IoT e portfólio Bzu Tech (quando sem GEMINI_API_KEY)."""
    texto = mensagem.lower().strip()
    param = simulacao["parametros"]
    fin = simulacao["financeiro"]
    fmt = simulacao["formatado"]
    mix = simulacao["dispositivos_sugeridos"]

    # 1. Saudação
    if _RE_SAUDACAO.fullmatch(texto) or (not tem_dados and len(texto) < 22 and _RE_SAUDACAO.match(texto)):
        return (
            f"Olá! Sou a **{NOME_IA}**, especialista em IoT da **Bzu Tech**.\n\n"
            "Você pode me perguntar qualquer dúvida sobre:\n"
            "- **O que é IoT** e como ela reduz custos de energia, perdas e inspeções manuais;\n"
            "- **Sensores Bzu Tech** (`EP101.1`, `EP111`, `EP121`, `EP200`, `EP400`, `EP500`, `Bzu Gateway` e `Bzu Cloud`);\n"
            "- **Simulação da sua operação** (descreva seu segmento, área/equipamentos e conta de energia para eu estimar dispositivos, Payback e ROI)."
        )

    # 2. Pergunta sobre um dispositivo específico do portfólio oficial (EP101, EP111, EP121, EP200, EP400, EP500)
    m_port = re.search(r"\b(ep\s?101(?:\.1)?|ep\s?111|ep\s?121|ep\s?200|ep\s?400|ep\s?500|ep\s?300|ep\s?600)\b", texto)
    if m_port and (not tem_dados or any(k in texto for k in ("o que", "qual", "sobre", "detalhe", "serve", "faz", "mede", "como funciona"))):
        cod_raw = m_port.group(1).replace(" ", "").upper().split(".")[0]
        if cod_raw in PORTFOLIO:
            p = PORTFOLIO[cod_raw]
            return (
                f"**{p['nome']}**\n\n"
                f"- **Variáveis monitoradas:** {', '.join(p['mede'])}\n"
                f"- **Características técnicas:** {p['limites']}\n"
                f"- **Conectividade:** conecta-se ao **{GATEWAY['nome']}** e envia leituras contínuas para a **{PLATAFORMA['nome']}** com alertas automáticos.\n\n"
                "Se quiser saber quantas unidades fazem sentido na sua empresa, me conte o setor e a área ou faça o questionário do **Simulador**!"
            )
        if cod_raw in DISPOSITIVOS_BZU:
            ep = DISPOSITIVOS_BZU[cod_raw]
            apps = "\n".join(f"- {a}" for a in ep["aplicacoes"])
            return (
                f"**{ep['nome']}**\n\n{ep['resumo']}\n\n"
                f"- **Variáveis monitoradas:** {', '.join(ep['variaveis_monitoradas'])}\n"
                f"**Principais aplicações:**\n{apps}"
            )

    # 3. Explicação sobre IoT / como a Bzu Tech ajuda
    if any(k in texto for k in (
        "sobre iot", "o que é iot", "o que e iot", "explica iot", "explique sobre iot",
        "me explique", "como funciona a iot", "como funciona o iot", "internet das coisas",
        "para que serve iot", "benefícios da iot", "beneficios da iot", "vantagens da iot",
    )):
        return (
            "**O que é IoT (Internet das Coisas) nas empresas?**\n\n"
            "IoT é o uso de **sensores inteligentes conectados à nuvem** para medir em tempo real o que acontece "
            "em ambientes, máquinas, câmaras frias e quadros elétricos — substituindo rondas e planilhas manuais "
            "por alertas automáticos e histórico contínuo.\n\n"
            "**Onde a Bzu Tech gera mais resultado:**\n"
            "- **Energia elétrica (`EP400`):** identifica desperdícios fora de turno, picos de demanda e sobrecargas;\n"
            "- **Cadeia do frio e ambientes (`EP111`, `EP101.1`, `EP121`):** evita perdas de produtos por variação térmica ou portas abertas;\n"
            "- **Qualidade do ar e pressão (`EP200`, `EP500`):** monitora CO₂, partículas e pressurização de salas limpas e climatização.\n\n"
            "Quer saber onde a IoT traria mais retorno no seu negócio? Me diga o **segmento da sua empresa** e sua **principal dor operacional**!"
        )

    # 4. Pergunta sobre catálogo / quais sensores existem / comparativo / gateway / cloud
    if any(k in texto for k in ("quais sensores", "quais dispositivos", "portfólio", "portfolio", "compar", "diferen", "gateway", "bzu cloud")):
        linhas = "\n".join(
            f"- **{cod}** — {d['nome'].split('—')[-1].strip()}: mede *{', '.join(d['mede'])}*"
            for cod, d in PORTFOLIO.items()
        )
        return (
            "**Portfólio de Dispositivos IoT da Bzu Tech:**\n\n"
            f"{linhas}\n"
            f"- **Bzu Gateway V1.4:** {GATEWAY['descricao']}\n"
            f"- **Bzu Cloud:** {PLATAFORMA['descricao']}\n\n"
            "Qual variável ou ambiente da sua operação você tem mais interesse em monitorar?"
        )

    # 5. Perguntas sobre como funciona o simulador / orçamento / preço
    if any(k in texto for k in ("simulador", "questionário", "questionario", "quanto custa", "preço", "preco", "orçamento", "orcamento")) and not tem_dados:
        return (
            "**Como funciona o Simulador IoT da Bzu Tech:**\n\n"
            "1. Você responde um questionário rápido (3 a 5 minutos) mapeando o perfil da empresa, turno e setor prioritário;\n"
            "2. O sistema dimensiona os **dispositivos Bzu recomendados**, a **economia potencial (kWh e R$)**, "
            "**redução de perdas**, **horas economizadas**, **Payback** e **ROI em 3 e 5 anos**;\n"
            "3. Para evitar distorções sem vistoria, o **orçamento exato de implementação** é elaborado sob medida pelo "
            "**Comercial da \"Bizu\"**, que entra em contato em **até 48 horas úteis**.\n\n"
            "Se preferir uma estimativa rápida aqui pelo chat, me conte seu **segmento**, **quantidade de equipamentos** e **conta mensal de energia**!"
        )

    # 6. Se o usuário tem uma simulação do questionário salva na conta e pergunta sobre ela
    ult = (contexto_usuario or {}).get("ultima_simulacao_questionario")
    if ult and not tem_dados and any(k in texto for k in ("minha simulação", "minha simulacao", "meu resultado", "meu relatório", "meu relatorio", "roi", "payback", "economia")):
        return (
            f"**Resumo da sua última Simulação (#{ult['pk']} — {ult['setor']})**\n\n"
            f"- **Economia operacional estimada:** **{ult['economia_anual']}/ano** ({ult['economia_mensal']}/mês)\n"
            f"- **Redução energética:** {ult['reducao_energia']}\n"
            f"- **ROI referencial (12m):** **{ult['roi_12m']}** · **Payback:** **{ult['payback']}**\n"
            f"- **Dispositivos indicados:** {ult['dispositivos']}\n\n"
            "Você pode acessar todos os gráficos ou simular outros setores direto em **Meu perfil → Suas Simulações**!"
        )

    # 7. Se ainda não há dados operacionais, pede de forma amigável em vez de inventar '80 pontos / Autocentro'
    if not tem_dados:
        return (
            "Posso te ajudar tanto com dúvidas sobre **IoT e sensores da Bzu Tech** quanto calculando uma "
            "**pré-simulação personalizada** para a sua operação!\n\n"
            "Para eu estimar os **dispositivos ideais, economia anual, Payback e ROI**, me conte brevemente:\n"
            "1. Qual é o **segmento** da empresa (ex.: indústria, alimentação/cadeia fria, varejo, saúde, autocentro)?\n"
            "2. Quantos **equipamentos ou ambientes** deseja monitorar e como funcionam os **turnos**?\n"
            "3. Qual é o valor aproximado da **conta de energia mensal** ou principal problema atual?"
        )

    # 8. Com dados reais da operação informados pelo usuário: entrega o diagnóstico personalizado
    empresa = param.get("empresa") or ""
    titulo = f"{empresa} — {param['segmento_rotulo']}" if empresa else param["segmento_rotulo"]
    linhas_disp = "\n".join(
        f"- **{d['quantidade']}x {d['codigo']}** ({d['categoria']}) — {d['percentual_mix']}% do mix" for d in mix
    )
    dica = (
        "\n\nSe quiser refinar o cálculo energético, me informe também sua **conta mensal de energia (R$)**."
        if not param.get("custo_energia_mensal")
        else ""
    )
    return (
        f"**Diagnóstico Preliminar — {titulo}**\n"
        f"{param['qtd_dispositivos']} pontos monitorados · {param['modo_rotulo']}\n\n"
        f"**Arquitetura sugerida:**\n{linhas_disp}\n\n"
        f"**Indicadores estimados (12 meses):**\n"
        f"- **Economia anual potencial:** **{fmt['economia_anual']}** ({fmt['economia_mensal']}/mês)\n"
        f"- **Payback estimado:** **{fmt['payback']}** (~{fin['payback_meses']} meses)\n"
        f"- **ROI referencial (12m):** **{fmt['roi_12m']}**\n"
        f"- **Redução média de energia:** **{fmt['reducao_energia']}**\n\n"
        "*O orçamento de implementação sob medida é apresentado pelo Comercial da \"Bizu\" em até 48h úteis.*"
        f"{dica}"
    )


def responder_chat(
    mensagem: str,
    contexto: Optional[Dict[str, Any]] = None,
    historico: Optional[List[Dict[str, str]]] = None,
    contexto_usuario: Optional[Dict[str, Any]] = None,
) -> Tuple[str, Optional[Dict[str, Any]], Dict[str, Any], str]:
    """Retorna (resposta, simulacao | None, contexto_atualizado, modo_ia)."""
    ctx_base = dict(contexto or {})
    contexto_atualizado = extrair_parametros_mensagem(mensagem, ctx_base)
    conceitual_sem_novos_dados = _eh_pergunta_conceitual_sem_dados(mensagem, contexto_atualizado, ctx_base)
    tem_dados = _tem_dados_operacao(contexto_atualizado) and not (
        conceitual_sem_novos_dados and not _tem_dados_operacao(ctx_base)
    )

    simulacao_calculo = analisar_operacao(contexto_atualizado)
    simulacao_retorno = simulacao_calculo if tem_dados else None

    resposta = _chamar_gemini(
        mensagem=mensagem,
        simulacao=simulacao_calculo,
        historico=historico,
        tem_dados=tem_dados,
        contexto_usuario=contexto_usuario,
    )
    if resposta:
        return resposta, simulacao_retorno, contexto_atualizado, "gemini"

    resposta_local = _resposta_fallback_local(
        mensagem=mensagem,
        simulacao=simulacao_calculo,
        tem_dados=tem_dados,
        contexto_usuario=contexto_usuario,
    )
    return resposta_local, simulacao_retorno, contexto_atualizado, "local"
