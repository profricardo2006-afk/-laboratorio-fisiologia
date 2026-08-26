import streamlit as st
import pandas as pd
import math
import plotly.graph_objects as go
import copy
import base64
from io import BytesIO
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)


# ============================================================
# CONFIGURAÇÃO
# ============================================================

st.set_page_config(
    page_title="Laboratório Virtual de Fisiologia",
    page_icon="🧪",
    layout="wide"
)

BASE_DIR = Path(__file__).resolve().parent
ARQUIVO_ESTILOS = BASE_DIR / "assets" / "styles.css"
ARQUIVO_CABECALHO = BASE_DIR / "assets" / "ieplhero.webp"

st.markdown(
    f"<style>{ARQUIVO_ESTILOS.read_text(encoding='utf-8')}</style>",
    unsafe_allow_html=True
)


def renderizar_cabecalho():
    imagem_base64 = base64.b64encode(
        ARQUIVO_CABECALHO.read_bytes()
    ).decode("ascii")

    st.markdown(
        f"""
        <section
            class="physio-hero"
            style="background-image: url('data:image/webp;base64,{imagem_base64}');"
        >
            <div class="physio-brand">
                <div class="physio-logo">🧪</div>
                <div>
                    <h1>PhysioLab Arena</h1>
                    <p>
                        Laboratório Virtual de Fisiologia do Exercício<br>
                        Simulação educacional de teste incremental em cicloergômetro
                    </p>
                </div>
            </div>
            <div class="physio-hero-badge">MISSÃO 01 · TESTE INCREMENTAL</div>
        </section>
        """,
        unsafe_allow_html=True
    )


