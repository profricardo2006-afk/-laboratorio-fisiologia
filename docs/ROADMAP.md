# Roadmap do Laboratório Virtual de Fisiologia do Exercício

## Status deste documento

Os itens registrados neste roadmap são **ideias planejadas para possível desenvolvimento futuro**. Eles não constituem funcionalidades aprovadas para implementação imediata nem autorizam alterações no aplicativo atual.

Qualquer implementação dependerá de instrução específica e, quando aplicável, da definição prévia das decisões científicas, matemáticas e pedagógicas necessárias. Este documento não estabelece nem presume essas decisões.

## Visão da plataforma

O aplicativo atual de teste incremental em cicloergômetro constitui o primeiro módulo de uma possível plataforma educacional de laboratórios virtuais.

A plataforma poderá futuramente reunir outros laboratórios, inicialmente no campo da Fisiologia do Exercício e, em expansões posteriores, em áreas relacionadas. O módulo incremental existente deverá continuar funcional e ser preservado durante esse processo.

## Ideias planejadas

### 1. Módulo de teste de uma repetição máxima (1RM)

Desenvolver futuramente um módulo educacional de teste de uma repetição máxima (1RM), seguindo filosofia didática semelhante à do teste incremental atual.

Os protocolos, equações, parâmetros, critérios, regras de simulação e estratégias pedagógicas desse módulo ainda não estão definidos por este roadmap e deverão ser estabelecidos antes de qualquer implementação.

### 2. Novos módulos de Fisiologia do Exercício

Permitir que a plataforma receba futuramente outros laboratórios relacionados à Fisiologia do Exercício.

Este item registra somente a possibilidade de expansão. Não determina quais laboratórios serão criados nem define seus conteúdos científicos ou pedagógicos.

### 3. Expansão para outras áreas

Considerar, em uma etapa futura, laboratórios educacionais relacionados a:

- Biomecânica.
- Atividade Física para Populações Especiais.

A seleção de temas, públicos, modelos e abordagens dependerá de decisões posteriores expressamente documentadas.

### 4. Evolução para uma arquitetura modular

Evoluir a arquitetura atual, hoje concentrada em `app.py`, para uma estrutura modular quando a quantidade de módulos ou a complexidade da plataforma tornar essa mudança necessária.

Este roadmap não define ainda a arquitetura futura, a divisão de componentes ou uma estratégia de migração.

### 5. Preservação do módulo de teste incremental

Preservar o módulo atual de teste incremental durante futuras expansões da plataforma, mantendo suas funcionalidades e sua compatibilidade com os novos módulos.

Mudanças nas equações, parâmetros fisiológicos, critérios de LT1/LT2, regras de simulação ou demais comportamentos existentes continuarão dependendo de instrução explícita.

### 6. Testes automatizados

Criar futuramente testes automatizados para proteger:

- Cálculos fisiológicos existentes.
- Critérios e regras de simulação documentados.
- Fluxos e funcionalidades atuais do aplicativo.
- Compatibilidade do módulo incremental durante futuras alterações.

O escopo, as ferramentas e os casos de teste ainda não estão definidos neste roadmap.

### 7. Documentação científica progressiva

Melhorar progressivamente a documentação científica das equações, dos modelos e das simplificações utilizadas nos laboratórios.

Essa documentação deverá manter claramente diferenciados os conceitos baseados em evidência e as escolhas adotadas exclusivamente para fins didáticos. Referências científicas deverão ser reais e verificáveis; nenhuma referência ou justificativa científica deverá ser inventada.

## Condições para trabalhos futuros

As ideias deste roadmap deverão respeitar permanentemente os seguintes princípios:

- Não interpretar o roadmap como autorização automática para implementar qualquer item.
- Analisar o funcionamento atual antes de alterar funcionalidades existentes.
- Preservar o módulo incremental e suas funcionalidades durante expansões.
- Manter compatibilidade entre funcionalidades existentes e novos módulos.
- Não inventar decisões científicas, matemáticas ou pedagógicas.
- Solicitar orientação quando uma implementação depender de decisão ainda não documentada.
- Manter explícita a distinção entre evidência fisiológica e simplificação didática.
