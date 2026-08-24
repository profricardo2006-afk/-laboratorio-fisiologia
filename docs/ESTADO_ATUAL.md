# Estado atual do Laboratório Virtual de Fisiologia do Exercício

Este documento descreve o aplicativo conforme implementado atualmente em `app.py`. Seu objetivo é registrar o comportamento existente, sem propor alterações, correções ou ampliações.

## Objetivo geral

O aplicativo é um simulador educacional de teste incremental em cicloergômetro. Ele permite configurar um protocolo, aplicá-lo simultaneamente a dois perfis fisiológicos predefinidos e observar respostas simuladas de potência relativa, frequência cardíaca, consumo de oxigênio e lactato.

O laboratório enfatiza a comparação entre valores absolutos e relativos, a interpretação de curvas de lactato, a identificação didática de LT1 e LT2 e a relação entre capacidade individual e resposta a uma mesma carga externa.

O próprio aplicativo informa que seus resultados, limiares, zonas e critérios de interrupção são estimativas didáticas e não devem ser usados para diagnóstico ou prescrição individual.

## Público e finalidade educacional

O laboratório foi desenvolvido para uso educacional universitário, com atividades voltadas à aprendizagem de fisiologia do exercício. A interface inclui recursos para exploração por alunos, exposição adicional de parâmetros no modo professor, previsões antes do teste, interpretação dos resultados, correção automática de questões objetivas e elaboração de conclusões abertas.

Não se trata de um sistema clínico. O aplicativo não recebe medições reais, não substitui avaliação laboratorial e não produz diagnóstico ou prescrição de exercício.

## Modos de utilização

### Modo Aluno

No modo `🎓 Aluno`:

- São mostrados sexo, idade, massa e estatura dos participantes selecionados.
- VO2máx, FCmáx, potência máxima e limite didático de lactato permanecem inicialmente ocultos na apresentação dos perfis.
- Antes da execução, o aluno informa previsões de potência para LT1 e LT2 dos dois participantes.
- Após o teste, os limiares e as zonas permanecem ocultos até que o aluno use o botão para revelar LT1, LT2 e zonas na aba Lactato.
- Depois da revelação, a aba Conclusões compara as previsões registradas com os limiares encontrados, quando estes foram identificados.
- O questionário objetivo pode ser respondido e corrigido, mas o gabarito explícito não é exibido no expander reservado ao professor.

### Modo Professor

No modo `👨‍🏫 Professor`:

- Além dos dados demográficos, são mostrados VO2máx, FCmáx, potência máxima e limite didático de lactato dos participantes.
- Os resultados são revelados assim que o protocolo é executado.
- LT1, LT2 e as zonas ficam disponíveis sem a etapa de revelação usada no modo aluno.
- Após a correção do questionário, um expander permite visualizar o gabarito das cinco questões.

## Perfis fisiológicos disponíveis

Há três perfis fixos definidos diretamente no código:

| Perfil | Sexo | Idade | Estatura | Massa | VO2máx | FC repouso | FC máxima | Potência máxima | Limiar interno do modelo | Limite didático de lactato |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sedentário | Masculino | 35 anos | 178 cm | 84 kg | 32 ml/kg/min | 75 bpm | 185 bpm | 230 W | 0,60 da Pmáx | 9,0 mmol/L |
| Fisicamente ativo | Feminino | 29 anos | 165 cm | 62 kg | 44 ml/kg/min | 65 bpm | 191 bpm | 300 W | 0,70 da Pmáx | 11,0 mmol/L |
| Treinado em endurance | Masculino | 27 anos | 181 cm | 72 kg | 58 ml/kg/min | 52 bpm | 193 bpm | 380 W | 0,80 da Pmáx | 12,0 mmol/L |

O participante 2 é escolhido entre os perfis restantes, portanto os dois participantes não podem usar simultaneamente o mesmo perfil.

O campo denominado `limiar_lactato` nos perfis é usado internamente como uma fração da potência máxima para determinar o comportamento da equação de lactato. Ele é distinto dos pontos LT1 e LT2 posteriormente identificados pelos cortes de 2,0 e 4,0 mmol/L.

## Protocolos de teste

O aplicativo oferece cinco opções:

- Manual.
- Incremental +25 W / 3 min.
- Incremental +50 W / 3 min.
- Incremental +25 W / 2 min.
- Incremental +50 W / 2 min.

