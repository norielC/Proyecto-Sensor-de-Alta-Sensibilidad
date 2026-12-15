import html
import os

import altair as alt
import mysql.connector
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Centinela Acústico", layout="wide")

VERDE = "#22c55e"
AMBAR = "#eab308"
ROJO = "#ef4444"
MORADO = "#8b5cf6"
LILA = "#a78bfa"
GRIS = "#a1a1aa"

ESTADOS = {
    "calma": (VERDE, "Calma", "Nivel dentro del margen habitual"),
    "moderado": (AMBAR, "Moderado", "Actividad o conversación presente"),
    "alerta": (ROJO, "Ruido excesivo", "Por encima del umbral de tranquilidad"),
}

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

    [data-testid="stAppViewContainer"] {
        background-color: #09090b;
        color: #f4f4f5;
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    [data-testid="stHeader"] {
        background: transparent;
    }

    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 1380px;
    }

    .top-bar {
        display: flex;
        justify-content: space-between;
        align-items: flex-end;
        padding-bottom: 1.25rem;
        margin-bottom: 1.5rem;
        border-bottom: 1px solid #27272a;
        gap: 1rem;
        flex-wrap: wrap;
    }

    .top-bar h1 {
        margin: 0;
        font-size: 1.85rem;
        font-weight: 700;
        letter-spacing: -0.03em;
        color: #fafafa;
        line-height: 1.15;
    }

    .top-bar .subtitulo {
        margin: 0.35rem 0 0 0;
        font-size: 0.92rem;
        color: #a1a1aa;
    }

    .estado-inline {
        display: inline-flex;
        align-items: center;
        gap: 0.55rem;
        padding: 0.45rem 0.85rem;
        border-radius: 6px;
        background: #12111a;
        border: 1px solid #2e2442;
        font-size: 0.88rem;
        font-weight: 500;
    }

    .estado-punto {
        width: 8px;
        height: 8px;
        border-radius: 999px;
        display: inline-block;
    }

    .fila-metricas {
        display: grid;
        grid-template-columns: repeat(4, minmax(0, 1fr));
        border: 1px solid #23222d;
        border-radius: 8px;
        background: #100f17;
        margin-bottom: 1.75rem;
        overflow: hidden;
    }

    @media (max-width: 900px) {
        .fila-metricas {
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }
    }

    .celda-metrica {
        padding: 1rem 1.15rem;
        border-right: 1px solid #23222d;
        border-bottom: 1px solid #23222d;
    }

    .celda-metrica:last-child {
        border-right: none;
    }

    .celda-metrica .rotulo {
        font-size: 0.76rem;
        font-weight: 500;
        color: #a1a1aa;
        margin-bottom: 0.45rem;
    }

    .celda-metrica .dato {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.55rem;
        font-weight: 600;
        letter-spacing: -0.02em;
        color: #fafafa;
        line-height: 1.15;
    }

    .celda-metrica .dato-estado {
        font-family: 'Inter', sans-serif;
        font-size: 1.2rem;
        font-weight: 600;
        line-height: 1.3;
    }

    .celda-metrica .pie-dato {
        font-size: 0.78rem;
        color: #71717a;
        margin-top: 0.35rem;
    }

    .seccion-titulo {
        font-size: 1.1rem;
        font-weight: 600;
        letter-spacing: -0.015em;
        color: #e4e4e7;
        margin: 1.75rem 0 0.75rem 0;
        padding-bottom: 0.45rem;
        border-bottom: 1px solid #1e1d26;
    }

    .panel-controles {
        background: #100f17;
        border: 1px solid #272438;
        border-radius: 8px;
        padding: 1.1rem 1.15rem;
    }

    .panel-controles-titulo {
        font-size: 0.92rem;
        font-weight: 600;
        color: #c4b5fd;
        margin-bottom: 0.85rem;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid #221f33;
    }

    .nota-sync {
        font-size: 0.76rem;
        color: #71717a;
        margin-top: 0.6rem;
        line-height: 1.4;
    }

    [data-testid="stDataFrame"] [role="columnheader"] {
        background-color: #161322 !important;
        color: #d8b4fe !important;
        font-family: 'Inter', sans-serif !important;
        font-size: 0.8rem !important;
        font-weight: 600 !important;
    }

    [data-testid="stDataFrame"] [role="gridcell"] {
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 0.8rem !important;
        color: #e4e4e7 !important;
    }

    .pie-final {
        margin-top: 2rem;
        padding-top: 0.85rem;
        border-top: 1px solid #1e1d26;
        font-size: 0.78rem;
        color: #71717a;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
        gap: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def consultar(sql, params=()):
    con = mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASS", ""),
        database=os.getenv("DB_NAME", "centinela"),
    )
    try:
        cur = con.cursor(dictionary=True)
        cur.execute(sql, params)
        return pd.DataFrame(cur.fetchall())
    finally:
        con.close()


def ancho_completo(funcion, objeto, **kw):
    """width="stretch" en Streamlit nuevo; use_container_width en versiones viejas."""
    try:
        return funcion(objeto, width="stretch", **kw)
    except TypeError:
        return funcion(objeto, use_container_width=True, **kw)


