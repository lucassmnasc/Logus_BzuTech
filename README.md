# IoT para máxima eficiência

Projeto 2 do Grupo 11 do semestre 2026.2 da CESAR School, realizado para a empresa _Bzu Tech_, especializada em soluções de IoT.

🔗 [Site do projeto](https://sites.google.com/cesar.school/grupo-11-projetos-2/in%C3%ADcio) | [Repositório](https://github.com/lucassmnasc/Logus_BzuTech)

## Sobre o projeto

A _Bzu Tech_ é uma empresa de IoT focada na consolidação e gestão de empresas do setor de serviços automotivos e de mobilidade no Brasil, com atuação forte em redes de autocentros e manutenção veicular.

O nosso projeto busca **educar empresas sobre a importância de coletar dados operacionais por meio de IoT**, para melhorar a gestão e a tomada de decisão. Esse conhecimento também é transformado em percepção de mercado e direcionamento estratégico para a marca. Assim, surge a ___Logus___, uma empresa de consultoria focada no alavancamento de empresas de tecnologia interessadas em conseguir aumentar seu alcance no mercado, como é o caso da _Bzu Tech_.

## A solução

Uma aba com **IA preditiva** dentro da plataforma, que **simula quanto o empreendedor pode economizar na operação**, de forma personalizada, a partir dos dados que ele preenche.

## Funcionalidades

- **Questionário da operação:** o empreendedor informa segmento, porte, setores, horário de funcionamento, conta de energia e outros dados da empresa.
- **Simulação de economia:** cálculo da economia potencial, do **ROI** e do **payback** a partir das respostas, usando regras próprias e o catálogo de dispositivos da Bzu Tech.
- **Recomendação de dispositivos:** sugestão dos sensores Bzu Tech (linha EP, Bzu Gateway e Bzu Cloud) mais adequados para a operação.
- **Análise com IA:** a IA comenta o resultado da simulação e consulta preços e tendências atuais na web. Os números principais continuam vindo das regras do sistema.
- **Chatbot "Bizu" AI:** tira dúvidas sobre IoT e sobre os sensores da Bzu Tech, entende dados da operação escritos na conversa e calcula a economia na hora.
- **Relatório em PDF:** exportação do resultado da simulação.

## Como chegamos nela

1. **Desk Research:** Pesquisa sobre o uso de IoT no mercado brasileiro (notícias, dados, produções acadêmicas, vídeos, podcasts e blogs).
2. **Pesquisa com Usuários:** Criação do formulário de entrevista.
3. **Entrevistas e Questionário:** Coleta e organização das respostas.
4. **Matriz de Priorização:** Brainstorm e filtro das ideias por impacto/valor e esforço/custo.
5. **Ideação:** Definição da IA preditiva de simulação de economia.

## Tecnologias

- Python
- Django (Back-end e interface web)
- API da Anthropic (Claude), com busca na web, para a análise da simulação
- API do Google Gemini para o chatbot "Bizu" AI
- ReportLab para gerar o relatório em PDF

## Como executar

```bash
# clonar o repositório
git clone https://github.com/lucassmnasc/Logus_BzuTech.git
cd Logus_BzuTech

# criar e ativar o ambiente virtual
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# instalar as dependências
pip install -r requirements.txt

# configurar as chaves de API (veja a seção abaixo)
cp .env.example .env

# rodar o projeto
python manage.py makemigrations
python manage.py migrate
python manage.py runserver
```

Depois, acesse `http://127.0.0.1:8000`.

### Chaves de API

Preencha as chaves no arquivo `.env`:

| Variável | Para que serve | Se ficar vazia |
|---|---|---|
| `ANTHROPIC_API_KEY` | Análise da simulação com IA | A simulação mostra só o cálculo base, sem a análise da IA |
| `GEMINI_API_KEY` | Respostas generativas do chatbot "Bizu" AI | O chatbot funciona normalmente com o motor preditivo local |

Opcionalmente, também dá para trocar os modelos usados com `ANTHROPIC_MODEL` e `GEMINI_MODEL`.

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

© 2026 Grupo 11 – CESAR School & Bzu Tech

---
</div>
