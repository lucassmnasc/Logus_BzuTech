# Simulador IoT — Bzu Tech ("Bizu" AI)

Projeto 2 do Grupo 11 (2026.2) da **CESAR School** em parceria com a **Bzu Tech**, desenvolvido pela consultoria **Logus**.

🔗 [Site do projeto](https://sites.google.com/cesar.school/grupo-11-projetos-2/in%C3%ADcio) | [Repositório](https://github.com/lucassmnasc/Projetos2_BZU)

## Sobre o projeto

Plataforma web interativa com **motor determinístico de engenharia + Inteligência Artificial (`"Bizu" AI`)** que educa empresas sobre IoT, mapeia suas operações e simula o potencial de retorno antes do investimento em hardware.

## Principais funcionalidades

- **Conta e Histórico ("Suas Simulações"):** login seguro para salvar diagnósticos, revisitar dashboards e baixar relatórios em PDF a qualquer momento.
- **Questionário Ramificado (19 perguntas em 3 blocos):** mapeia perfil empresarial (BNDES), maturidade atual de monitoramento, turnos e diagnóstico específico para 9 setores — com continuação rápida quando o usuário seleciona múltiplos setores.
- **Recomendação Técnica Oficial Bzu Tech:** dimensiona automaticamente `EP101.1`, `EP111`, `EP121`, `EP200`, `EP400`, `EP500`, `Bzu Gateway V1.4` e `Bzu Cloud` pelas respostas e pela área ($\text{m}^2$).
- **Dashboard Executivo & Relatório em PDF (9 indicadores):** economia operacional mensal/anual, redução de consumo energético (kWh e R$), redução de perdas/desperdícios, horas economizadas, **Payback**, **ROI (12 e 36 meses)**, projeção líquida de **3 e 5 anos** e melhorias por monitoramento.
- **Metodologia e Bases Públicas:** fundamentado em **IPMVP (EVO)**, **U.S. DOE (EMIS)**, **ANEEL**, **EPE**, **IBGE/BNDES** e **INMET**, encaminhando o lead qualificado ao Comercial Bzu para orçamento sob medida em até **48h úteis**.
- **Assistente `"Bizu" AI`:** widget flutuante (com abertura educativa automática na Pergunta 3) e página dedicada `/chat/` integrados ao **Google Gemini** com fallback preditivo local.

## Tecnologias

- **Python 3.12+** & **Django 5/6**
- **Google Gemini SDK (`google-genai`)** & **Anthropic SDK (`anthropic`)**
- **ReportLab** (geração de relatórios executivos em PDF com gráficos)
- **HTML5, CSS3 (Glassmorphism) e JavaScript Vanilla**

## Como executar

```bash
# 1. Clonar o repositório
git clone https://github.com/lucassmnasc/Projetos2_BZU.git
cd Projetos2_BZU

# 2. Criar e ativar o ambiente virtual (.venv)
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Configurar variáveis de ambiente (opcional para chaves de IA e SMTP)
cp .env.example .env
# Edite o .env e adicione sua GEMINI_API_KEY (https://aistudio.google.com/apikey)

# 5. Aplicar migrações e iniciar o servidor
python manage.py migrate
python manage.py runserver
```

Acesse `http://127.0.0.1:8000/`. Para rodar os testes automatizados:

```bash
python manage.py test
```

## Equipe

<div align="center">

| Nome | Função |
|---|---|
| Arthur Andrade | Desenvolvedor |
| Lucas Silva | Desenvolvedor |
| Mariana Melo | Desenvolvedora |
| Matheus Trajano | Desenvolvedor |
| Paulo Fonseca | Desenvolvedor |
| Ricardo Bayma | Desenvolvedor |
| Manuella Fontenelle | Designer |
| Maria Catharina | Designer |
| Maria Eduarda | Designer |
| Sofia Nunes | Designer |

© 2026 Grupo 11 – CESAR School, Logus & Bzu Tech

</div>
