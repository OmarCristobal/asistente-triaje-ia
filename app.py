import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
from datetime import datetime, timedelta
from google import genai
from google.genai import types

# ==========================================
# CONFIGURACIÓN DE PÁGINA Y ESTILOS CSS
# ==========================================
st.set_page_config(page_title="MedTriaje AI | Centro de Control", page_icon="🏥", layout="wide")

st.markdown("""
<style>
    /* Tarjetas KPI profesionales */
    div[data-testid="metric-container"] {
        background-color: #ffffff;
        border: 1px solid #e6e9ef;
        padding: 15px 20px;
        border-radius: 10px;
        box-shadow: 0 2px 6px rgba(0, 0, 0, 0.04);
    }
    /* Títulos de sección */
    .section-header {
        font-size: 1.2rem;
        font-weight: 600;
        color: #1f2937;
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

ARCHIVO_CITAS = "citas_registradas.csv"

# Crear archivo si no existe
if not os.path.exists(ARCHIVO_CITAS):
    df_inicial = pd.DataFrame(columns=[
        "Fecha_Registro", "Paciente", "Edad", "Sintomas", 
        "Nivel_Urgencia", "Especialidad", "Cita_Asignada", 
        "Estado_Notificacion", "Estado_Cita"
    ])
    df_inicial.to_csv(ARCHIVO_CITAS, index=False)

# --- BARRA LATERAL ---
st.sidebar.image("https://cdn-icons-png.flaticon.com/512/2966/2966327.png", width=70)
st.sidebar.title("MedTriaje AI")
st.sidebar.caption("Sistema Inteligente de Triaje y RPA")
st.sidebar.divider()
api_key = st.sidebar.text_input("🔑 Gemini API Key", type="password", help="Pega tu clave de Google AI Studio")
st.sidebar.info("Tecnologías integradas:\n- IA Generativa (Gemini)\n- Automatización RPA\n- Docker & CI/CD")

# --- TÍTULO PRINCIPAL ---
st.title("🏥 Centro Inteligente de Triaje y Gestión Médica")
st.markdown("Evaluación automatizada de síntomas con IA, asignación de citas RPA y monitoreo clínico en tiempo real.")

tab1, tab2 = st.tabs(["📝 Registro y Triaje (Paciente)", "📊 Dashboard Clínico (Hospital)"])

# ==========================================
# PESTAÑA 1: FORMULARIO E IA + BOT RPA
# ==========================================
with tab1:
    st.subheader("Ingreso de Paciente")
    
    with st.form("form_triaje", clear_on_submit=False):
        col1, col2 = st.columns(2)
        with col1:
            nombre = st.text_input("Nombre completo del paciente", placeholder="Ej. Juan Pérez")
            edad = st.number_input("Edad", min_value=0, max_value=120, value=30)
        with col2:
            correo = st.text_input("Correo o WhatsApp para notificación", placeholder="Ej. juan@correo.com")
        
        sintomas = st.text_area("Descripción detallada de síntomas", placeholder="Ej. Fiebre de 39°C desde ayer, dolor de cabeza intenso y tos seca.")
        
        boton_enviar = st.form_submit_button("Evaluar con IA y Agendar Cita 🚀", type="primary")

    if boton_enviar:
        if not api_key:
            st.error("⚠️ Por favor, ingresa tu Gemini API Key en el menú lateral izquierdo.")
        elif not nombre or not sintomas:
            st.warning("⚠️ Por favor, completa el nombre y los síntomas del paciente.")
        else:
            with st.spinner("🤖 Analizando síntomas con Gemini IA y ejecutando bot RPA..."):
                try:
                    client = genai.Client(api_key=api_key)
                    
                    prompt_sistema = """
                    Eres un médico experto en triaje de emergencias. Analiza los síntomas del paciente y responde ÚNICAMENTE en formato JSON válido con las siguientes claves exactas:
                    {
                        "nivel_urgencia": "Rojo (Emergencia)", "Amarillo (Urgente)" o "Verde (Consulta General)",
                        "especialidad": "La especialidad médica recomendada (ej. Medicina General, Cardiología, Neumología, Pediatría)",
                        "recomendacion": "Breve recomendación inmediata para el paciente mientras espera",
                        "horas_espera_max": número entero (0 para Rojo, 2 para Amarillo, 24 para Verde)
                    }
                    """
                    
                    respuesta = client.models.generate_content(
                        model="gemini-3.5-flash-lite",
                        contents=f"Paciente de {edad} años. Síntomas: {sintomas}",
                        config=types.GenerateContentConfig(
                            system_instruction=prompt_sistema,
                            response_mime_type="application/json"
                        )
                    )
                    
                    resultado_ia = json.loads(respuesta.text)
                    
                    # AUTOMATIZACIÓN RPA
                    ahora = datetime.now()
                    hora_cita = ahora + timedelta(hours=resultado_ia["horas_espera_max"])
                    cita_formateada = hora_cita.strftime("%d/%m/%Y %H:%M")
                    
                    nueva_fila = pd.DataFrame([{
                        "Fecha_Registro": ahora.strftime("%d/%m/%Y %H:%M"),
                        "Paciente": nombre,
                        "Edad": edad,
                        "Sintomas": sintomas,
                        "Nivel_Urgencia": resultado_ia["nivel_urgencia"],
                        "Especialidad": resultado_ia["especialidad"],
                        "Cita_Asignada": cita_formateada,
                        "Estado_Notificacion": f"Enviado a {correo}" if correo else "Sin contacto",
                        "Estado_Cita": "⏳ Pendiente"
                    }])
                    nueva_fila.to_csv(ARCHIVO_CITAS, mode="a", header=False, index=False)
                    
                    st.success("✅ ¡Evaluación completada y cita agendada automáticamente!")
                    
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Nivel de Urgencia", resultado_ia["nivel_urgencia"])
                    c2.metric("Especialidad Asignada", resultado_ia["especialidad"])
                    c3.metric("Cita Programada", cita_formateada)
                    
                    st.info(f"💡 **Recomendación médica inmediata:** {resultado_ia['recomendacion']}")
                    st.toast(f"📲 Bot RPA: Notificación enviada a {correo}", icon="✅")
                    
                except Exception as e:
                    st.error(f"Ocurrió un error al conectar con la IA: {e}")

# ==========================================
# PESTAÑA 2: DASHBOARD CLÍNICO PROFESIONAL
# ==========================================
with tab2:
    df_citas = pd.read_csv(ARCHIVO_CITAS)
    
    # Compatibilidad con registros antiguos
    if "Estado_Cita" not in df_citas.columns:
        df_citas["Estado_Cita"] = "⏳ Pendiente"
        df_citas.to_csv(ARCHIVO_CITAS, index=False)
    
    if df_citas.empty:
        st.info("📭 Aún no hay pacientes registrados. Ve a la pestaña de Registro para ingresar el primer caso.")
    else:
        # 1. TARJETAS KPI PRINCIPALES
        total_pacientes = len(df_citas)
        pendientes = len(df_citas[df_citas["Estado_Cita"] == "⏳ Pendiente"])
        en_atencion = len(df_citas[df_citas["Estado_Cita"] == "🩺 En Atención"])
        atendidos = len(df_citas[df_citas["Estado_Cita"] == "✅ Atendido"])
        emergencias = len(df_citas[df_citas["Nivel_Urgencia"].str.contains("Rojo", na=False)])
        
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("👥 Total Pacientes", total_pacientes)
        k2.metric("⏳ Pendientes", pendientes)
        k3.metric("🩺 En Atención", en_atencion)
        k4.metric("✅ Atendidos", atendidos)
        k5.metric("🚨 Críticos (Rojo)", emergencias)
        
        st.divider()
        
        # 2. GRÁFICOS INTERACTIVOS CON PLOTLY
        g1, g2 = st.columns(2)
        
        with g1:
            st.markdown('<p class="section-header">Distribución por Nivel de Urgencia</p>', unsafe_allow_html=True)
            conteo_urgencia = df_citas["Nivel_Urgencia"].value_counts().reset_index()
            conteo_urgencia.columns = ["Urgencia", "Cantidad"]
            
            colores_urgencia = {
                "Rojo (Emergencia)": "#EF4444",
                "Amarillo (Urgente)": "#F59E0B",
                "Verde (Consulta General)": "#10B981"
            }
            fig_pie = px.pie(
                conteo_urgencia, 
                names="Urgencia", 
                values="Cantidad", 
                hole=0.45,
                color="Urgencia",
                color_discrete_map=colores_urgencia
            )
            fig_pie.update_layout(margin=dict(t=10, b=10, l=10, r=10), height=300)
            st.plotly_chart(fig_pie, use_container_width=True)
            
        with g2:
            st.markdown('<p class="section-header">Demanda por Especialidad Médica</p>', unsafe_allow_html=True)
            conteo_esp = df_citas["Especialidad"].value_counts().reset_index()
            conteo_esp.columns = ["Especialidad", "Pacientes"]
            
            fig_bar = px.bar(
                conteo_esp, 
                x="Pacientes", 
                y="Especialidad", 
                orientation="h",
                text="Pacientes",
                color_discrete_sequence=["#2563EB"]
            )
            fig_bar.update_layout(
                margin=dict(t=10, b=10, l=10, r=10), 
                height=300,
                yaxis={'categoryorder':'total ascending'}
            )
            st.plotly_chart(fig_bar, use_container_width=True)
            
        st.divider()
        
        # 3. FILTROS Y GESTIÓN DE PACIENTES (SI NO FILTRAS, MUESTRA TODOS)
        st.markdown('<p class="section-header">📋 Gestión de Citas y Pacientes</p>', unsafe_allow_html=True)
        
        f1, f2, f3 = st.columns([2, 2, 2])
        with f1:
            busqueda_nombre = st.text_input("🔍 Buscar paciente por nombre:", placeholder="Escribe un nombre...")
        with f2:
            filtro_estado = st.multiselect(
                "Filtrar por Estado (vacío = todos):",
                options=["⏳ Pendiente", "🩺 En Atención", "✅ Atendido", "❌ Cancelado"]
            )
        with f3:
            filtro_urgencia = st.multiselect(
                "Filtrar por Urgencia (vacío = todos):",
                options=df_citas["Nivel_Urgencia"].dropna().unique().tolist()
            )
            
        # Lógica de filtrado: si no se selecciona nada, se muestran todos
        df_filtrado = df_citas.copy()
        if busqueda_nombre:
            df_filtrado = df_filtrado[df_filtrado["Paciente"].str.contains(busqueda_nombre, case=False, na=False)]
        if filtro_estado:
            df_filtrado = df_filtrado[df_filtrado["Estado_Cita"].isin(filtro_estado)]
        if filtro_urgencia:
            df_filtrado = df_filtrado[df_filtrado["Nivel_Urgencia"].isin(filtro_urgencia)]
            
        st.caption(f"Mostrando **{len(df_filtrado)}** de **{len(df_citas)}** pacientes registrados. Haz clic en la columna **Estado de la Cita** para modificarlo.")
        
        # Tabla interactiva editable
        df_editado = st.data_editor(
            df_filtrado,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Estado_Cita": st.column_config.SelectboxColumn(
                    "Estado de la Cita",
                    help="Selecciona el nuevo estado del paciente",
                    options=["⏳ Pendiente", "🩺 En Atención", "✅ Atendido", "❌ Cancelado"],
                    required=True,
                ),
                "Fecha_Registro": st.column_config.TextColumn("Fecha Registro", width="small"),
                "Edad": st.column_config.NumberColumn("Edad", width="small"),
                "Sintomas": st.column_config.TextColumn("Síntomas", width="medium"),
            },
            disabled=["Fecha_Registro", "Paciente", "Edad", "Sintomas", "Nivel_Urgencia", "Especialidad", "Cita_Asignada", "Estado_Notificacion"]
        )
        
        # Botones de acción: Guardar cambios y Descargar reporte
        b1, b2, _ = st.columns([1.5, 1.5, 4])
        with b1:
            if st.button("💾 Guardar Cambios", type="primary", use_container_width=True):
                df_citas.update(df_editado)
                df_citas.to_csv(ARCHIVO_CITAS, index=False)
                st.success("✅ ¡Cambios guardados en la base de datos!")
                st.rerun()
        with b2:
            csv_descarga = df_filtrado.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="📥 Exportar Reporte CSV",
                data=csv_descarga,
                file_name=f"reporte_triaje_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
                use_container_width=True
            )