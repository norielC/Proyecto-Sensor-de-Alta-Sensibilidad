import html
import os

import altair as alt
import mysql.connector
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="Centinela Acústico", layout="wide")

VERDE = "#34d399"
AMBAR = "#fbbf24"
ROJO = "#f87171"
MORADO = "#a855f7"
LILA = "#c084fc"
GRIS = "#9ca3af"

ESTADOS = {
    "calma": (VERDE, "Calma", "Ambiente silencioso dentro del rango esperado"),
    "moderado": (AMBAR, "Moderado", "Actividad o conversación perceptible"),
    "alerta": (ROJO, "Ruido excesivo", "Supera el umbral de tranquilidad"),
}

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    html, body, [data-testid="stAppViewContainer"] {
        background-color: #0b0a10;
        color: #f3effb;
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    [data-testid="stHeader"] {
        background-color: rgba(11, 10, 16, 0.85);
    }

    [data-testid="stSidebar"] {
        background-color: #110e1a;
        border-right: 1px solid rgba(168, 85, 247, 0.18);
    }

    h2, .stSubheader {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 600 !important;
        font-size: 1.35rem !important;
        letter-spacing: -0.015em;
        color: #f5f2fc !important;
        margin-top: 1.6rem !important;
        margin-bottom: 0.7rem !important;
    }

    .encabezado {
        padding: 4px 0 18px 0;
        border-bottom: 1px solid rgba(168, 85, 247, 0.22);
        margin-bottom: 20px;
    }

    .encabezado .kicker {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #c084fc;
        margin-bottom: 4px;
    }

    .encabezado h1 {
        margin: 0;
        font-size: 2.35rem;
        font-weight: 700;
        letter-spacing: -0.025em;
        line-height: 1.15;
        color: #faf7ff;
    }

    .encabezado p {
        margin: 6px 0 0 0;
        font-size: 1rem;
        color: #b4acc7;
    }

    .banner-estado {
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 18px;
        background: #141021;
        border: 1px solid rgba(168, 85, 247, 0.24);
    }

    .banner-estado .etiqueta-estado {
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.07em;
        color: #a89ec0;
    }

    .banner-estado .titulo-estado {
        font-size: 1.55rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        line-height: 1.2;
        margin-top: 2px;
    }

    .banner-estado .sub-estado {
        font-size: 0.94rem;
        color: #c8c0dc;
        margin-top: 3px;
    }

    .tarjeta-metrica {
        border-radius: 12px;
        padding: 16px 18px;
        background: #130f1f;
        border: 1px solid rgba(168, 85, 247, 0.20);
        height: 100%;
    }

    .tarjeta-metrica .nombre {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #aba1c4;
    }

    .tarjeta-metrica .cifra {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.95rem;
        font-weight: 600;
        line-height: 1.2;
        margin-top: 6px;
        color: #faf7ff;
    }

    .tarjeta-metrica .cifra-texto {
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 1.45rem;
        font-weight: 700;
        line-height: 1.25;
        margin-top: 8px;
    }

    .tarjeta-metrica .subtexto {
        font-size: 0.82rem;
        color: #968cac;
        margin-top: 6px;
    }

    [data-testid="stDataFrame"] {
        border: 1px solid rgba(168, 85, 247, 0.24);
        border-radius: 12px;
        overflow: hidden;
        background-color: #120e1d;
    }

    [data-testid="stDataFrame"] [role="columnheader"] {
        background-color: #1d1530 !important;
        color: #e9d5ff !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-size: 0.86rem !important;
        font-weight: 600 !important;
    }

    [data-testid="stDataFrame"] [role="gridcell"] {
        font-family: 'JetBrains Mono', monospace !important;
        font-size: 0.84rem !important;
        color: #efeaf9 !important;
        padding-top: 8px !important;
        padding-bottom: 8px !important;
    }

    .pie-pagina {
        color: #8f85a8;
        font-size: 0.8rem;
        text-align: right;
        margin-top: 18px;
        padding-top: 10px;
        border-top: 1px solid rgba(168, 85, 247, 0.14);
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


def tarjeta(etiqueta, valor, nota="", color=None, es_texto=False):
    estilo = f' style="color:{color}"' if color else ""
    clase_valor = "cifra-texto" if es_texto else "cifra"
    return (
        f'<div class="tarjeta-metrica">'
        f'<div class="nombre">{html.escape(etiqueta)}</div>'
        f'<div class="{clase_valor}"{estilo}>{html.escape(str(valor))}</div>'
        f'<div class="subtexto">{html.escape(nota)}</div>'
        f"</div>"
    )


# ---------------- Barra lateral ----------------
st.sidebar.header("Configuración")
umbral = st.sidebar.number_input("Umbral crítico (misma escala del sensor)", value=1200)
umbral_mod = st.sidebar.number_input("Umbral moderado", value=300)
cantidad = st.sidebar.slider("Lecturas a mostrar", 50, 1000, 200)
st.sidebar.caption("El panel se actualiza automáticamente cada 10 segundos.")

# ---------------- Encabezado ----------------
st.markdown(
    """
    <div class="encabezado">
      <div class="kicker">Monitoreo acústico</div>
      <h1>Centinela Acústico</h1>
      <p>Registro continuo y consulta histórica del nivel de sonido</p>
    </div>
    """,
    unsafe_allow_html=True,
)


@st.fragment(run_every=10)
def panel():
    df = consultar(
        "SELECT fecha_hora, dispositivo, variable, valor, unidad, estado, "
        "TIMESTAMPDIFF(SECOND, fecha_hora, NOW()) AS hace_seg "
        "FROM lecturas ORDER BY id DESC LIMIT %s",
        (cantidad,),
    )
    if df.empty:
        st.info("Aún no hay lecturas registradas en la base de datos.")
        return

    df["fecha_hora"] = pd.to_datetime(df["fecha_hora"])
    df = df.sort_values("fecha_hora")
    ultimo = df.iloc[-1]

    # ----- Banner de estado actual -----
    clave = str(ultimo["estado"]).strip().lower()
    color, titulo, detalle = ESTADOS.get(
        clave, (LILA, str(ultimo["estado"]) or "Sin estado", "Estado reportado por el nodo")
    )
    st.markdown(
        f"""
        <div class="banner-estado" style="border-left: 5px solid {color}; background: linear-gradient(90deg, {color}14 0%, #141021 45%);">
          <div class="etiqueta-estado">Estado actual</div>
          <div class="titulo-estado" style="color:{color}">{html.escape(titulo)}</div>
          <div class="sub-estado">{html.escape(detalle)} · Nivel actual: {ultimo['valor']:.0f}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    hace = ultimo["hace_seg"]
    if pd.notna(hace) and hace > 60:
        st.warning(
            f"No llegan lecturas desde hace {int(hace)} s. "
            "Revisa que el dispositivo esté encendido y conectado al WiFi."
        )

    # ----- Tarjetas -----
    criticas = int((df["valor"] >= umbral).sum())
    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(
        tarjeta("Último nivel", f"{ultimo['valor']:.0f}", "unidades adc"),
        unsafe_allow_html=True,
    )
    c2.markdown(
        tarjeta("Estado actual", titulo, detalle, color, es_texto=True),
        unsafe_allow_html=True,
    )
    c3.markdown(
        tarjeta(
            "Máximo mostrado",
            f"{df['valor'].max():.0f}",
            f"promedio {df['valor'].mean():.0f}",
        ),
        unsafe_allow_html=True,
    )
    c4.markdown(
        tarjeta(
            "Lecturas críticas",
            criticas,
            f"de {len(df)} mostradas",
            ROJO if criticas else VERDE,
        ),
        unsafe_allow_html=True,
    )

    # ----- Gráfico histórico -----
    st.subheader("Histórico del nivel de sonido")
    ymax = max(float(df["valor"].max()), float(umbral)) * 1.12
    escala = alt.Scale(domain=[0, ymax])

    base = alt.Chart(df).encode(
        x=alt.X(
            "fecha_hora:T",
            title="Fecha y hora",
            axis=alt.Axis(labelColor="#b4acc7", titleColor="#d8d0ec", gridColor="rgba(168,85,247,0.12)"),
        ),
        y=alt.Y(
            "valor:Q",
            title="Nivel de sonido (adc)",
            scale=escala,
            axis=alt.Axis(labelColor="#b4acc7", titleColor="#d8d0ec", gridColor="rgba(168,85,247,0.12)"),
        ),
        tooltip=[
            alt.Tooltip("fecha_hora:T", title="Hora", format="%d/%m %H:%M:%S"),
            alt.Tooltip("valor:Q", title="Nivel", format=".0f"),
            alt.Tooltip("estado:N", title="Estado"),
        ],
    )
    area = base.mark_area(
        line={"color": MORADO, "strokeWidth": 2.2},
        color=alt.Gradient(
            gradient="linear",
            stops=[
                alt.GradientStop(color="rgba(168,85,247,0.03)", offset=0),
                alt.GradientStop(color="rgba(168,85,247,0.42)", offset=1),
            ],
            x1=1, x2=1, y1=1, y2=0,
        ),
    )
    puntos = base.mark_circle(size=70, color=ROJO).transform_filter(
        alt.datum.valor >= umbral
    )
    zona = (
        alt.Chart(pd.DataFrame({"y": [umbral], "y2": [ymax]}))
        .mark_rect(color=ROJO, opacity=0.09)
        .encode(y=alt.Y("y:Q", scale=escala), y2="y2:Q")
    )

    def regla(valor, color_, texto):
        d = pd.DataFrame({"y": [valor], "t": [texto]})
        linea = (
            alt.Chart(d)
            .mark_rule(color=color_, strokeDash=[6, 4], strokeWidth=1.5)
            .encode(y=alt.Y("y:Q", scale=escala))
        )
        etiqueta = (
            alt.Chart(d)
            .mark_text(align="left", dx=6, dy=-8, color=color_, fontWeight="bold")
            .encode(y=alt.Y("y:Q", scale=escala), text="t:N", x=alt.value(0))
        )
        return linea + etiqueta

    grafico = (
        (zona + area + regla(umbral_mod, AMBAR, "Moderado") + regla(umbral, ROJO, "Crítico") + puntos)
        .configure_view(strokeWidth=0, fill="#120e1d")
        .configure(background="#120e1d")
    )
    ancho_completo(st.altair_chart, grafico.properties(height=360))

    # ----- Tabla de lecturas almacenadas -----
    st.subheader("Lecturas almacenadas en base de datos")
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

    # ----- Bitácora -----
    st.subheader("Bitácora de incidentes")
    ev = consultar(
        "SELECT fecha_hora, dispositivo, nivel_maximo, alerta_enviada, "
        "TIMESTAMPDIFF(SECOND, fecha_hora, NOW()) AS hace_seg "
        "FROM eventos ORDER BY id DESC LIMIT 20"
    )
    if ev.empty:
        st.success("Sin incidentes registrados.")
    else:
        reciente = ev["hace_seg"].min()
        if pd.notna(reciente) and reciente <= 300:
            st.error(f"Incidente de ruido excesivo hace {int(reciente)} s.")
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
        f'<div class="pie-pagina">Última lectura: {ultimo["fecha_hora"]:%d/%m/%Y %H:%M:%S}'
        " · actualización automática cada 10 s</div>",
        unsafe_allow_html=True,
    )


panel()