Todos os protocolos possuem seis posições de etapa.

Nos protocolos incrementais, o usuário define uma potência inicial entre 0 e 300 W, em passos de 10 W. As seis potências são calculadas adicionando o incremento selecionado a cada etapa, e todas recebem a duração de dois ou três minutos correspondente ao protocolo.

No protocolo manual, a potência de cada etapa pode variar de 0 a 500 W, em passos de 10 W, e a duração pode variar de 0 a 30 minutos, em passos de um minuto. Etapas com duração igual ou inferior a zero são ignoradas pela simulação. A execução exige pelo menos uma etapa com duração maior que zero.

Ao executar o teste, o código copia o protocolo, os participantes, os nomes e as previsões para o estado da sessão. Esses dados ficam congelados como a configuração do teste executado, mesmo que os controles visíveis sejam posteriormente alterados. Uma nova execução substitui os resultados anteriores e reinicia o estado do questionário.

## Variáveis simuladas

Para cada minuto efetivamente executado, o aplicativo registra:

- Tempo acumulado, em minutos.
- Número da etapa.
- Minuto dentro da etapa.
- Potência, em watts.
- Intensidade relativa, em percentual da potência máxima.
- Frequência cardíaca estimada, em bpm.
- Frequência cardíaca relativa, em percentual da FC máxima.
- VO2 estimado, em ml/kg/min.
- Lactato, em mmol/L.
- Indicação booleana de que o limite didático de lactato foi atingido.

Também são calculados para cada participante:

- Carga didática acumulada.
- Estado de conclusão ou interrupção do teste.
- Motivo e ponto da interrupção.
- LT1 e LT2, quando atingidos no protocolo.

## Funcionamento atual da simulação

A simulação é determinística e processa cada participante separadamente, minuto a minuto.

### Intensidade relativa

A fração de intensidade é calculada como:

`potência da etapa / potência máxima do perfil`

A intensidade percentual corresponde a essa fração multiplicada por 100. O código não limita essa razão a 100%, portanto protocolos podem representar intensidades acima da potência máxima do perfil.

### VO2

O VO2 parte de um valor de repouso fixo de 3,5 ml/kg/min e cresce linearmente com a fração de intensidade até o VO2máx do perfil:

`VO2 = 3,5 + fração de intensidade × (VO2máx - 3,5)`

O resultado é limitado ao intervalo entre 3,5 e o VO2máx individual.

### Frequência cardíaca

A frequência cardíaca é estimada linearmente entre a FC de repouso e a FC máxima:

`FC = FC de repouso + fração de intensidade × (FC máxima - FC de repouso)`

O resultado é limitado ao intervalo entre a FC de repouso e a FC máxima. Dentro de uma mesma etapa, a FC calculada permanece constante em todos os minutos.

### Lactato

O lactato começa em 1,0 mmol/L e é atualizado a cada minuto.

Quando a fração de intensidade é menor ou igual ao `limiar_lactato` interno do perfil:

- O lactato-alvo é `1,0 + 1,2 × (fração de intensidade / limiar interno)`.
- A aproximação ao alvo usa a velocidade `1 - exp(-1/5)` por minuto.

Quando a intensidade ultrapassa esse limiar interno:

- O excesso relativo acima do limiar é normalizado pelo intervalo entre o limiar e 1,0.
- O lactato-alvo é `2,2 + 4,5 × excesso²`.
- A aproximação ao alvo usa a velocidade `1 - exp(-1/3)` por minuto.
- Soma-se ainda `excesso × 0,12` a cada minuto.

Após a atualização, o lactato é limitado a um mínimo de 0,5 mmol/L e ao máximo didático individual de 9, 11 ou 12 mmol/L.

### Carga didática

A carga é a soma da intensidade relativa percentual em cada minuto realmente executado. Como o acúmulo é interrompido junto com o teste, participantes que param antes podem terminar com tempos e cargas diferentes, mesmo sob o mesmo protocolo programado. A interface apresenta essa soma em unidades didáticas (`un.`).

## Critérios atuais de LT1 e LT2

Os limiares são identificados após a simulação por critérios fixos:

- LT1: primeira linha temporal em que o lactato é maior ou igual a 2,0 mmol/L.
- LT2: primeira linha temporal em que o lactato é maior ou igual a 4,0 mmol/L.