def renderizar_titulo_secao(kicker, titulo, descricao):
    st.markdown(
        f"""
        <div class="physio-section-heading">
            <div class="physio-kicker">{kicker}</div>
            <h2>{titulo}</h2>
            <p>{descricao}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def renderizar_participante(nome, participante, slot, professor=False):
    classe = "p1" if slot == "P1" else "p2"
    icone = {
        "Sedentário": "🧍",
        "Fisicamente ativo": "🚴",
        "Treinado em endurance": "🏃"
    }[nome]

    dados_avancados = ""

    if professor:
        dados_avancados = (
            f"<br><strong>VO₂máx:</strong> "
            f"{participante['vo2max']} ml/kg/min"
            f"<br><strong>FCmáx:</strong> "
            f"{participante['fc_max']} bpm"
            f"<br><strong>Pmáx:</strong> "
            f"{participante['potencia_max']} W"
            f"<br><strong>Limite didático:</strong> "
            f"{participante['lactato_limite']:.1f} mmol/L"
        )

    st.markdown(
        (
            f'<div class="physio-player-card {classe}">'
            f'<div class="physio-player-top">'
            f'<span class="physio-player-icon">{icone}</span>'
            f'<span class="physio-player-slot">{slot}</span>'
            f'</div>'
            f'<h3>{nome}</h3>'
            f'<div class="physio-player-data">'
            f'<strong>Sexo:</strong> {participante["sexo"]}<br>'
            f'<strong>Idade:</strong> {participante["idade"]} anos<br>'
            f'<strong>Massa:</strong> {participante["massa"]} kg<br>'
            f'<strong>Estatura:</strong> {participante["estatura"]} cm'
            f'{dados_avancados}'
            f'</div>'
            f'</div>'
        ),
        unsafe_allow_html=True
    )


def renderizar_metrica_comparativa(
    icone,
    titulo,
    nome1,
    valor1,
    nome2,
    valor2,
    diferenca,
    unidade
):
    return (
        f'<div class="physio-metric">'
        f'<div class="physio-metric-title">'
        f'<span>{icone} {titulo}</span>'
        f'<small>Diferença = P1 − P2</small>'
        f'</div>'
        f'<div class="physio-triplet">'
        f'<div class="physio-reading p1">'
        f'<span>P1 · {nome1}</span>'
        f'<strong>{valor1}</strong>'
        f'<em>{unidade}</em>'
        f'</div>'
        f'<div class="physio-reading p2">'
        f'<span>P2 · {nome2}</span>'
        f'<strong>{valor2}</strong>'
        f'<em>{unidade}</em>'
        f'</div>'
        f'<div class="physio-reading diff">'
        f'<span>Diferença</span>'
        f'<strong>{diferenca}</strong>'
        f'<em>{unidade}</em>'
        f'</div>'
        f'</div>'
        f'</div>'
    )


def formatar_numero(valor, casas=1, sinal=False):
    formato = f"{{:{'+' if sinal else ''}.{casas}f}}"
    return formato.format(valor).replace(".", ",")


def formatar_valor_eixo(valor, eixo):
    casas = 0 if eixo in ["Potência (W)", "FC (bpm)"] else 1
    unidade = {
        "Potência (W)": "W",
        "%Pmáx": "% Pmáx",
        "FC (bpm)": "bpm",
        "%FCmáx": "% FCmáx"
    }[eixo]
    return formatar_numero(float(valor), casas), unidade


def renderizar_legenda_zonas():
    zonas = [
        ("Z1", "Base", "Até a referência de 60%"),
        ("Z2", "Transição", "Da referência de 60% ao LT1"),
        ("Z3", "Entre limiares", "Do LT1 ao LT2"),
        ("Z4", "Alta intensidade", "Do LT2 ao máximo"),
        ("Z5", "Extensão", "Acima do máximo até 112%")
    ]
    itens = "".join(
        f'<div class="physio-zone-card z{indice}">'
        f'<span>{codigo}</span><strong>{titulo}</strong><small>{descricao}</small>'
        f'</div>'
        for indice, (codigo, titulo, descricao) in enumerate(zonas, start=1)
    )
    st.markdown(
        f'<div class="physio-zone-legend">{itens}</div>',
        unsafe_allow_html=True
    )


def renderizar_resumo_zonas(nome, slot, participante, lt1, lt2, eixo):
    cfg = obter_configuracao_eixo(
        eixo,
        pd.DataFrame(),
        participante,
        lt1,
        lt2
    )
    lt1_valor, unidade = formatar_valor_eixo(cfg["lt1_x"], eixo)
    lt2_valor, _ = formatar_valor_eixo(cfg["lt2_x"], eixo)
    maximo_valor, _ = formatar_valor_eixo(cfg["maximo"], eixo)
    classe = "p1" if slot == "P1" else "p2"
    st.markdown(
        (
            f'<div class="physio-zone-summary {classe}">'
            f'<div class="physio-zone-person">'
            f'<span>{slot}</span><strong>{nome}</strong>'
            f'</div>'
            f'<div class="physio-zone-thresholds">'
            f'<div><small>LT1</small><strong>{lt1_valor}</strong><em>{unidade}</em></div>'
            f'<div><small>LT2</small><strong>{lt2_valor}</strong><em>{unidade}</em></div>'
            f'<div><small>Máximo</small><strong>{maximo_valor}</strong><em>{unidade}</em></div>'
            f'</div>'
            f'</div>'
        ),
        unsafe_allow_html=True
    )


def aplicar_tema_grafico(figura):
    figura.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#0A1828",
        font=dict(
            color="#DCEAF7",
            family="Inter, Arial, sans-serif"
        ),
        colorway=["#25E2FF", "#A78BFA"],
        hoverlabel=dict(
            bgcolor="#102337",
            bordercolor="#35536D",
            font_color="#EEF7FF"
        ),
        margin=dict(l=48, r=28, t=58, b=48)
    )

    figura.update_xaxes(
        gridcolor="#243C52",
        linecolor="#355068",
        zerolinecolor="#355068"
    )

    figura.update_yaxes(
        gridcolor="#243C52",
        linecolor="#355068",
        zerolinecolor="#355068"
    )

    return figura


# ============================================================
# ESTADO DA SESSÃO
# ============================================================

defaults = {
    "teste_executado": False,
    "revelar_resultados": False,
    "etapas_executadas": None,
    "participante1_executado": None,
    "participante2_executado": None,
    "nome1_executado": None,
    "nome2_executado": None,
    "previsoes_executadas": {},
    "quiz_corrigido": False,
    "quiz_respostas": {},
    "quiz_resultado": {},
}

for chave, valor in defaults.items():
    if chave not in st.session_state:
        st.session_state[chave] = valor


# ============================================================
# PERFIS DIDÁTICOS
# ============================================================
# IMPORTANTE:
# "lactato_limite" é um LIMITE DIDÁTICO DE INTERRUPÇÃO
# do teste incremental neste simulador.
# Não representa um máximo fisiológico absoluto.

perfis = {

    "Sedentário": {
        "sexo": "Masculino",
        "idade": 35,
        "estatura": 178,
        "massa": 84,
        "vo2max": 32,
        "fc_repouso": 75,
        "fc_max": 185,
        "potencia_max": 230,
        "limiar_lactato": 0.60,
        "lactato_limite": 9.0
    },

    "Fisicamente ativo": {
        "sexo": "Feminino",
        "idade": 29,
        "estatura": 165,
        "massa": 62,
        "vo2max": 44,
        "fc_repouso": 65,
        "fc_max": 191,
        "potencia_max": 300,
        "limiar_lactato": 0.70,
        "lactato_limite": 11.0
    },

    "Treinado em endurance": {
        "sexo": "Masculino",
        "idade": 27,
        "estatura": 181,
        "massa": 72,
        "vo2max": 58,
        "fc_repouso": 52,
        "fc_max": 193,
        "potencia_max": 380,
        "limiar_lactato": 0.80,
        "lactato_limite": 12.0
    }
}


# ============================================================
# SIMULAÇÃO
# ============================================================

def simular_participante(participante, etapas):

    tempo_total = 0
    lactato_atual = 1.0
    carga_total = 0
    dados = []

    teste_interrompido = False
    motivo_interrupcao = None

    for etapa in etapas:

        if teste_interrompido:
            break

        potencia = etapa["potencia"]
        duracao = etapa["duracao"]

        if duracao <= 0:
            continue

        fracao_intensidade = (
            potencia / participante["potencia_max"]
        )

        intensidade_relativa = (
            fracao_intensidade * 100
        )

        # VO2
        vo2_repouso = 3.5

        vo2_estimado = (
            vo2_repouso
            + fracao_intensidade
            * (
                participante["vo2max"]
                - vo2_repouso
            )
        )

        vo2_estimado = max(
            vo2_repouso,
            min(
                vo2_estimado,
                participante["vo2max"]
            )
        )

        # FC
        fc_estimada = (
            participante["fc_repouso"]
            + fracao_intensidade
            * (
                participante["fc_max"]
                - participante["fc_repouso"]
            )
        )

        fc_estimada = max(
            participante["fc_repouso"],
            min(
                fc_estimada,
                participante["fc_max"]
            )
        )

        # LACTATO
        limiar = participante["limiar_lactato"]
        limite_lactato = participante["lactato_limite"]

        for minuto_da_etapa in range(1, int(duracao) + 1):

            tempo_total += 1

            # A carga é acumulada somente nos minutos realmente executados.
            carga_total += intensidade_relativa

            if fracao_intensidade <= limiar:

                lactato_alvo = (
                    1.0
                    + 1.2
                    * (
                        fracao_intensidade
                        / limiar
                    )
                )

                velocidade_ajuste = (
                    1 - math.exp(-1 / 5)
                )

                lactato_atual += (
                    lactato_alvo
                    - lactato_atual
                ) * velocidade_ajuste

            else:

                excesso_limiar = (
                    fracao_intensidade
                    - limiar
                ) / (
                    1 - limiar
                )

                lactato_alvo = (
                    2.2
                    + 4.5
                    * (
                        excesso_limiar ** 2
                    )
                )

                velocidade_ajuste = (
                    1 - math.exp(-1 / 3)
                )

                lactato_atual += (
                    lactato_alvo
                    - lactato_atual
                ) * velocidade_ajuste

                lactato_atual += (
                    excesso_limiar * 0.12
                )

            # O valor nunca ultrapassa o limite didático individual.
            lactato_atual = max(
                0.5,
                min(
                    lactato_atual,
                    limite_lactato
                )
            )

            atingiu_limite = (
                lactato_atual >= limite_lactato
            )

            dados.append(
                {
                    "Tempo (min)": tempo_total,
                    "Etapa": etapa["etapa"],
                    "Minuto da etapa": minuto_da_etapa,
                    "Potência (W)": potencia,
                    "Intensidade (%)":
                        intensidade_relativa,
                    "FC (bpm)":
                        fc_estimada,
                    "%FCmáx":
                        (fc_estimada / participante["fc_max"]) * 100,
                    "VO₂ (ml/kg/min)":
                        vo2_estimado,
                    "Lactato (mmol/L)":
                        lactato_atual,
                    "Limite atingido":
                        atingiu_limite
                }
            )

            if atingiu_limite:

                teste_interrompido = True

                motivo_interrupcao = {
                    "etapa": etapa["etapa"],
                    "potencia": potencia,
                    "tempo": tempo_total,
                    "minuto_etapa": minuto_da_etapa,
                    "lactato": lactato_atual,
                    "limite": limite_lactato
                }

                break

    colunas = [
        "Tempo (min)",
        "Etapa",
        "Minuto da etapa",
        "Potência (W)",
        "Intensidade (%)",
        "FC (bpm)",
        "%FCmáx",
        "VO₂ (ml/kg/min)",
        "Lactato (mmol/L)",
        "Limite atingido"
    ]

    return (
        pd.DataFrame(
            dados,
            columns=colunas
        ),
        carga_total,
        teste_interrompido,
        motivo_interrupcao
    )


# ============================================================
# LIMIARES DIDÁTICOS
# ============================================================

def identificar_limiares(dados):

    if dados.empty:
        return None, None

    pontos_lt1 = dados[
        dados["Lactato (mmol/L)"] >= 2.0
    ]

    pontos_lt2 = dados[
        dados["Lactato (mmol/L)"] >= 4.0
    ]

    lt1 = (
        pontos_lt1.iloc[0]
        if not pontos_lt1.empty
        else None
    )

    lt2 = (
        pontos_lt2.iloc[0]
        if not pontos_lt2.empty
        else None
    )

    return lt1, lt2


# ============================================================
# GRÁFICO LACTATO × TEMPO
# ============================================================

def criar_grafico_tempo(
    dados1,
    dados2,
    nome1,
    nome2
):

    figura = go.Figure()

    for dados, nome in [
        (dados1, nome1),
        (dados2, nome2)
    ]:

        if dados.empty:
            continue

        figura.add_trace(
            go.Scatter(
                x=dados["Tempo (min)"],
                y=dados["Lactato (mmol/L)"],
                mode="lines+markers",
                name=nome,
                customdata=dados[
                    [
                        "Etapa",
                        "Potência (W)",
                        "Intensidade (%)"
                    ]
                ],
                hovertemplate=(
                    "<b>" + nome + "</b><br>"
                    "Tempo: %{x} min<br>"
                    "Lactato: %{y:.1f} mmol/L<br>"
                    "Etapa: %{customdata[0]}<br>"
                    "Potência: %{customdata[1]:.0f} W<br>"
                    "Intensidade: %{customdata[2]:.1f}%"
                    "<extra></extra>"
                )
            )
        )

    tempos = []

    if not dados1.empty:
        tempos.append(
            dados1["Tempo (min)"].max()
        )

    if not dados2.empty:
        tempos.append(
            dados2["Tempo (min)"].max()
        )

    tempo_maximo = max(tempos) if tempos else 5

    figura.update_yaxes(
        title_text="Lactato (mmol/L)",
        range=[0, 15],
        tick0=0,
        dtick=1,
        fixedrange=True,
        showgrid=True
    )

    figura.update_xaxes(
        title_text="Tempo acumulado (min)",
        range=[
            0,
            max(
                tempo_maximo + 1,
                5
            )
        ],
        dtick=1,
        showgrid=True
    )

    figura.update_layout(
        height=520,
        legend=dict(
            orientation="h",
            y=1.02,
            x=0.5,
            xanchor="center"
        ),
        hovermode="x unified"
    )

    return aplicar_tema_grafico(figura)


# ============================================================
# CONFIGURAÇÃO DOS EIXOS DE INTENSIDADE
# ============================================================

def obter_configuracao_eixo(
    eixo,
    dados,
    participante,
    lt1=None,
    lt2=None
):

    if eixo == "Potência (W)":

        coluna = "Potência (W)"
        titulo = "Potência (W)"
        valor_maximo = float(
            participante["potencia_max"]
        )

        limite_z1 = (
            0.60
            * participante["potencia_max"]
        )

        lt1_x = (
            float(lt1["Potência (W)"])
            if lt1 is not None
            else None
        )

        lt2_x = (
            float(lt2["Potência (W)"])
            if lt2 is not None
            else None
        )

        sufixo = " W"

    elif eixo == "%Pmáx":

        coluna = "Intensidade (%)"
        titulo = "Intensidade relativa (%Pmáx)"
        valor_maximo = 100.0
        limite_z1 = 60.0

        lt1_x = (
            float(lt1["Intensidade (%)"])
            if lt1 is not None
            else None
        )

        lt2_x = (
            float(lt2["Intensidade (%)"])
            if lt2 is not None
            else None
        )

        sufixo = "%"

    elif eixo == "FC (bpm)":

        coluna = "FC (bpm)"
        titulo = "Frequência cardíaca (bpm)"
        valor_maximo = float(
            participante["fc_max"]
        )

        # Conversão coerente com o modelo didático de FC
        # utilizado neste simulador.
        limite_z1 = (
            participante["fc_repouso"]
            + 0.60
            * (
                participante["fc_max"]
                - participante["fc_repouso"]
            )
        )

        lt1_x = (
            float(lt1["FC (bpm)"])
            if lt1 is not None
            else None
        )

        lt2_x = (
            float(lt2["FC (bpm)"])
            if lt2 is not None
            else None
        )

        sufixo = " bpm"

    else:  # %FCmáx

        coluna = "%FCmáx"
        titulo = "Frequência cardíaca relativa (%FCmáx)"
        valor_maximo = 100.0

        fc_z1 = (
            participante["fc_repouso"]
            + 0.60
            * (
                participante["fc_max"]
                - participante["fc_repouso"]
            )
        )

        limite_z1 = (
            fc_z1
            / participante["fc_max"]
        ) * 100

        lt1_x = (
            float(lt1["%FCmáx"])
            if lt1 is not None
            else None
        )

        lt2_x = (
            float(lt2["%FCmáx"])
            if lt2 is not None
            else None
        )

        sufixo = "%"

    observado_max = (
        float(dados[coluna].max())
        if not dados.empty
        else valor_maximo
    )

    return {
        "coluna": coluna,
        "titulo": titulo,
        "maximo": valor_maximo,
        "limite_z1": limite_z1,
        "lt1_x": lt1_x,
        "lt2_x": lt2_x,
        "observado_max": observado_max,
        "sufixo": sufixo
    }


# ============================================================
# GRÁFICO COMPARATIVO — LACTATO × INTENSIDADE
# ============================================================

def criar_grafico_intensidade_comparado(
    dados1,
    dados2,
    participante1,
    participante2,
    nome1,
    nome2,
    eixo
):

    figura = go.Figure()

    configuracoes = [
        (
            dados1,
            participante1,
            nome1
        ),
        (
            dados2,
            participante2,
            nome2
        )
    ]

    for dados, participante, nome in configuracoes:

        cfg = obter_configuracao_eixo(
            eixo,
            dados,
            participante
        )

        curva = (
            dados
            .groupby(
                ["Etapa", "Potência (W)"],
                as_index=False
            )
            .last()
            .sort_values(cfg["coluna"])
        )

        figura.add_trace(
            go.Scatter(
                x=curva[cfg["coluna"]],
                y=curva["Lactato (mmol/L)"],
                mode="lines+markers",
                name=nome,
                marker=dict(size=9),
                customdata=curva[
                    [
                        "Potência (W)",
                        "Intensidade (%)",
                        "FC (bpm)",
                        "%FCmáx",
                        "Etapa"
                    ]
                ],
                hovertemplate=(
                    "<b>" + nome + "</b><br>"
                    + cfg["titulo"]
                    + ": %{x:.1f}"
                    + cfg["sufixo"]
                    + "<br>"
                    "Lactato: %{y:.1f} mmol/L<br>"
                    "Potência: %{customdata[0]:.0f} W<br>"
                    "%Pmáx: %{customdata[1]:.1f}%<br>"
                    "FC: %{customdata[2]:.0f} bpm<br>"
                    "%FCmáx: %{customdata[3]:.1f}%<br>"
                    "Etapa: %{customdata[4]:.0f}"
                    "<extra></extra>"
                )
            )
        )

    if eixo == "Potência (W)":

        eixo_maximo = max(
            participante1["potencia_max"],
            participante2["potencia_max"],
            dados1["Potência (W)"].max(),
            dados2["Potência (W)"].max()
        ) * 1.08

        eixo_minimo = 0

    elif eixo == "FC (bpm)":

        eixo_minimo = min(
            participante1["fc_repouso"],
            participante2["fc_repouso"]
        ) - 5

        eixo_maximo = max(
            participante1["fc_max"],
            participante2["fc_max"]
        ) + 5

    else:

        eixo_minimo = 0
        eixo_maximo = max(
            105,
            dados1[
                "Intensidade (%)"
                if eixo == "%Pmáx"
                else "%FCmáx"
            ].max() * 1.05,
            dados2[
                "Intensidade (%)"
                if eixo == "%Pmáx"
                else "%FCmáx"
            ].max() * 1.05
        )

    titulo_x = {
        "Potência (W)": "Potência (W)",
        "%Pmáx": "Intensidade relativa (%Pmáx)",
        "FC (bpm)": "Frequência cardíaca (bpm)",
        "%FCmáx": "Frequência cardíaca relativa (%FCmáx)"
    }[eixo]

    figura.update_xaxes(
        title_text=titulo_x,
        range=[
            eixo_minimo,
            eixo_maximo
        ],
        showgrid=True
    )

    figura.update_yaxes(
        title_text="Lactato (mmol/L)",
        range=[0, 15],
        tick0=0,
        dtick=1,
        fixedrange=True,
        showgrid=True
    )

    figura.update_layout(
        height=500,
        legend=dict(
            orientation="h",
            y=1.02,
            x=0.5,
            xanchor="center"
        ),
        hovermode="closest"
    )

    return aplicar_tema_grafico(figura)


# ============================================================
# GRÁFICO DE ZONAS — EIXO SELECIONÁVEL
# ============================================================

def criar_grafico_zonas(
    dados,
    participante,
    nome,
    lt1,
    lt2,
    eixo="Potência (W)"
):

    figura = go.Figure()

    cfg = obter_configuracao_eixo(
        eixo,
        dados,
        participante,
        lt1,
        lt2
    )

    curva = (
        dados
        .groupby(
            ["Etapa", "Potência (W)"],
            as_index=False
        )
        .last()
        .sort_values(cfg["coluna"])
    )

    lt1_x = cfg["lt1_x"]
    lt2_x = cfg["lt2_x"]
    valor_maximo = cfg["maximo"]

    limite_z1 = min(
        cfg["limite_z1"],
        lt1_x
    )

    # Z1
    figura.add_vrect(
        x0=0,
        x1=limite_z1,
        fillcolor="#34506A",
        opacity=0.28,
        line_width=0,
        annotation_text="Z1",
        annotation_position="top left"
    )

    # Z2
    figura.add_vrect(
        x0=limite_z1,
        x1=lt1_x,
        fillcolor="#25E2FF",
        opacity=0.16,
        line_width=0,
        annotation_text="Z2",
        annotation_position="top left"
    )

    # Z3
    figura.add_vrect(
        x0=lt1_x,
        x1=lt2_x,
        fillcolor="#51F2B1",
        opacity=0.16,
        line_width=0,
        annotation_text="Z3",
        annotation_position="top left"
    )

    # Z4
    figura.add_vrect(
        x0=lt2_x,
        x1=valor_maximo,
        fillcolor="#FFD166",
        opacity=0.17,
        line_width=0,
        annotation_text="Z4",
        annotation_position="top left"
    )

    # Z5
    figura.add_vrect(
        x0=valor_maximo,
        x1=valor_maximo * 1.12,
        fillcolor="#FF6482",
        opacity=0.18,
        line_width=0,
        annotation_text="Z5",
        annotation_position="top left"
    )

    figura.add_trace(
        go.Scatter(
            x=curva[cfg["coluna"]],
            y=curva["Lactato (mmol/L)"],
            mode="lines+markers",
            name=nome,
            line=dict(width=4, color="#EEF7FF"),
            marker=dict(
                size=9,
                color="#25E2FF",
                line=dict(width=2, color="#07111F")
            ),
            customdata=curva[
                [
                    "Potência (W)",
                    "Intensidade (%)",
                    "FC (bpm)",
                    "%FCmáx",
                    "Etapa"
                ]
            ],
            hovertemplate=(
                "<b>" + nome + "</b><br>"
                + cfg["titulo"]
                + ": %{x:.1f}"
                + cfg["sufixo"]
                + "<br>"
                "Lactato: %{y:.1f} mmol/L<br>"
                "Potência: %{customdata[0]:.0f} W<br>"
                "%Pmáx: %{customdata[1]:.1f}%<br>"
                "FC: %{customdata[2]:.0f} bpm<br>"
                "%FCmáx: %{customdata[3]:.1f}%<br>"
                "Etapa: %{customdata[4]:.0f}"
                "<extra></extra>"
            )
        )
    )

    figura.add_vline(
        x=lt1_x,
        line_dash="dash",
        line_color="#51F2B1",
        annotation_text="LT1"
    )

    figura.add_vline(
        x=lt2_x,
        line_dash="dash",
        line_color="#FFD166",
        annotation_text="LT2"
    )

    figura.add_vline(
        x=valor_maximo,
        line_dash="dot",
        line_color="#FF6482",
        annotation_text=(
            "Pmáx"
            if eixo in [
                "Potência (W)",
                "%Pmáx"
            ]
            else "FCmáx"
        )
    )

    if eixo == "FC (bpm)":

        eixo_minimo = max(
            0,
            participante["fc_repouso"] - 10
        )

    else:

        eixo_minimo = 0

    eixo_maximo = max(
        valor_maximo * 1.12,
        cfg["observado_max"] * 1.05
    )

    figura.update_xaxes(
        title_text=cfg["titulo"],
        range=[
            eixo_minimo,
            eixo_maximo
        ],
        showgrid=True
    )

    figura.update_yaxes(
        title_text="Lactato (mmol/L)",
        range=[0, 15],
        tick0=0,
        dtick=1,
        fixedrange=True,
        showgrid=True
    )

    figura.update_layout(
        title=(
            f"{nome} — Lactato × {cfg['titulo']}"
        ),
        height=480,
        showlegend=False
    )

    return aplicar_tema_grafico(figura)


# ============================================================
# FUNÇÃO PARA EXIBIR INTERRUPÇÃO
# ============================================================

def mostrar_interrupcao(nome, interrompido, motivo):

    if interrompido and motivo is not None:

        st.warning(
            f"⛔ **{nome}: teste interrompido automaticamente.** "
            f"O limite didático de lactato de "
            f"**{motivo['limite']:.1f} mmol/L** foi atingido "
            f"na etapa **{motivo['etapa']}**, a "
            f"**{motivo['potencia']:.0f} W**, após "
            f"**{motivo['tempo']} min** de teste."
        )

    else:

        st.success(
            f"✅ **{nome}: protocolo concluído** sem atingir "
            f"o limite didático de lactato."
        )


# ============================================================
# FUNÇÕES DO QUESTIONÁRIO
# ============================================================

def potencia_limiar(lt):
    if lt is None:
        return None
    return int(round(float(lt["Potência (W)"])))


def montar_gabarito_quiz(
    nome1,
    nome2,
    dados1,
    dados2,
    carga1,
    carga2,
    lt1_p1,
    lt2_p1,
    lt1_p2,
    lt2_p2,
    interrompido1,
    interrompido2
):

    # Q1 — quem atingiu LT1 em menor potência?
    p1_lt1 = potencia_limiar(lt1_p1)
    p2_lt1 = potencia_limiar(lt1_p2)

    if p1_lt1 is None and p2_lt1 is None:
        q1 = "LT1 não foi identificado para nenhum"
    elif p1_lt1 is None:
        q1 = nome2
    elif p2_lt1 is None:
        q1 = nome1
    elif p1_lt1 < p2_lt1:
        q1 = nome1
    elif p2_lt1 < p1_lt1:
        q1 = nome2
    else:
        q1 = "Os dois na mesma potência"

    # Q2 — maior carga didática
    if abs(carga1 - carga2) < 1e-9:
        q2 = "As cargas foram iguais"
    elif carga1 > carga2:
        q2 = nome1
    else:
        q2 = nome2

    # Q3 — LT2 do P1
    p1_lt2 = potencia_limiar(lt2_p1)

    q3 = (
        f"{p1_lt2} W"
        if p1_lt2 is not None
        else "LT2 não foi identificado"
    )

    # Q4 — interrupção
    if interrompido1 and interrompido2:
        q4 = "Os dois participantes"
    elif interrompido1:
        q4 = nome1
    elif interrompido2:
        q4 = nome2
    else:
        q4 = "Nenhum participante"

    # Q5 — princípio fisiológico
    q5 = (
        "A mesma potência absoluta pode representar "
        "intensidades relativas diferentes"
    )

    return {
        "q1": q1,
        "q2": q2,
        "q3": q3,
        "q4": q4,
        "q5": q5
    }


def corrigir_quiz(respostas, gabarito):

    feedbacks = {}
    acertos = 0

    mensagens_erro = {
        "q1": (
            "Revise a potência correspondente ao primeiro ponto "
            "com lactato ≥ 2,0 mmol/L em cada participante."
        ),
        "q2": (
            "Revise a carga didática acumulada. Ela depende da "
            "intensidade relativa e do tempo realmente executado."
        ),
        "q3": (
            "Revise o primeiro ponto em que o participante 1 "
            "atinge lactato ≥ 4,0 mmol/L."
        ),
        "q4": (
            "Revise o status do teste e o critério individual "
            "de interrupção por lactato."
        ),
        "q5": (
            "Compare a potência absoluta com %Pmáx e observe que "
            "a mesma carga externa pode representar demandas "
            "relativas diferentes."
        )
    }

    for chave in gabarito:

        correto = (
            respostas.get(chave)
            == gabarito[chave]
        )

        if correto:
            acertos += 1
            feedbacks[chave] = {
                "correto": True,
                "mensagem": "Correto."
            }
        else:
            feedbacks[chave] = {
                "correto": False,
                "mensagem": mensagens_erro[chave]
            }

    total = len(gabarito)
    percentual = (
        acertos / total
    ) * 100

    return {
        "acertos": acertos,
        "total": total,
        "percentual": percentual,
        "feedbacks": feedbacks
    }



# ============================================================
# FUNÇÕES DO LAUDO PDF
# ============================================================

def texto_pdf(valor):
    """
    Converte valores para texto seguro e simples no PDF.
    Evita alguns símbolos Unicode que podem não estar
    disponíveis nas fontes padrão do ReportLab.
    """

    if valor is None:
        return "Nao identificado"

    texto = str(valor)

    substituicoes = {
        "VO₂": "VO2",
        "FCmáx": "FCmax",
        "%FCmáx": "%FCmax",
        "Pmáx": "Pmax",
        "%Pmáx": "%Pmax",
        "≥": ">=",
        "≤": "<=",
        "—": "-",
        "–": "-",
        "→": "->",
        "⛔": "",
        "✅": "",
        "⚠️": ""
    }

    for antigo, novo in substituicoes.items():
        texto = texto.replace(
            antigo,
            novo
        )

    return texto


def valor_limiar_pdf(lt):

    if lt is None:
        return "Nao identificado"

    return (
        f"{lt['Potência (W)']:.0f} W | "
        f"{lt['Intensidade (%)']:.1f}% Pmax | "
        f"FC {lt['FC (bpm)']:.0f} bpm | "
        f"Lactato {lt['Lactato (mmol/L)']:.1f} mmol/L"
    )


def status_interrupcao_pdf(
    nome,
    interrompido,
    motivo
):

    if (
        interrompido
        and motivo is not None
    ):

        return (
            f"{nome}: teste interrompido na etapa "
            f"{motivo['etapa']}, a "
            f"{motivo['potencia']:.0f} W, apos "
            f"{motivo['tempo']} min, ao atingir "
            f"{motivo['lactato']:.1f} mmol/L."
        )

    return (
        f"{nome}: protocolo concluido sem atingir "
        f"o limite didatico de lactato."
    )


def gerar_laudo_pdf(
    nome1,
    nome2,
    participante1,
    participante2,
    etapas,
    dados1,
    dados2,
    carga1,
    carga2,
    lt1_p1,
    lt2_p1,
    lt1_p2,
    lt2_p2,
    interrompido1,
    interrompido2,
    motivo1,
    motivo2,
    quiz_corrigido,
    quiz_resultado,
    respostas_abertas
):

    buffer = BytesIO()

    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm
    )

    estilos = getSampleStyleSheet()

    estilo_titulo = ParagraphStyle(
        "TituloLaudo",
        parent=estilos["Title"],
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=20,
        alignment=TA_CENTER,
        spaceAfter=10
    )

    estilo_subtitulo = ParagraphStyle(
        "SubtituloLaudo",
        parent=estilos["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        spaceBefore=10,
        spaceAfter=6
    )

    estilo_normal = ParagraphStyle(
        "NormalLaudo",
        parent=estilos["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        spaceAfter=4
    )

    estilo_aviso = ParagraphStyle(
        "AvisoLaudo",
        parent=estilos["BodyText"],
        fontName="Helvetica-Oblique",
        fontSize=8,
        leading=11,
        spaceBefore=8,
        spaceAfter=8
    )

    elementos = []

    elementos.append(
        Paragraph(
            "LAUDO DIDATICO - LABORATORIO VIRTUAL "
            "DE FISIOLOGIA DO EXERCICIO",
            estilo_titulo
        )
    )

    elementos.append(
        Paragraph(
            "Simulacao de teste incremental em cicloergometro",
            estilo_normal
        )
    )

    elementos.append(
        Paragraph(
            "Este documento resume uma simulacao educacional. "
            "Os resultados nao correspondem a medidas fisiologicas "
            "reais e nao devem ser utilizados para diagnostico ou "
            "prescricao individual de exercicio.",
            estilo_aviso
        )
    )

    # --------------------------------------------------------
    # PARTICIPANTES
    # --------------------------------------------------------

    elementos.append(
        Paragraph(
            "1. Participantes",
            estilo_subtitulo
        )
    )

    tabela_participantes = [
        [
            "Variavel",
            texto_pdf(nome1),
            texto_pdf(nome2)
        ],
        [
            "Sexo",
            texto_pdf(participante1["sexo"]),
            texto_pdf(participante2["sexo"])
        ],
        [
            "Idade",
            f"{participante1['idade']} anos",
            f"{participante2['idade']} anos"
        ],
        [
            "Estatura",
            f"{participante1['estatura']} cm",
            f"{participante2['estatura']} cm"
        ],
        [
            "Massa corporal",
            f"{participante1['massa']} kg",
            f"{participante2['massa']} kg"
        ],
        [
            "VO2max",
            f"{participante1['vo2max']} ml/kg/min",
            f"{participante2['vo2max']} ml/kg/min"
        ],
        [
            "FC de repouso",
            f"{participante1['fc_repouso']} bpm",
            f"{participante2['fc_repouso']} bpm"
        ],
        [
            "FC maxima",
            f"{participante1['fc_max']} bpm",
            f"{participante2['fc_max']} bpm"
        ],
        [
            "Potencia maxima",
            f"{participante1['potencia_max']} W",
            f"{participante2['potencia_max']} W"
        ],
        [
            "Limite didatico de lactato",
            f"{participante1['lactato_limite']:.1f} mmol/L",
            f"{participante2['lactato_limite']:.1f} mmol/L"
        ]
    ]

    tabela = Table(
        tabela_participantes,
        colWidths=[
            5.2 * cm,
            5.6 * cm,
            5.6 * cm
        ],
        repeatRows=1
    )

    tabela.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#E8E8E8")
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold"
                ),
                (
                    "FONTNAME",
                    (0, 1),
                    (0, -1),
                    "Helvetica-Bold"
                ),
                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, -1),
                    8
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.grey
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "MIDDLE"
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    5
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    5
                )
            ]
        )
    )

    elementos.append(tabela)

    # --------------------------------------------------------
    # PROTOCOLO
    # --------------------------------------------------------

    elementos.append(
        Paragraph(
            "2. Protocolo executado",
            estilo_subtitulo
        )
    )

    linhas_protocolo = [
        [
            "Etapa",
            "Potencia (W)",
            "Duracao programada (min)"
        ]
    ]

    for etapa in etapas:

        if etapa["duracao"] <= 0:
            continue

        linhas_protocolo.append(
            [
                str(etapa["etapa"]),
                f"{etapa['potencia']:.0f}",
                f"{etapa['duracao']:.0f}"
            ]
        )

    tabela_protocolo = Table(
        linhas_protocolo,
        colWidths=[
            3.0 * cm,
            6.0 * cm,
            7.4 * cm
        ],
        repeatRows=1
    )

    tabela_protocolo.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#E8E8E8")
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold"
                ),
                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, -1),
                    8
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.grey
                ),
                (
                    "ALIGN",
                    (0, 0),
                    (-1, -1),
                    "CENTER"
                )
            ]
        )
    )

    elementos.append(
        tabela_protocolo
    )

    # --------------------------------------------------------
    # RESULTADOS
    # --------------------------------------------------------

    elementos.append(
        Paragraph(
            "3. Resultados fisiologicos simulados",
            estilo_subtitulo
        )
    )

    lactato_final1 = (
        dados1["Lactato (mmol/L)"].iloc[-1]
    )

    lactato_final2 = (
        dados2["Lactato (mmol/L)"].iloc[-1]
    )

    tempo1 = int(
        dados1["Tempo (min)"].max()
    )

    tempo2 = int(
        dados2["Tempo (min)"].max()
    )

    resultados = [
        [
            "Indicador",
            texto_pdf(nome1),
            texto_pdf(nome2)
        ],
        [
            "Lactato final",
            f"{lactato_final1:.1f} mmol/L",
            f"{lactato_final2:.1f} mmol/L"
        ],
        [
            "Carga didatica",
            f"{carga1:.0f} un.",
            f"{carga2:.0f} un."
        ],
        [
            "Tempo executado",
            f"{tempo1} min",
            f"{tempo2} min"
        ],
        [
            "LT1",
            texto_pdf(
                valor_limiar_pdf(
                    lt1_p1
                )
            ),
            texto_pdf(
                valor_limiar_pdf(
                    lt1_p2
                )
            )
        ],
        [
            "LT2",
            texto_pdf(
                valor_limiar_pdf(
                    lt2_p1
                )
            ),
            texto_pdf(
                valor_limiar_pdf(
                    lt2_p2
                )
            )
        ]
    ]

    tabela_resultados = Table(
        resultados,
        colWidths=[
            3.5 * cm,
            6.45 * cm,
            6.45 * cm
        ],
        repeatRows=1
    )

    tabela_resultados.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#E8E8E8")
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold"
                ),
                (
                    "FONTNAME",
                    (0, 1),
                    (0, -1),
                    "Helvetica-Bold"
                ),
                (
                    "FONTSIZE",
                    (0, 0),
                    (-1, -1),
                    7.5
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.grey
                ),
                (
                    "VALIGN",
                    (0, 0),
                    (-1, -1),
                    "TOP"
                ),
                (
                    "LEFTPADDING",
                    (0, 0),
                    (-1, -1),
                    4
                ),
                (
                    "RIGHTPADDING",
                    (0, 0),
                    (-1, -1),
                    4
                )
            ]
        )
    )

    elementos.append(
        tabela_resultados
    )

    # --------------------------------------------------------
    # INTERRUPCOES
    # --------------------------------------------------------

    elementos.append(
        Paragraph(
            "4. Status de interrupcao",
            estilo_subtitulo
        )
    )

    elementos.append(
        Paragraph(
            texto_pdf(
                status_interrupcao_pdf(
                    nome1,
                    interrompido1,
                    motivo1
                )
            ),
            estilo_normal
        )
    )

    elementos.append(
        Paragraph(
            texto_pdf(
                status_interrupcao_pdf(
                    nome2,
                    interrompido2,
                    motivo2
                )
            ),
            estilo_normal
        )
    )

    elementos.append(
        Paragraph(
            "Os limites de interrupcao utilizados neste simulador "
            "(9, 11 e 12 mmol/L conforme o perfil) sao parametros "
            "didaticos e nao representam maximos fisiologicos "
            "universais.",
            estilo_aviso
        )
    )

    # --------------------------------------------------------
    # QUESTIONARIO
    # --------------------------------------------------------

    elementos.append(
        Paragraph(
            "5. Desempenho na atividade",
            estilo_subtitulo
        )
    )

    if quiz_corrigido and quiz_resultado:

        elementos.append(
            Paragraph(
                f"Questionario objetivo: "
                f"{quiz_resultado.get('acertos', 0)}/"
                f"{quiz_resultado.get('total', 5)} acertos "
                f"({quiz_resultado.get('percentual', 0):.0f}%).",
                estilo_normal
            )
        )

    else:

        elementos.append(
            Paragraph(
                "Questionario objetivo nao corrigido "
                "antes da emissao do laudo.",
                estilo_normal
            )
        )

    # --------------------------------------------------------
    # CONCLUSOES ABERTAS
    # --------------------------------------------------------

    elementos.append(
        Paragraph(
            "6. Conclusoes do aluno",
            estilo_subtitulo
        )
    )

    perguntas_abertas = [
        (
            "1. Por que os participantes apresentaram "
            "curvas de lactato diferentes?",
            respostas_abertas.get(
                "conclusao_aberta_1",
                ""
            )
        ),
        (
            "2. O protocolo foi adequado para identificar "
            "LT1 e LT2?",
            respostas_abertas.get(
                "conclusao_aberta_2",
                ""
            )
        ),
        (
            "3. Diferenca entre potencia absoluta e "
            "intensidade relativa:",
            respostas_abertas.get(
                "conclusao_aberta_3",
                ""
            )
        ),
        (
            "4. Principal conclusao fisiologica:",
            respostas_abertas.get(
                "conclusao_aberta_4",
                ""
            )
        )
    ]

    for pergunta, resposta in perguntas_abertas:

        elementos.append(
            Paragraph(
                texto_pdf(pergunta),
                ParagraphStyle(
                    "Pergunta",
                    parent=estilo_normal,
                    fontName="Helvetica-Bold",
                    spaceBefore=6
                )
            )
        )

        if resposta and resposta.strip():

            elementos.append(
                Paragraph(
                    texto_pdf(
                        resposta.strip()
                    ),
                    estilo_normal
                )
            )

        else:

            elementos.append(
                Paragraph(
                    "Nao respondido.",
                    estilo_normal
                )
            )

    # --------------------------------------------------------
    # NOTA METODOLOGICA
    # --------------------------------------------------------

    elementos.append(
        Spacer(
            1,
            8
        )
    )

    elementos.append(
        Paragraph(
            "Nota metodologica",
            estilo_subtitulo
        )
    )

    elementos.append(
        Paragraph(
            "LT1 e LT2 sao identificados neste simulador por "
            "criterios fixos e simplificados (primeiro ponto com "
            "lactato >= 2,0 mmol/L e >= 4,0 mmol/L, respectivamente). "
            "As zonas, respostas de FC, VO2 e lactato sao modelos "
            "didaticos e nao equivalem a uma avaliacao fisiologica "
            "individual realizada em laboratorio.",
            estilo_aviso
        )
    )

    documento.build(
        elementos
    )

    buffer.seek(0)

    return buffer.getvalue()


# ============================================================
# CABEÇALHO
# ============================================================

renderizar_cabecalho()


# ============================================================
# MODO
# ============================================================

modo = st.radio(
    "Modo de utilização:",
    [
        "🎓 Aluno",
        "👨‍🏫 Professor"
    ],
    horizontal=True
)


# ============================================================
# ABAS
# ============================================================

(
    aba_teste,
    aba_lactato,
    aba_zonas,
    aba_comparacao,
    aba_conclusoes,
    aba_referencias
) = st.tabs(
    [
        "🧪 Preparar",
        "📈 Resposta",
        "🎯 Zonas",
        "⚔️ Comparar",
        "🏁 Missão final",
        "📚 Base científica"
    ]
)


# ============================================================
# ABA TESTE
# ============================================================

with aba_teste:

    renderizar_titulo_secao(
        "Missão 01",
        "Prepare o teste incremental",
        "Escolha os participantes, configure o protocolo e registre suas previsões."
    )

    protocolo_escolhido = st.selectbox(
        "Tipo de protocolo:",
        [
            "Manual",
            "Incremental +25 W / 3 min",
            "Incremental +50 W / 3 min",
            "Incremental +25 W / 2 min",
            "Incremental +50 W / 2 min"
        ]
    )

    if protocolo_escolhido != "Manual":

        potencia_inicial = st.number_input(
            "Potência inicial (W)",
            min_value=0,
            max_value=300,
            value=50,
            step=10
        )

    else:

        potencia_inicial = 0

    coluna1, coluna2 = st.columns(
        [1, 1.3],
        gap="large"
    )

    # PARTICIPANTES
    with coluna1:

        st.subheader(
            "Participantes"
        )

        participante1_nome = st.selectbox(
            "Participante 1",
            list(perfis.keys()),
            index=0
        )

        opcoes_p2 = [
            nome
            for nome in perfis.keys()
            if nome != participante1_nome
        ]

        participante2_nome = st.selectbox(
            "Participante 2",
            opcoes_p2
        )

        participante1 = (
            perfis[participante1_nome]
        )

        participante2 = (
            perfis[participante2_nome]
        )

        p1, p2 = st.columns(2)

        professor = modo == "👨‍🏫 Professor"

        with p1:
            renderizar_participante(
                participante1_nome,
                participante1,
                "P1",
                professor
            )

        with p2:
            renderizar_participante(
                participante2_nome,
                participante2,
                "P2",
                professor
            )

        if professor:
            st.caption(
                "Os limites de 9, 11 e 12 mmol/L são critérios "
                "didáticos de interrupção deste simulador e não "
                "máximos fisiológicos universais."
            )
        else:
            st.caption(
                "No modo aluno, algumas características "
                "fisiológicas permanecem ocultas."
            )

    # ETAPAS
    with coluna2:

        st.subheader(
            "Etapas"
        )

        etapas = []

        if protocolo_escolhido == "Incremental +25 W / 3 min":
            incremento = 25
            duracao_padrao = 3
            manual = False

        elif protocolo_escolhido == "Incremental +50 W / 3 min":
            incremento = 50
            duracao_padrao = 3
            manual = False

        elif protocolo_escolhido == "Incremental +25 W / 2 min":
            incremento = 25
            duracao_padrao = 2
            manual = False

        elif protocolo_escolhido == "Incremental +50 W / 2 min":
            incremento = 50
            duracao_padrao = 2
            manual = False

        else:
            incremento = 0
            duracao_padrao = 0
            manual = True

        cab1, cab2, cab3 = st.columns(
            [0.5, 1, 1]
        )

        cab1.caption("Etapa")
        cab2.caption("W")
        cab3.caption("Min")

        for i in range(6):

            c1, c2, c3 = st.columns(
                [0.5, 1, 1]
            )

            with c1:
                st.markdown(
                    f"**{i + 1}**"
                )

            if manual:

                with c2:

                    potencia = st.number_input(
                        f"P{i}",
                        min_value=0,
                        max_value=500,
                        value=0,
                        step=10,
                        key=f"manual_p_{i}",
                        label_visibility="collapsed"
                    )

                with c3:

                    duracao = st.number_input(
                        f"D{i}",
                        min_value=0,
                        max_value=30,
                        value=0,
                        step=1,
                        key=f"manual_d_{i}",
                        label_visibility="collapsed"
                    )

            else:

                potencia = (
                    potencia_inicial
                    + i * incremento
                )

                duracao = (
                    duracao_padrao
                )

                with c2:
                    st.write(
                        f"{potencia} W"
                    )

                with c3:
                    st.write(
                        f"{duracao} min"
                    )

            etapas.append(
                {
                    "etapa": i + 1,
                    "potencia": potencia,
                    "duracao": duracao
                }
            )

    # PREVISÃO — ALUNO
    previsoes = {}

    if modo == "🎓 Aluno":

        st.divider()

        st.subheader(
            "Sua previsão antes do teste"
        )

        st.write(
            "Antes de executar o protocolo, estime em qual "
            "potência você acredita que ocorrerão LT1 e LT2."
        )

        pr1, pr2 = st.columns(2)

        with pr1:

            st.markdown(
                f"**{participante1_nome}**"
            )

            previsoes["p1_lt1"] = st.number_input(
                "LT1 previsto — P1 (W)",
                min_value=0,
                max_value=500,
                value=0,
                step=10
            )

            previsoes["p1_lt2"] = st.number_input(
                "LT2 previsto — P1 (W)",
                min_value=0,
                max_value=500,
                value=0,
                step=10
            )

        with pr2:

            st.markdown(
                f"**{participante2_nome}**"
            )

            previsoes["p2_lt1"] = st.number_input(
                "LT1 previsto — P2 (W)",
                min_value=0,
                max_value=500,
                value=0,
                step=10
            )

            previsoes["p2_lt2"] = st.number_input(
                "LT2 previsto — P2 (W)",
                min_value=0,
                max_value=500,
                value=0,
                step=10
            )

    # EXECUTAR
    st.divider()

    etapas_ativas = [
        etapa
        for etapa in etapas
        if etapa["duracao"] > 0
    ]

    duracao_programada = sum(
        etapa["duracao"]
        for etapa in etapas_ativas
    )

    st.markdown(
        f"""
        <div class="physio-protocol-summary">
            <div>
                <strong>{participante1_nome} × {participante2_nome}</strong><br>
                <span>Confronto fisiológico selecionado</span>
            </div>
            <div>
                <strong>{len(etapas_ativas)} etapas · {duracao_programada} min</strong><br>
                <span>{protocolo_escolhido}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    executar = st.button(
        "▶ INICIAR SIMULAÇÃO",
        type="primary",
        use_container_width=True
    )

    if executar:

        protocolo_valido = any(
            etapa["duracao"] > 0
            for etapa in etapas
        )

        if not protocolo_valido:

            st.error(
                "Configure pelo menos uma etapa com duração "
                "maior que zero."
            )

        else:

            st.session_state.etapas_executadas = copy.deepcopy(
                etapas
            )

            st.session_state.participante1_executado = copy.deepcopy(
                participante1
            )

            st.session_state.participante2_executado = copy.deepcopy(
                participante2
            )

            st.session_state.nome1_executado = participante1_nome
            st.session_state.nome2_executado = participante2_nome

            st.session_state.previsoes_executadas = copy.deepcopy(
                previsoes
            )

            st.session_state.teste_executado = True
            st.session_state.revelar_resultados = (
                modo == "👨‍🏫 Professor"
            )
            st.session_state.quiz_corrigido = False
            st.session_state.quiz_respostas = {}
            st.session_state.quiz_resultado = {}

            st.success(
                "Simulação concluída. Acesse a aba 📈 Resposta."
            )


# ============================================================
# RESULTADOS CONGELADOS
# ============================================================

if st.session_state.teste_executado:

    participante1_resultado = (
        st.session_state.participante1_executado
    )

    participante2_resultado = (
        st.session_state.participante2_executado
    )

    nome1_resultado = (
        st.session_state.nome1_executado
    )

    nome2_resultado = (
        st.session_state.nome2_executado
    )

    etapas_resultado = (
        st.session_state.etapas_executadas
    )

    (
        dados1,
        carga1,
        interrompido1,
        motivo1
    ) = simular_participante(
        participante1_resultado,
        etapas_resultado
    )

    (
        dados2,
        carga2,
        interrompido2,
        motivo2
    ) = simular_participante(
        participante2_resultado,
        etapas_resultado
    )

    lt1_p1, lt2_p1 = identificar_limiares(
        dados1
    )

    lt1_p2, lt2_p2 = identificar_limiares(
        dados2
    )


# ============================================================
# ABA LACTATO
# ============================================================

with aba_lactato:

    renderizar_titulo_secao(
        "Resultados da missão",
        "Resposta fisiológica",
        "Compare os dois participantes e acompanhe o comportamento simulado durante o protocolo."
    )

    if not st.session_state.teste_executado:

        st.info(
            "Configure e execute o teste na aba 🧪 Preparar."
        )

    else:

        lactato1 = (
            dados1["Lactato (mmol/L)"]
            .iloc[-1]
        )

        lactato2 = (
            dados2["Lactato (mmol/L)"]
            .iloc[-1]
        )

        fc_final1 = float(dados1["FC (bpm)"].iloc[-1])
        fc_final2 = float(dados2["FC (bpm)"].iloc[-1])
        vo2_final1 = float(dados1["VO₂ (ml/kg/min)"].iloc[-1])
        vo2_final2 = float(dados2["VO₂ (ml/kg/min)"].iloc[-1])

        metricas_html = "".join(
            [
                renderizar_metrica_comparativa(
                    "❤️",
                    "Frequência cardíaca final",
                    nome1_resultado,
                    formatar_numero(fc_final1, 0),
                    nome2_resultado,
                    formatar_numero(fc_final2, 0),
                    formatar_numero(
                        fc_final1 - fc_final2,
                        0,
                        sinal=True
                    ),
                    "bpm"
                ),
                renderizar_metrica_comparativa(
                    "🫁",
                    "VO₂ estimado final",
                    nome1_resultado,
                    formatar_numero(vo2_final1),
                    nome2_resultado,
                    formatar_numero(vo2_final2),
                    formatar_numero(
                        vo2_final1 - vo2_final2,
                        sinal=True
                    ),
                    "ml/kg/min"
                ),
                renderizar_metrica_comparativa(
                    "🧪",
                    "Lactato final",
                    nome1_resultado,
                    formatar_numero(float(lactato1)),
                    nome2_resultado,
                    formatar_numero(float(lactato2)),
                    formatar_numero(
                        float(lactato1 - lactato2),
                        sinal=True
                    ),
                    "mmol/L"
                ),
                renderizar_metrica_comparativa(
                    "⚡",
                    "Carga didática acumulada",
                    nome1_resultado,
                    formatar_numero(float(carga1), 0),
                    nome2_resultado,
                    formatar_numero(float(carga2), 0),
                    formatar_numero(
                        float(carga1 - carga2),
                        0,
                        sinal=True
                    ),
                    "un. didáticas"
                )
            ]
        )

        st.markdown(
            f'<div class="physio-metrics-grid">{metricas_html}</div>',
            unsafe_allow_html=True
        )

        figura = criar_grafico_tempo(
            dados1,
            dados2,
            nome1_resultado,
            nome2_resultado
        )

        st.plotly_chart(
            figura,
            use_container_width=True,
            config={
                "displayModeBar": False
            }
        )

        st.divider()

        st.subheader(
            "Lactato × variável de intensidade"
        )

        st.write(
            "Alterne o eixo horizontal para observar como a "
            "mesma resposta pode ser interpretada em valores "
            "absolutos ou relativos."
        )

        eixo_comparacao = st.selectbox(
            "Eixo horizontal do gráfico comparativo:",
            [
                "Potência (W)",
                "%Pmáx",
                "FC (bpm)",
                "%FCmáx"
            ],
            key="eixo_comparacao_lactato"
        )

        grafico_intensidade = (
            criar_grafico_intensidade_comparado(
                dados1,
                dados2,
                participante1_resultado,
                participante2_resultado,
                nome1_resultado,
                nome2_resultado,
                eixo_comparacao
            )
        )

        st.plotly_chart(
            grafico_intensidade,
            use_container_width=True,
            config={
                "displayModeBar": False
            }
        )

        st.caption(
            "Potência e FC são valores absolutos. %Pmáx e "
            "%FCmáx normalizam a resposta pela capacidade "
            "individual simulada, facilitando comparações "
            "entre participantes."
        )

        st.subheader(
            "Status do teste"
        )

        status1, status2 = st.columns(2)

        with status1:
            mostrar_interrupcao(
                nome1_resultado,
                interrompido1,
                motivo1
            )

        with status2:
            mostrar_interrupcao(
                nome2_resultado,
                interrompido2,
                motivo2
            )

        if (
            modo == "👨‍🏫 Professor"
            or st.session_state.revelar_resultados
        ):

            st.subheader(
                "Limiares estimados"
            )

            st.caption(
                "Critério didático: LT1 = primeiro ponto com "
                "lactato ≥ 2,0 mmol/L; LT2 = primeiro ponto "
                "com lactato ≥ 4,0 mmol/L."
            )

            c1, c2 = st.columns(2)

            with c1:

                st.markdown(
                    f"### {nome1_resultado}"
                )

                if lt1_p1 is not None:
                    st.success(
                        f"LT1 — {lt1_p1['Potência (W)']:.0f} W | "
                        f"{lt1_p1['Intensidade (%)']:.1f}% Pmáx | "
                        f"FC {lt1_p1['FC (bpm)']:.0f} bpm"
                    )
                else:
                    st.warning(
                        "LT1 não identificado."
                    )

                if lt2_p1 is not None:
                    st.error(
                        f"LT2 — {lt2_p1['Potência (W)']:.0f} W | "
                        f"{lt2_p1['Intensidade (%)']:.1f}% Pmáx | "
                        f"FC {lt2_p1['FC (bpm)']:.0f} bpm"
                    )
                else:
                    st.warning(
                        "LT2 não identificado."
                    )

            with c2:

                st.markdown(
                    f"### {nome2_resultado}"
                )

                if lt1_p2 is not None:
                    st.success(
                        f"LT1 — {lt1_p2['Potência (W)']:.0f} W | "
                        f"{lt1_p2['Intensidade (%)']:.1f}% Pmáx | "
                        f"FC {lt1_p2['FC (bpm)']:.0f} bpm"
                    )
                else:
                    st.warning(
                        "LT1 não identificado."
                    )

                if lt2_p2 is not None:
                    st.error(
                        f"LT2 — {lt2_p2['Potência (W)']:.0f} W | "
                        f"{lt2_p2['Intensidade (%)']:.1f}% Pmáx | "
                        f"FC {lt2_p2['FC (bpm)']:.0f} bpm"
                    )
                else:
                    st.warning(
                        "LT2 não identificado."
                    )

        else:

            st.info(
                "Os limiares permanecem ocultos. "
                "Analise a curva antes de revelar o resultado."
            )

            if st.button(
                "🔍 Revelar LT1, LT2 e zonas",
                type="primary"
            ):

                st.session_state.revelar_resultados = True
                st.rerun()


# ============================================================
# ABA ZONAS
# ============================================================

with aba_zonas:

    renderizar_titulo_secao(
        "Mapa de intensidade",
        "Zonas fisiológicas",
        "Explore os limites didáticos nas escalas absoluta e relativa."
    )

    if not st.session_state.teste_executado:

        st.info(
            "Execute primeiro o teste."
        )

    elif (
        modo == "🎓 Aluno"
        and not st.session_state.revelar_resultados
    ):

        st.warning(
            "As zonas permanecem ocultas até que você "
            "revele os resultados na aba 📈 Resposta."
        )

    else:

        controle_zonas, orientacao_zonas = st.columns(
            [0.82, 1.18],
            vertical_alignment="bottom"
        )

        with controle_zonas:
            eixo_zonas = st.selectbox(
                "Escala do mapa:",
                [
                    "Potência (W)",
                    "%Pmáx",
                    "FC (bpm)",
                    "%FCmáx"
                ],
                key="eixo_zonas"
            )

        with orientacao_zonas:
            st.markdown(
                (
                    '<div class="physio-zone-guide">'
                    '<span>🧭 LEITURA DO MAPA</span>'
                    '<strong>Uma escala, dois contextos fisiológicos</strong>'
                    '<small>Os limites são convertidos para a escala escolhida '
                    'e calculados separadamente para cada participante.</small>'
                    '</div>'
                ),
                unsafe_allow_html=True
            )

        renderizar_legenda_zonas()

        z1, z2 = st.columns(2)

        with z1:

            if (
                lt1_p1 is not None
                and lt2_p1 is not None
            ):

                renderizar_resumo_zonas(
                    nome1_resultado,
                    "P1",
                    participante1_resultado,
                    lt1_p1,
                    lt2_p1,
                    eixo_zonas
                )

                grafico1 = criar_grafico_zonas(
                    dados1,
                    participante1_resultado,
                    nome1_resultado,
                    lt1_p1,
                    lt2_p1,
                    eixo_zonas
                )

                st.plotly_chart(
                    grafico1,
                    use_container_width=True,
                    config={"displayModeBar": False}
                )

            else:

                st.warning(
                    "Não foi possível estabelecer todas "
                    "as zonas para este participante."
                )

        with z2:

            if (
                lt1_p2 is not None
                and lt2_p2 is not None
            ):

                renderizar_resumo_zonas(
                    nome2_resultado,
                    "P2",
                    participante2_resultado,
                    lt1_p2,
                    lt2_p2,
                    eixo_zonas
                )

                grafico2 = criar_grafico_zonas(
                    dados2,
                    participante2_resultado,
                    nome2_resultado,
                    lt1_p2,
                    lt2_p2,
                    eixo_zonas
                )

                st.plotly_chart(
                    grafico2,
                    use_container_width=True,
                    config={"displayModeBar": False}
                )

            else:

                st.warning(
                    "Não foi possível estabelecer todas "
                    "as zonas para este participante."
                )


# ============================================================
# ABA COMPARAÇÃO
# ============================================================

with aba_comparacao:

    renderizar_titulo_secao(
        "Análise comparativa",
        "Participante versus participante",
        "Compare como a mesma carga externa representa demandas relativas diferentes."
    )

    if not st.session_state.teste_executado:

        st.info(
            "Execute primeiro o teste."
        )

    else:

        st.subheader(
            "Resumo do teste"
        )

        resumo_geral = pd.DataFrame(
            [
                {
                    "Participante": nome1_resultado,
                    "Lactato final (mmol/L)":
                        round(
                            dados1["Lactato (mmol/L)"].iloc[-1],
                            1
                        ),
                    "Carga (un.)":
                        round(carga1),
                    "Teste interrompido":
                        "Sim" if interrompido1 else "Não",
                    "Tempo executado (min)":
                        int(
                            dados1["Tempo (min)"].max()
                        )
                },
                {
                    "Participante": nome2_resultado,
                    "Lactato final (mmol/L)":
                        round(
                            dados2["Lactato (mmol/L)"].iloc[-1],
                            1
                        ),
                    "Carga (un.)":
                        round(carga2),
                    "Teste interrompido":
                        "Sim" if interrompido2 else "Não",
                    "Tempo executado (min)":
                        int(
                            dados2["Tempo (min)"].max()
                        )
                }
            ]
        )

        st.dataframe(
            resumo_geral,
            use_container_width=True,
            hide_index=True
        )

        st.subheader(
            "Resultados por etapa"
        )

        resumo = []

        numeros_etapas = sorted(
            set(dados1["Etapa"].tolist())
            | set(dados2["Etapa"].tolist())
        )

        for numero in numeros_etapas:

            d1 = dados1[
                dados1["Etapa"] == numero
            ]

            d2 = dados2[
                dados2["Etapa"] == numero
            ]

            potencia = None

            if not d1.empty:
                potencia = d1["Potência (W)"].iloc[-1]
            elif not d2.empty:
                potencia = d2["Potência (W)"].iloc[-1]

            linha = {
                "Etapa": numero,
                "W": potencia
            }

            if not d1.empty:
                u1 = d1.iloc[-1]
                linha[f"{nome1_resultado} %Pmáx"] = round(
                    u1["Intensidade (%)"],
                    1
                )
                linha[f"{nome1_resultado} FC"] = round(
                    u1["FC (bpm)"]
                )
                linha[f"{nome1_resultado} %FCmáx"] = round(
                    u1["%FCmáx"],
                    1
                )
                linha[f"{nome1_resultado} Lactato"] = round(
                    u1["Lactato (mmol/L)"],
                    1
                )
            else:
                linha[f"{nome1_resultado} %Pmáx"] = "—"
                linha[f"{nome1_resultado} FC"] = "—"
                linha[f"{nome1_resultado} %FCmáx"] = "—"
                linha[f"{nome1_resultado} Lactato"] = "Interrompido"

            if not d2.empty:
                u2 = d2.iloc[-1]
                linha[f"{nome2_resultado} %Pmáx"] = round(
                    u2["Intensidade (%)"],
                    1
                )
                linha[f"{nome2_resultado} FC"] = round(
                    u2["FC (bpm)"]
                )
                linha[f"{nome2_resultado} %FCmáx"] = round(
                    u2["%FCmáx"],
                    1
                )
                linha[f"{nome2_resultado} Lactato"] = round(
                    u2["Lactato (mmol/L)"],
                    1
                )
            else:
                linha[f"{nome2_resultado} %Pmáx"] = "—"
                linha[f"{nome2_resultado} FC"] = "—"
                linha[f"{nome2_resultado} %FCmáx"] = "—"
                linha[f"{nome2_resultado} Lactato"] = "Interrompido"

            resumo.append(linha)

        if resumo:
            st.dataframe(
                pd.DataFrame(resumo),
                use_container_width=True,
                hide_index=True
            )


# ============================================================
# ABA CONCLUSÕES
# ============================================================

with aba_conclusoes:

    renderizar_titulo_secao(
        "Desafio de interpretação",
        "Missão final",
        "Responda às questões e formule sua conclusão sobre o experimento."
    )

    if not st.session_state.teste_executado:

        st.info(
            "Execute primeiro o teste."
        )

    else:

        # ----------------------------------------------------
        # PREVISÃO × RESULTADO
        # ----------------------------------------------------

        if (
            modo == "🎓 Aluno"
            and st.session_state.revelar_resultados
        ):

            st.subheader(
                "Sua previsão × resultado"
            )

            previsoes_salvas = (
                st.session_state.previsoes_executadas
            )

            comparacao_previsao = []

            pares = [
                (
                    nome1_resultado,
                    "LT1",
                    previsoes_salvas.get("p1_lt1", 0),
                    lt1_p1
                ),
                (
                    nome1_resultado,
                    "LT2",
                    previsoes_salvas.get("p1_lt2", 0),
                    lt2_p1
                ),
                (
                    nome2_resultado,
                    "LT1",
                    previsoes_salvas.get("p2_lt1", 0),
                    lt1_p2
                ),
                (
                    nome2_resultado,
                    "LT2",
                    previsoes_salvas.get("p2_lt2", 0),
                    lt2_p2
                )
            ]

            for nome, limiar_nome, previsao, resultado in pares:

                if resultado is not None:

                    comparacao_previsao.append(
                        {
                            "Participante": nome,
                            "Limiar": limiar_nome,
                            "Previsão (W)": previsao,
                            "Resultado (W)": round(
                                resultado["Potência (W)"]
                            )
                        }
                    )

            if comparacao_previsao:

                st.dataframe(
                    pd.DataFrame(
                        comparacao_previsao
                    ),
                    use_container_width=True,
                    hide_index=True
                )

        # ----------------------------------------------------
        # QUESTIONÁRIO OBJETIVO
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "Questionário de interpretação"
        )

        st.write(
            "Responda às cinco questões abaixo com base nos "
            "resultados do experimento."
        )

        gabarito = montar_gabarito_quiz(
            nome1_resultado,
            nome2_resultado,
            dados1,
            dados2,
            carga1,
            carga2,
            lt1_p1,
            lt2_p1,
            lt1_p2,
            lt2_p2,
            interrompido1,
            interrompido2
        )

        opcoes_q1 = [
            nome1_resultado,
            nome2_resultado,
            "Os dois na mesma potência",
            "LT1 não foi identificado para nenhum"
        ]

        opcoes_q2 = [
            nome1_resultado,
            nome2_resultado,
            "As cargas foram iguais"
        ]

        p1_lt2 = potencia_limiar(
            lt2_p1
        )

        opcoes_q3 = [
            "LT2 não foi identificado"
        ]

        for etapa in etapas_resultado:
            if etapa["duracao"] > 0:
                valor = f"{int(etapa['potencia'])} W"
                if valor not in opcoes_q3:
                    opcoes_q3.append(valor)

        opcoes_q4 = [
            nome1_resultado,
            nome2_resultado,
            "Os dois participantes",
            "Nenhum participante"
        ]

        opcoes_q5 = [
            (
                "A mesma potência absoluta pode representar "
                "intensidades relativas diferentes"
            ),
            (
                "A mesma potência absoluta sempre produz a "
                "mesma resposta fisiológica"
            ),
            (
                "A potência relativa não depende da capacidade "
                "máxima do participante"
            ),
            (
                "A frequência cardíaca elimina todas as "
                "diferenças entre indivíduos"
            )
        ]

        with st.form(
            "quiz_interpretacao"
        ):

            resposta_q1 = st.radio(
                "1. Qual participante atingiu LT1 em menor potência?",
                opcoes_q1,
                index=None
            )

            resposta_q2 = st.radio(
                "2. Qual participante apresentou maior carga didática acumulada?",
                opcoes_q2,
                index=None
            )

            resposta_q3 = st.radio(
                f"3. Em qual potência foi identificado o LT2 de {nome1_resultado}?",
                opcoes_q3,
                index=None
            )

            resposta_q4 = st.radio(
                "4. Para quem o teste foi interrompido pelo limite didático de lactato?",
                opcoes_q4,
                index=None
            )

            resposta_q5 = st.radio(
                "5. Qual afirmação melhor representa a comparação entre os participantes?",
                opcoes_q5,
                index=None
            )

            corrigir = st.form_submit_button(
                "✅ Corrigir atividade",
                type="primary",
                use_container_width=True
            )

        if corrigir:

            respostas = {
                "q1": resposta_q1,
                "q2": resposta_q2,
                "q3": resposta_q3,
                "q4": resposta_q4,
                "q5": resposta_q5
            }

            if any(
                valor is None
                for valor in respostas.values()
            ):

                st.warning(
                    "Responda às cinco questões antes de corrigir."
                )

            else:

                resultado_quiz = corrigir_quiz(
                    respostas,
                    gabarito
                )

                st.session_state.quiz_respostas = respostas
                st.session_state.quiz_resultado = resultado_quiz
                st.session_state.quiz_corrigido = True

        # ----------------------------------------------------
        # RESULTADO DO QUESTIONÁRIO
        # ----------------------------------------------------

        if st.session_state.quiz_corrigido:

            resultado_quiz = (
                st.session_state.quiz_resultado
            )

            st.divider()

            st.subheader(
                "Resultado da atividade"
            )

            col_nota1, col_nota2 = st.columns(2)

            col_nota1.metric(
                "Acertos",
                (
                    f"{resultado_quiz['acertos']}"
                    f"/{resultado_quiz['total']}"
                )
            )

            col_nota2.metric(
                "Pontuação",
                f"{resultado_quiz['percentual']:.0f}%"
            )

            if resultado_quiz["percentual"] == 100:

                st.success(
                    "Excelente interpretação: todas as respostas "
                    "objetivas estão corretas."
                )

            elif resultado_quiz["percentual"] >= 60:

                st.info(
                    "Boa interpretação. Revise os itens incorretos "
                    "antes de formular sua conclusão."
                )

            else:

                st.warning(
                    "Há conceitos importantes para revisar. Use as "
                    "abas Resposta, Zonas e Comparar antes de tentar "
                    "novamente."
                )

            nomes_questoes = {
                "q1": "Questão 1",
                "q2": "Questão 2",
                "q3": "Questão 3",
                "q4": "Questão 4",
                "q5": "Questão 5"
            }

            for chave, info in resultado_quiz["feedbacks"].items():

                if info["correto"]:
                    st.success(
                        f"**{nomes_questoes[chave]}:** "
                        f"{info['mensagem']}"
                    )
                else:
                    st.error(
                        f"**{nomes_questoes[chave]}:** "
                        f"{info['mensagem']}"
                    )

            if modo == "👨‍🏫 Professor":

                with st.expander(
                    "Ver gabarito"
                ):

                    st.write(
                        f"1. {gabarito['q1']}"
                    )

                    st.write(
                        f"2. {gabarito['q2']}"
                    )

                    st.write(
                        f"3. {gabarito['q3']}"
                    )

                    st.write(
                        f"4. {gabarito['q4']}"
                    )

                    st.write(
                        f"5. {gabarito['q5']}"
                    )

        # ----------------------------------------------------
        # QUESTÕES ABERTAS
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "Conclusão do experimento"
        )

        st.caption(
            "As respostas abaixo são abertas e não recebem "
            "correção automática."
        )

        st.text_area(
            "1. Explique por que os participantes apresentaram "
            "curvas de lactato diferentes.",
            key="conclusao_aberta_1"
        )

        st.text_area(
            "2. Avalie se o protocolo escolhido foi adequado "
            "para identificar LT1 e LT2.",
            key="conclusao_aberta_2"
        )

        st.text_area(
            "3. Explique a diferença entre potência absoluta "
            "e intensidade relativa neste experimento.",
            key="conclusao_aberta_3"
        )

        st.text_area(
            "4. Qual é a principal conclusão fisiológica que "
            "você retira desta simulação?",
            key="conclusao_aberta_4"
        )

        # ----------------------------------------------------
        # LAUDO PDF
        # ----------------------------------------------------

        st.divider()

        st.subheader(
            "Laudo didático do experimento"
        )

        st.write(
            "Gere um relatório em PDF com o protocolo, "
            "resultados fisiológicos simulados, LT1, LT2, "
            "status de interrupção, pontuação e conclusões."
        )

        respostas_abertas_pdf = {
            "conclusao_aberta_1":
                st.session_state.get(
                    "conclusao_aberta_1",
                    ""
                ),
            "conclusao_aberta_2":
                st.session_state.get(
                    "conclusao_aberta_2",
                    ""
                ),
            "conclusao_aberta_3":
                st.session_state.get(
                    "conclusao_aberta_3",
                    ""
                ),
            "conclusao_aberta_4":
                st.session_state.get(
                    "conclusao_aberta_4",
                    ""
                )
        }

        pdf_laudo = gerar_laudo_pdf(
            nome1_resultado,
            nome2_resultado,
            participante1_resultado,
            participante2_resultado,
            etapas_resultado,
            dados1,
            dados2,
            carga1,
            carga2,
            lt1_p1,
            lt2_p1,
            lt1_p2,
            lt2_p2,
            interrompido1,
            interrompido2,
            motivo1,
            motivo2,
            st.session_state.quiz_corrigido,
            st.session_state.quiz_resultado,
            respostas_abertas_pdf
        )

        nome_arquivo_pdf = (
            "laudo_laboratorio_fisiologia_"
            + nome1_resultado.lower()
                .replace(" ", "_")
            + "_vs_"
            + nome2_resultado.lower()
                .replace(" ", "_")
            + ".pdf"
        )

        st.download_button(
            "📄 Baixar laudo em PDF",
            data=pdf_laudo,
            file_name=nome_arquivo_pdf,
            mime="application/pdf",
            type="primary",
            use_container_width=True
        )

        st.caption(
            "O PDF é um laudo didático da simulação e não "
            "um documento clínico ou diagnóstico."
        )


