import streamlit as st
import pandas as pd
from datetime import datetime

# Configuração da página do Streamlit
st.set_page_config(page_title="Gestão de Emendas Críticas", layout="wide")

st.title("🚨 Monitoramento e Gestão de Emendas Críticas")
st.markdown("Acompanhamento de prazos, vigências e atividades das emendas parlamentares.")

# Link da sua planilha do Google Sheets
SHEET_ID = "1c4hhysdJhD-bYbGUu4dCU15AN5ABnbtv241p3BhtWjM"
GID = "2092796728"
URL = f"https://docs.google.com/spreadsheets/d/{SHEET_ID}/export?format=csv&gid={GID}"

@st.cache_data(ttl=60)
def carregar_dados():
    df = pd.read_csv(URL)
    return df

try:
    df = carregar_dados()
    hoje = pd.to_datetime(datetime.now().date())

    # Normalizar nomes das colunas
    df.columns = df.columns.str.strip()

    coluna_prazo = 'PRAZO'
    coluna_vigencia = 'FIM DE VIGÊNCIA' if 'FIM DE VIGÊNCIA' in df.columns else 'PRAZO'

    df[coluna_prazo] = pd.to_datetime(df[coluna_prazo], errors='coerce', dayfirst=True)
    if 'FIM DE VIGÊNCIA' in df.columns:
        df['FIM DE VIGÊNCIA'] = pd.to_datetime(df['FIM DE VIGÊNCIA'], errors='coerce', dayfirst=True)

    # Lógica de Criticidade (Prazo estourado OU Vigência < 180 dias)
    def classificar_criticidade(row):
        d_p = (row[coluna_prazo] - hoje).days if pd.notnull(row[coluna_prazo]) else 999
        d_v = (row[coluna_vigencia] - hoje).days if pd.notnull(row[coluna_vigencia]) else 999
        
        if d_p < 0 or d_v < 180:
            return "🚨 CRÍTICA"
        elif d_v < 240:
            return "⚠️ ATENÇÃO"
        return "✅ EM DIA"

    df['CLASSIFICAÇÃO'] = df.apply(classificar_criticidade, axis=1)

    # Indicadores Topo (KPIs)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total de Emendas", len(df))
    c2.metric("🚨 Emendas Críticas", len(df[df['CLASSIFICAÇÃO'] == "🚨 CRÍTICA"]))
    c3.metric("⚠️ Em Alerta", len(df[df['CLASSIFICAÇÃO'] == "⚠️ ATENÇÃO"]))
    c4.metric("✅ Em Dia", len(df[df['CLASSIFICAÇÃO'] == "✅ EM DIA"]))

    st.divider()

    # Filtros na Barra Lateral
    st.sidebar.header("🔍 Filtros do Painel")
    
    if 'STATUS' in df.columns:
        status_opcoes = ["Todos"] + list(df['STATUS'].dropna().unique())
        status_selecionado = st.sidebar.selectbox("Filtrar por Status", status_opcoes)
    else:
        status_selecionado = "Todos"
    
    criticidade_opcoes = ["Todas", "🚨 CRÍTICA", "⚠️ ATENÇÃO", "✅ EM DIA"]
    criticidade_selecionada = st.sidebar.selectbox("Filtrar por Nível de Criticidade", criticidade_opcoes)

    # Aplicação de Filtros
    df_filtrado = df.copy()
    if status_selecionado != "Todos" and 'STATUS' in df.columns:
        df_filtrado = df_filtrado[df_filtrado['STATUS'] == status_selecionado]
    if criticidade_selecionada != "Todas":
        df_filtrado = df_filtrado[df_filtrado['CLASSIFICAÇÃO'] == criticidade_selecionada]

    # Exibição da Tabela
    st.subheader(f"Exibindo {len(df_filtrado)} emenda(s)")
    st.dataframe(
        df_filtrado.style.map(
            lambda v: 'background-color: #ffcccc; color: #990000; font-weight: bold;' if v == "🚨 CRÍTICA" else '',
            subset=['CLASSIFICAÇÃO']
        ),
        use_container_width=True
    )

except Exception as e:
    st.error(f"Erro ao carregar os dados da planilha. Detalhes: {e}")