Quando o protocolo não produz um ponto que alcance determinado corte, o limiar correspondente é apresentado como não identificado.

O aplicativo classifica expressamente esses critérios como simplificados e didáticos. Não há interpolação entre pontos, análise de deflexão, D-max, linha de base individual, estado estável máximo de lactato ou outro método laboratorial de determinação de limiar.

## Critérios de interrupção

O teste de cada participante é interrompido automaticamente no primeiro minuto em que o lactato calculado atinge o limite didático definido no perfil:

- Sedentário: 9,0 mmol/L.
- Fisicamente ativo: 11,0 mmol/L.
- Treinado em endurance: 12,0 mmol/L.

O minuto que atinge o limite ainda é registrado. Em seguida, os demais minutos da etapa e todas as etapas posteriores deixam de ser executados para aquele participante.

O aplicativo registra etapa, potência, tempo acumulado, minuto da etapa, lactato e limite associados à interrupção. A interface e o PDF declaram que esses valores são critérios educacionais e não máximos fisiológicos universais.

Não existem outros critérios de interrupção, como exaustão voluntária, sintomas, pressão arterial, percepção de esforço, cadência, alterações eletrocardiográficas ou alcance da FC máxima.

## Estrutura das seis abas

### 1. Teste

Contém:

- Seleção do protocolo.
- Configuração da potência inicial ou das seis etapas manuais.
- Seleção de dois perfis diferentes.
- Exibição dos dados dos participantes conforme o modo Aluno ou Professor.
- Registro das previsões de LT1 e LT2 no modo Aluno.
- Botão de execução e validação de que existe ao menos uma etapa com duração positiva.

### 2. Lactato

Após a execução, apresenta:

- Lactato final e carga acumulada dos dois participantes.
- Gráfico comparativo de lactato ao longo do tempo.
- Gráfico comparativo de lactato por variável de intensidade.
- Estado de conclusão ou interrupção de cada participante.
- LT1 e LT2 com potência, percentual da potência máxima e FC, quando revelados.
- Botão de revelação no modo Aluno.

### 3. Zonas

Apresenta um gráfico separado para cada participante quando LT1 e LT2 foram identificados. O eixo horizontal pode ser potência, `%Pmáx`, FC ou `%FCmáx`.

No modo Aluno, a aba permanece bloqueada até a revelação dos resultados. Se algum limiar não foi encontrado, o aplicativo informa que não foi possível estabelecer todas as zonas para o participante.

### 4. Comparação

Apresenta:

- Tabela geral com participante, lactato final, carga, interrupção e tempo executado.
- Tabela por etapa com potência e, para cada participante, `%Pmáx`, FC, `%FCmáx` e lactato ao final da etapa.
- Indicação de interrupção nas etapas sem dados para um participante.

### 5. Conclusões

Reúne:

- Comparação entre previsões e resultados no modo Aluno após a revelação.
- Questionário objetivo de cinco itens.
- Correção, pontuação e feedback.
- Gabarito explícito no modo Professor.
- Quatro questões abertas.
- Geração e download do laudo PDF.

### 6. Referências

Expõe as decisões didáticas do simulador, ressalvas metodológicas e referências sobre:

- Lactato sanguíneo e sua interpretação.
- Conceitos de limiar de lactato.
- Influência das características do teste incremental.
- Intensidade e zonas de treinamento.

Os links são apresentados na interface; o aplicativo não consulta APIs ou baixa os artigos para executar a simulação.

## Gráficos existentes

Os gráficos são construídos com Plotly.

### Lactato × tempo

Compara os dois participantes em linhas com marcadores. O eixo horizontal mostra o tempo acumulado e o eixo vertical mostra lactato de 0 a 15 mmol/L. O hover inclui participante, tempo, lactato, etapa, potência e intensidade relativa.

### Lactato × variável de intensidade

Compara os dois participantes usando o último minuto de cada combinação de etapa e potência. O usuário pode escolher:

- Potência em W.
- Intensidade em `%Pmáx`.
- FC em bpm.
- `%FCmáx`.

O hover apresenta, simultaneamente, potência, `%Pmáx`, FC, `%FCmáx`, etapa e lactato. Os valores absolutos e relativos são mostrados como perspectivas alternativas da mesma simulação.