# ============================================================
# ABA REFERÊNCIAS
# ============================================================

with aba_referencias:

    renderizar_titulo_secao(
        "Transparência científica",
        "Base científica",
        "Consulte as referências e diferencie evidências das simplificações didáticas."
    )

    st.caption(
        "As mesmas ressalvas metodológicas apresentadas "
        "nesta seção são incluídas automaticamente no "
        "laudo PDF gerado pelo laboratório."
    )

    st.caption(
        "O questionário automático utiliza exclusivamente "
        "resultados produzidos pelo próprio modelo didático "
        "deste simulador; ele não substitui avaliação docente "
        "das respostas abertas."
    )

    st.write(
        "Esta seção reúne as principais fontes utilizadas "
        "para fundamentar os conceitos fisiológicos do "
        "laboratório. Os links abaixo levam aos artigos ou "
        "registros científicos correspondentes."
    )

    st.warning(
        "Os valores de 9, 11 e 12 mmol/L utilizados como "
        "limites de interrupção são parâmetros DIDÁTICOS do "
        "simulador. A literatura não estabelece esses valores "
        "como máximos fisiológicos universais para sedentários, "
        "ativos e treinados."
    )

    st.subheader(
        "Valores absolutos e relativos"
    )

    st.markdown(
        """
O laboratório permite visualizar a intensidade em **Potência (W)**,
**% da potência máxima (%Pmáx)**, **frequência cardíaca (bpm)** e
**% da frequência cardíaca máxima (%FCmáx)**.

A alternância entre valores absolutos e relativos tem finalidade
didática: uma mesma potência externa pode representar demandas
relativas diferentes para participantes com capacidades distintas.
A conversão entre potência e frequência cardíaca utilizada nas zonas
segue o modelo matemático simplificado deste simulador e não deve ser
interpretada como uma relação fisiológica individual exata.
        """
    )

    st.divider()

    st.subheader(
        "Decisões didáticas do simulador"
    )

    decisoes = pd.DataFrame(
        [
            {
                "Elemento": "LT1",
                "Critério utilizado":
                    "Primeiro ponto com lactato ≥ 2,0 mmol/L",
                "Observação":
                    "Critério simplificado para fins educacionais."
            },
            {
                "Elemento": "LT2",
                "Critério utilizado":
                    "Primeiro ponto com lactato ≥ 4,0 mmol/L",
                "Observação":
                    "Critério simplificado para fins educacionais."
            },
            {
                "Elemento": "Sedentário",
                "Critério utilizado":
                    "Interrupção em 9,0 mmol/L",
                "Observação":
                    "Limite didático, não máximo fisiológico."
            },
            {
                "Elemento": "Fisicamente ativo",
                "Critério utilizado":
                    "Interrupção em 11,0 mmol/L",
                "Observação":
                    "Limite didático, não máximo fisiológico."
            },
            {
                "Elemento": "Treinado em endurance",
                "Critério utilizado":
                    "Interrupção em 12,0 mmol/L",
                "Observação":
                    "Limite didático, não máximo fisiológico."
            },
            {
                "Elemento": "Zonas",
                "Critério utilizado":
                    "Representação baseada em LT1, LT2 e Pmáx",
                "Observação":
                    "Não representa um sistema universal de zonas."
            }
        ]
    )

    st.dataframe(
        decisoes,
        use_container_width=True,
        hide_index=True
    )

    st.divider()

    st.subheader(
        "Lactato sanguíneo e interpretação"
    )

    st.markdown(
        """
**GOODWIN, M. L.; HARRIS, J. E.; HERNÁNDEZ, A.; GLADDEN, L. B. (2007).**  
*Blood lactate measurements and analysis during exercise: a guide for clinicians.*  
Journal of Diabetes Science and Technology, 1(4), 558–569.  
[🔗 Acessar artigo completo](https://pmc.ncbi.nlm.nih.gov/articles/PMC2769631/)

Revisão sobre produção, remoção, mensuração e interpretação do lactato durante o exercício.
        """
    )

    st.markdown(
        """
**BENÍTEZ-MUÑOZ, J. A. et al. (2025).**  
*Factors influencing blood lactate concentration during exercise.*  
[🔗 Acessar artigo completo](https://pmc.ncbi.nlm.nih.gov/articles/PMC12619971/)

Revisão sobre fatores metodológicos e biológicos que modificam a concentração sanguínea de lactato durante o exercício.
        """
    )

    st.divider()

    st.subheader(
        "Limiar de lactato"
    )

    st.markdown(
        """
**FAUDE, O.; KINDERMANN, W.; MEYER, T. (2009).**  
*Lactate threshold concepts: how valid are they?*  
Sports Medicine, 39(6), 469–490.  
[🔗 Acessar registro no PubMed](https://pubmed.ncbi.nlm.nih.gov/19453206/)

Revisão crítica dos diferentes conceitos e métodos de determinação do limiar de lactato.
        """
    )

    st.markdown(
        """
**JAMNICK, N. A.; BOTELLA, J.; PYNE, D. B.; BISHOP, D. J. (2018).**  
*Manipulating graded exercise test variables affects the validity of the lactate threshold and VO₂peak.*  
PLoS ONE, 13(7), e0199794.  
[🔗 Acessar artigo completo](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0199794)

Estudo experimental mostrando que duração dos estágios e características do teste incremental podem modificar a determinação do limiar.
        """
    )

    st.divider()

    st.subheader(
        "Intensidade e zonas de treinamento"
    )

    st.markdown(
        """
**SEILER, K. S.; KJERLAND, G. Ø. (2006).**  
*Quantifying training intensity distribution in elite endurance athletes: is there evidence for an optimal distribution?*  
Scandinavian Journal of Medicine & Science in Sports, 16(1), 49–56.  
[🔗 Acessar registro no PubMed](https://pubmed.ncbi.nlm.nih.gov/16430681/)

Estudo que utiliza limiares fisiológicos para delimitar zonas de intensidade no treinamento de endurance.
        """
    )

    st.markdown(
        """
**SEILER, S. (2010).**  
*What is best practice for training intensity and duration distribution in endurance athletes?*  
International Journal of Sports Physiology and Performance, 5(3), 276–291.  
[🔗 Acessar registro no PubMed](https://pubmed.ncbi.nlm.nih.gov/20861519/)

Revisão sobre organização da intensidade, duração e distribuição do treinamento de endurance.
        """
    )

    st.divider()

    st.subheader(
        "Observação sobre os limites de lactato"
    )

    st.info(
        "Valores de lactato acima de 15 mmol/L podem ocorrer "
        "em exercícios máximos ou supramáximos. Portanto, o "
        "simulador não interpreta 9, 11 ou 12 mmol/L como "
        "limites biológicos absolutos. Eles funcionam apenas "
        "como critérios educacionais para interromper este "
        "modelo específico de teste incremental."
    )


# ============================================================
# RODAPÉ
# ============================================================

st.divider()

st.caption(
    "⚠️ Simulador educacional. Os resultados, limiares, "
    "zonas e critérios de interrupção são estimativas "
    "didáticas e não devem ser usados para diagnóstico "
    "ou prescrição individual."
)