def celda_metrica(rotulo, valor, pie="", color=None, es_estado=False):
    estilo_color = f' style="color:{color}"' if color else ""
    clase_dato = "dato dato-estado" if es_estado else "dato"
    return (
        f'<div class="celda-metrica">'
        f'<div class="rotulo">{html.escape(rotulo)}</div>'
        f'<div class="{clase_dato}"{estilo_color}>{html.escape(str(valor))}</div>'
        f'<div class="pie-dato">{html.escape(pie)}</div>'
        f"</div>"
    )


st.markdown(
    """
    <div class="top-bar">
      <div>
        <h1>Centinela Acústico</h1>
        <p class="subtitulo">Registro histórico de nivel sonoro y eventos registrados</p>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

col_principal, col_controles = st.columns([3.5, 1.15], gap="large")

with col_controles:
    st.markdown(
        '<div class="panel-controles"><div class="panel-controles-titulo">Parámetros</div>',
        unsafe_allow_html=True,
    )
    umbral = st.number_input("Umbral crítico", value=1200, step=50)
    umbral_mod = st.number_input("Umbral moderado", value=300, step=25)
    cantidad = st.slider("Lecturas a consultar", 50, 1000, 200)
    st.markdown(
        '<div class="nota-sync">Actualización automática cada 10 segundos sobre las lecturas recientes.</div></div>',
        unsafe_allow_html=True,
    )


@st.fragment(run_every=10)
def render_contenido():
    df = consultar(
        "SELECT fecha_hora, dispositivo, variable, valor, unidad, estado, "
        "TIMESTAMPDIFF(SECOND, fecha_hora, NOW()) AS hace_seg "
        "FROM lecturas ORDER BY id DESC LIMIT %s",
        (cantidad,),
    )
    if df.empty:
        st.info("Aún no hay lecturas en la base de datos.")
        return

    df["fecha_hora"] = pd.to_datetime(df["fecha_hora"])
    df = df.sort_values("fecha_hora")
    ultimo = df.iloc[-1]

    clave = str(ultimo["estado"]).strip().lower()
    color, titulo, detalle = ESTADOS.get(
        clave, (LILA, str(ultimo["estado"]) or "Sin estado", "Estado reportado por el dispositivo")
    )

    st.markdown(
        f"""
        <div style="margin-bottom: 1rem; display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; flex-wrap: wrap;">
          <div class="estado-inline">
            <span class="estado-punto" style="background:{color};"></span>
            <span style="color:{color};">{html.escape(titulo)}</span>
            <span style="color:#a1a1aa;">· {html.escape(detalle)}</span>
          </div>
          <span style="font-family:'JetBrains Mono',monospace; font-size:0.82rem; color:#a1a1aa;">
            Último registro: {ultimo['valor']:.0f} {html.escape(str(ultimo['unidad'] or ''))}
          </span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    hace = ultimo["hace_seg"]
    if pd.notna(hace) and hace > 60:
        st.warning(
            f"Sin datos nuevos desde hace {int(hace)} s. "
            "Verifica alimentación y conexión de red del dispositivo."
        )

    criticas = int((df["valor"] >= umbral).sum())
    st.markdown(
        f"""
        <div class="fila-metricas">
          {celda_metrica("Último nivel", f"{ultimo['valor']:.0f}", "lectura más reciente")}
          {celda_metrica("Estado", titulo, detalle, color=color, es_estado=True)}
          {celda_metrica("Pico en ventana", f"{df['valor'].max():.0f}", f"media {df['valor'].mean():.0f}")}
          {celda_metrica("Lecturas críticas", criticas, f"sobre {len(df)} registros", color=ROJO if criticas else VERDE)}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="seccion-titulo">Evolución del nivel sonoro</div>', unsafe_allow_html=True)
    ymax = max(float(df["valor"].max()), float(umbral)) * 1.12
    escala = alt.Scale(domain=[0, ymax])

    base = alt.Chart(df).encode(
        x=alt.X(
            "fecha_hora:T",
            title="Hora",
            axis=alt.Axis(
                labelColor="#a1a1aa",
                titleColor="#d4d4d8",
                gridColor="#1d1b28",
                tickColor="#27272a",
            ),
        ),
        y=alt.Y(
            "valor:Q",
            title="Nivel",
            scale=escala,
            axis=alt.Axis(
                labelColor="#a1a1aa",
                titleColor="#d4d4d8",
                gridColor="#1d1b28",
                tickColor="#27272a",
            ),
        ),
        tooltip=[
            alt.Tooltip("fecha_hora:T", title="Fecha y hora", format="%d/%m %H:%M:%S"),
            alt.Tooltip("valor:Q", title="Nivel", format=".0f"),
            alt.Tooltip("estado:N", title="Estado"),
        ],
    )

    area = base.mark_area(
        line={"color": MORADO, "strokeWidth": 2},
        color=alt.Gradient(
            gradient="linear",
            stops=[
                alt.GradientStop(color="rgba(139, 92, 246, 0.02)", offset=0),
                alt.GradientStop(color="rgba(139, 92, 246, 0.32)", offset=1),
            ],
            x1=1, x2=1, y1=1, y2=0,
        ),
    )
    puntos = base.mark_circle(size=55, color=ROJO).transform_filter(
        alt.datum.valor >= umbral
    )
    zona = (
        alt.Chart(pd.DataFrame({"y": [umbral], "y2": [ymax]}))
        .mark_rect(color=ROJO, opacity=0.07)
        .encode(y=alt.Y("y:Q", scale=escala), y2="y2:Q")
    )

    def regla(valor, color_, texto):
        d = pd.DataFrame({"y": [valor], "t": [texto]})
        linea = (
            alt.Chart(d)
            .mark_rule(color=color_, strokeDash=[5, 4], strokeWidth=1.4)
            .encode(y=alt.Y("y:Q", scale=escala))
        )
        etiqueta = (
            alt.Chart(d)
            .mark_text(align="left", dx=6, dy=-7, color=color_, fontSize=11, fontWeight=600)
            .encode(y=alt.Y("y:Q", scale=escala), text="t:N", x=alt.value(0))
        )
        return linea + etiqueta

    grafico = (
        (zona + area + regla(umbral_mod, AMBAR, "Moderado") + regla(umbral, ROJO, "Crítico") + puntos)
        .configure_view(strokeWidth=0, fill="#100f17")
        .configure(background="#100f17")
    )
    ancho_completo(st.altair_chart, grafico.properties(height=340))

    st.markdown('<div class="seccion-titulo">Lecturas almacenadas</div>', unsafe_allow_html=True)
    df_lecturas = df.sort_values("fecha_hora", ascending=False).copy()
    df_lecturas["fecha_hora"] = df_lecturas["fecha_hora"].dt.strftime("%d/%m/%Y %H:%M:%S")
    df_lecturas["valor"] = df_lecturas["valor"].round(2)
    df_lecturas["estado"] = df_lecturas["estado"].fillna("").replace("", "Sin estado")

    tabla_lecturas = df_lecturas[
        ["fecha_hora", "dispositivo", "variable", "valor", "unidad", "estado"]
    ].rename(
        columns={
            "fecha_hora": "Fecha y hora",
            "dispositivo": "Dispositivo",
            "variable": "Variable",
            "valor": "Valor",
            "unidad": "Unidad",
            "estado": "Estado",
        }
    )
    ancho_completo(
        st.dataframe,
        tabla_lecturas,
        hide_index=True,
        column_config={
            "Fecha y hora": st.column_config.TextColumn("Fecha y hora", width="medium"),
            "Dispositivo": st.column_config.TextColumn("Dispositivo", width="medium"),
            "Variable": st.column_config.TextColumn("Variable", width="small"),
            "Valor": st.column_config.NumberColumn("Valor", format="%.2f", width="small"),
            "Unidad": st.column_config.TextColumn("Unidad", width="small"),
            "Estado": st.column_config.TextColumn("Estado", width="small"),
        },
    )

    st.markdown('<div class="seccion-titulo">Bitácora de incidentes</div>', unsafe_allow_html=True)
    ev = consultar(
        "SELECT fecha_hora, dispositivo, nivel_maximo, alerta_enviada, "
        "TIMESTAMPDIFF(SECOND, fecha_hora, NOW()) AS hace_seg "
        "FROM eventos ORDER BY id DESC LIMIT 20"
    )
    if ev.empty:
        st.info("No hay incidentes registrados.")
    else:
        reciente = ev["hace_seg"].min()
        if pd.notna(reciente) and reciente <= 300:
            st.error(f"Incidente de ruido excesivo registrado hace {int(reciente)} s.")
        tabla = ev.drop(columns=["hace_seg"]).copy()
        tabla["fecha_hora"] = pd.to_datetime(tabla["fecha_hora"]).dt.strftime("%d/%m/%Y %H:%M:%S")
        tabla["alerta_enviada"] = tabla["alerta_enviada"].map(
            lambda v: "Enviada" if v else "Pendiente"
        )
        tabla["nivel_maximo"] = tabla["nivel_maximo"].round(0).astype(int)
        tabla.columns = ["Fecha y hora", "Dispositivo", "Nivel máximo", "Alerta"]
        ancho_completo(
            st.dataframe,
            tabla,
            hide_index=True,
            column_config={
                "Fecha y hora": st.column_config.TextColumn("Fecha y hora", width="medium"),
                "Dispositivo": st.column_config.TextColumn("Dispositivo", width="medium"),
                "Nivel máximo": st.column_config.NumberColumn("Nivel máximo", format="%d", width="small"),
                "Alerta": st.column_config.TextColumn("Alerta", width="small"),
            },
        )

    st.markdown(
        f"""
        <div class="pie-final">
          <span>Última lectura: {ultimo["fecha_hora"]:%d/%m/%Y %H:%M:%S}</span>
          <span>Refresco automático cada 10 s</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


with col_principal:
    render_contenido()