### Gráficos de zonas

Há um gráfico individual por participante. A curva de lactato é sobreposta a cinco faixas coloridas:

- Z1: de zero até o menor valor entre 60% da capacidade máxima na escala selecionada e LT1.
- Z2: desse limite inicial até LT1.
- Z3: de LT1 até LT2.
- Z4: de LT2 até a capacidade máxima do perfil.
- Z5: da capacidade máxima até 112% desse valor.

Linhas verticais marcam LT1, LT2 e Pmáx ou FCmáx. Para eixos de FC, a conversão usa a mesma relação linear do modelo. O próprio aplicativo informa que essa representação não constitui um sistema universal de zonas.

## Sistema de comparação

Os dois participantes executam o mesmo protocolo programado, mas cada carga externa é convertida em intensidade relativa usando a potência máxima individual. Isso produz valores diferentes de `%Pmáx`, FC, `%FCmáx`, VO2 e lactato.

A comparação ocorre por meio dos dois gráficos conjuntos, dos gráficos individuais de zonas, das métricas de lactato e carga e das tabelas geral e por etapa. Quando um participante é interrompido antes do outro, os resultados refletem apenas os minutos efetivamente executados.

## Atividades didáticas

O fluxo didático inclui:

- Escolha de perfis com capacidades distintas.
- Construção ou seleção de um protocolo incremental.
- Previsão de LT1 e LT2 antes do teste no modo Aluno.
- Observação de curvas em escalas absolutas e relativas.
- Revelação controlada dos limiares e zonas.
- Comparação das previsões com os resultados.
- Questionário objetivo com correção automática.
- Questões abertas para síntese do experimento.
- Emissão de um laudo didático.

As quatro questões abertas solicitam explicações sobre diferenças entre curvas, adequação do protocolo para identificar limiares, potência absoluta versus intensidade relativa e a principal conclusão fisiológica do experimento. Elas não recebem correção automática.

## Questionário e sistema de correção

O questionário tem cinco questões:

1. Participante que atingiu LT1 em menor potência.
2. Participante com maior carga didática acumulada.
3. Potência de LT2 do participante 1.
4. Participante ou participantes cujo teste foi interrompido.
5. Princípio de que a mesma potência absoluta pode representar intensidades relativas diferentes.

O gabarito é gerado dinamicamente a partir do teste executado. Empates, limiares não identificados e ausência ou ocorrência de interrupções são considerados nas alternativas e nas respostas corretas.

O formulário exige resposta para os cinco itens. Cada acerto vale igualmente para a contagem, e o percentual é calculado como `acertos / 5 × 100`.

Após a correção:

- 100% produz uma mensagem de desempenho excelente.
- Resultado a partir de 60% e abaixo de 100% produz uma mensagem de boa interpretação com recomendação interna de revisão.
- Resultado abaixo de 60% produz uma mensagem para revisar conceitos nas abas de resultados.
- Cada questão recebe indicação de acerto ou uma orientação sobre qual aspecto dos resultados revisar.
- No modo Professor, o gabarito completo pode ser aberto.

As respostas e o resultado ficam no estado da sessão e são reiniciados quando um novo teste é executado.

## Geração do PDF

O laudo é gerado em memória com ReportLab, em página A4, e disponibilizado por um botão de download. Não é gravado automaticamente no sistema de arquivos.

O PDF contém:

1. Aviso de que se trata de simulação educacional.
2. Tabela dos participantes com dados demográficos e fisiológicos.
3. Tabela das etapas programadas com duração positiva.
4. Resultados simulados: lactato final, carga, tempo, LT1 e LT2.
5. Status e detalhes de interrupção.
6. Pontuação do questionário, caso ele tenha sido corrigido.
7. Respostas às quatro questões abertas ou indicação de que não foram respondidas.
8. Nota metodológica sobre os critérios fixos de limiar e o caráter didático dos modelos.

Para compatibilidade com as fontes padrão do ReportLab, alguns símbolos Unicode são convertidos para representações simples no texto do PDF. O nome do arquivo combina os nomes dos dois perfis comparados.

## Dependências

O código importa diretamente:

- `streamlit==1.61.1`: interface, estado da sessão, formulários, tabelas, métricas, gráficos e download.
- `pandas==3.0.5`: armazenamento tabular, filtragem, agrupamento e apresentação dos dados simulados.
- `plotly==6.9.0`: gráficos interativos.
- `reportlab==5.0.0`: construção do laudo PDF.

