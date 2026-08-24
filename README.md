# Laboratório Virtual de Fisiologia do Exercício

O **Laboratório Virtual de Fisiologia do Exercício** é um projeto de finalidade educacional universitária. Ele oferece um ambiente didático para explorar conceitos de fisiologia do exercício por meio de simulações, atividades de interpretação e comparação de respostas fisiológicas.

A aplicação atual foi desenvolvida em **Python** com **Streamlit**.

> Este laboratório é educacional. Seus resultados não correspondem a medidas fisiológicas reais e não devem ser usados para diagnóstico ou prescrição individual de exercício.

## Módulo atualmente implementado

O módulo existente simula um **teste incremental em cicloergômetro** para dois perfis fisiológicos predefinidos. O usuário pode configurar um protocolo manual ou selecionar protocolos com incrementos definidos de potência.

O módulo apresenta respostas simuladas de frequência cardíaca, VO₂ e lactato, além de intensidade relativa, carga didática acumulada, identificação didática de LT1 e LT2, zonas de intensidade, comparação entre participantes, atividades de interpretação e geração de um laudo didático em PDF.

Os cálculos incluem modelos e simplificações adotados exclusivamente para fins didáticos. Eles não equivalem a uma avaliação fisiológica individual realizada em laboratório.

## Estrutura atual do projeto

```text
.
├── app.py
├── requirements.txt
├── AGENTS.md
├── README.md
└── docs/
    ├── ESTADO_ATUAL.md
    ├── FUNDAMENTACAO_CIENTIFICA.md
    ├── AUDITORIA_CIENTIFICA.md
    └── ROADMAP.md
```

- `app.py`: contém atualmente o motor da simulação, os perfis, os gráficos, as atividades didáticas, a geração do PDF e toda a interface Streamlit.
- `requirements.txt`: registra as dependências Python diretas e suas versões.
- `AGENTS.md`: estabelece o contexto do projeto e as regras permanentes que devem orientar alterações futuras.
- `docs/`: reúne a documentação do estado atual, a estrutura para fundamentação científica, a auditoria dos componentes do modelo e o roadmap.

## Preparação do ambiente no macOS ou Linux

Na raiz do projeto, crie um ambiente virtual local:

```bash
python3 -m venv .venv
```

Ative o ambiente:

```bash
source .venv/bin/activate
```

Instale as dependências:

```bash
python -m pip install -r requirements.txt
```

A pasta `.venv/` não faz parte do repositório. Cada pessoa ou agente deve criá-la localmente seguindo os comandos acima.

## Execução do aplicativo

Com o ambiente virtual ativado, execute:

```bash
python -m streamlit run app.py
```

Também é possível executar sem ativar previamente o ambiente:

```bash
.venv/bin/python -m streamlit run app.py
```

O Streamlit iniciará um servidor local e informará no terminal o endereço para acesso pelo navegador. Para encerrar, use `Ctrl+C` no terminal em que o servidor estiver sendo executado.

## Documentação disponível

- [`docs/ESTADO_ATUAL.md`](docs/ESTADO_ATUAL.md): descrição detalhada das funcionalidades, da estrutura, das regras de simulação e das limitações existentes no aplicativo.
- [`docs/FUNDAMENTACAO_CIENTIFICA.md`](docs/FUNDAMENTACAO_CIENTIFICA.md): estrutura reservada para documentação científica futura. Equações, parâmetros e justificativas não devem ser incorporados sem validação explícita.
- [`docs/AUDITORIA_CIENTIFICA.md`](docs/AUDITORIA_CIENTIFICA.md): inventário em formato de auditoria dos componentes fisiológicos, aproximações didáticas, regras operacionais e parâmetros que ainda precisam de documentação ou validação.
- [`docs/ROADMAP.md`](docs/ROADMAP.md): ideias planejadas para possíveis expansões, sem autorização automática para implementação.

## Regras para alterações futuras

O laboratório utiliza modelos e simplificações didáticas. Qualquer alteração em equações, parâmetros fisiológicos, critérios de LT1/LT2, zonas ou regras de simulação deve respeitar integralmente o [`AGENTS.md`](AGENTS.md) e depender de instrução explícita.

Conceitos baseados em evidência e simplificações usadas apenas para fins didáticos devem permanecer claramente diferenciados. Referências científicas não devem ser inventadas.

## Expansões previstas

O teste incremental em cicloergômetro é o primeiro módulo de uma possível plataforma educacional de laboratórios virtuais. O roadmap registra ideias para novos módulos de Fisiologia do Exercício e possíveis expansões para áreas relacionadas.

Esses itens são apenas **ideias planejadas**. Eles não devem ser considerados funcionalidades atualmente implementadas nem aprovadas para implementação imediata.