Também utiliza módulos da biblioteca padrão do Python:

- `math`.
- `copy`.
- `io.BytesIO`.

Essas quatro dependências externas estão registradas em `requirements.txt`. O ambiente virtual atualmente presente foi identificado como Python 3.14.7 e contém também dependências transitivas instaladas pelas bibliotecas principais.

## Limitações conhecidas do estado atual

- Todos os dados fisiológicos são simulados; não há entrada de medições reais.
- Existem somente três perfis fixos, definidos no código.
- Não há personalização livre de idade, sexo, massa, capacidade aeróbia, FC ou potência máxima.
- O protocolo possui no máximo seis etapas configuráveis.
- O estado é mantido apenas na sessão do Streamlit; não há banco de dados, autenticação ou persistência de experimentos.
- Não há aleatoriedade nem variabilidade biológica entre execuções com os mesmos parâmetros.
- Não há modelagem de erro de medida, atraso de coleta, amostragem sanguínea, cadência ou eficiência mecânica.
- VO2 e FC seguem relações lineares limitadas aos máximos predefinidos.
- A FC não apresenta cinética minuto a minuto dentro da etapa.
- A intensidade relativa pode ultrapassar 100%, enquanto VO2 e FC permanecem limitados aos máximos do perfil.
- LT1 e LT2 dependem dos primeiros pontos discretos que cruzam 2 e 4 mmol/L e podem não ser identificados pelo protocolo.
- Não há interpolação dos limiares entre minutos ou etapas.
- A carga acumulada é uma unidade didática baseada na soma de percentuais de intensidade por minuto, não uma medida clínica ou uma métrica universal de carga de treinamento.
- Os limites de interrupção são exclusivamente concentrações didáticas de lactato; outros critérios de segurança ou exaustão não são modelados.
- As zonas só são desenhadas quando LT1 e LT2 foram encontrados.
- As respostas abertas não possuem avaliação automática.
- O PDF não incorpora os gráficos e não constitui documento clínico.
- A aplicação é monolítica: configuração, modelo, gráficos, questionário, PDF e interface estão no mesmo `app.py`.
- A `.venv` existente foi originalmente criada em outro caminho, e o script executável do Streamlit contém o caminho anterior em seu shebang.

## Simplificações fisiológicas identificáveis no código

O estado atual adota explicitamente as seguintes simplificações didáticas:

- Três perfis representam categorias amplas de condição física por conjuntos fixos de parâmetros.
- A intensidade relativa é derivada somente da razão entre potência externa e potência máxima.
- VO2 varia linearmente entre 3,5 ml/kg/min e o VO2máx em função dessa razão.
- FC varia linearmente entre repouso e máxima em função da mesma razão.
- A resposta do lactato é produzida por uma equação interna com alvos e velocidades de ajuste fixos, dividida em comportamento abaixo e acima de um limiar fracionário predefinido.
- Os limiares internos de 60%, 70% e 80% da potência máxima controlam a equação do lactato, mas não são diretamente os LT1 e LT2 mostrados ao usuário.
- LT1 é definido pelo primeiro valor igual ou superior a 2 mmol/L e LT2 pelo primeiro valor igual ou superior a 4 mmol/L.
- Os limites de 9, 11 e 12 mmol/L interrompem o teste por decisão didática e não representam máximos fisiológicos individuais ou universais.
- A resposta é calculada em passos inteiros de um minuto.
- Potência e duração determinam integralmente a resposta; fatores como alimentação, temperatura, hidratação, fadiga prévia, sexo além do rótulo do perfil, genética, treinamento recente, técnica de coleta e variabilidade analítica não entram nas equações.
- As zonas Z1 a Z5 são construídas a partir de 60% da capacidade, LT1, LT2 e Pmáx ou FCmáx, e não representam um sistema universal de prescrição.
- A conversão das zonas de potência para FC usa a relação linear do próprio simulador, não uma relação fisiológica individual medida.
- O valor de carga é uma soma didática de intensidade relativa por minuto.

O aplicativo diferencia essas escolhas de afirmações fisiológicas universais por meio de avisos na interface, na aba Referências, no rodapé e no laudo PDF.
