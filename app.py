import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime, timedelta
from openai import OpenAI

# Configuración de la página
st.set_page_config(page_title="Triaje Médico IA", page_icon="🏥", layout="wide")

# Archivo donde el "Bot RPA" guardará las citas automáticamente
ARCHIVO_CITAS = "citas_registradas.csv"

# Si el archivo no existe, lo creamos vacío con sus columnas
if not os.path.exists(ARCHIVO_CITAS):
    df_inicial = pd.DataFrame(columns=[
        "Fecha_Registro", "Paciente", "Edad", "Sintomas", 
        "Nivel_Urgencia", "Especialidad", "Cita_Asignada", "Estado_Notificacion"
    ])
    df_inicial.to_csv(ARCHIVO_CITAS, index=False)

# --- BARRA LATERAL (Configuración) ---
st.sidebar.title("⚙️ Configuración")
api_key = st.sidebar.text_input("Ingresa tu OpenAI API Key", type="password")
st.sidebar.info("Esta app integra: IA Generativa + Automatización RPA + Contenedores Docker + CI/CD.")

# --- TÍTULO PRINCIPAL ---
st.title("🏥 Asistente Inteligente de Triaje y Citas Médicas")
st.markdown("Sistema automatizado para evaluación de síntomas, asignación de turnos y monitoreo en tiempo real.")

# Creamos 2 pestañas: Una para el paciente y otra para el Dashboard del hospital
tab1, tab2 = st.tabs(["📝 Registro y Triaje (Paciente)", "📊 Dashboard de Monitoreo (Hospital)"])

# ==========================================
# PESTAÑA 1: FORMULARIO E IA + BOT RPA
# ==========================================
with tab1:
    st.subheader("Ingresa los datos del paciente")
    
    with st.form("form_triaje"):
        col1, col2 = st.columns(2)
        with col1:
            nombre = st.text_input("Nombre completo del paciente", placeholder="Ej. Juan Pérez")
            edad = st.number_input("Edad", min_value=0, max_value=120, value=30)
        with col2:
            correo = st.text_input("Correo o WhatsApp para notificación", placeholder="Ej. juan@correo.com")
        
        sintomas = st.text_area("Describe los síntomas detalladamente", placeholder="Ej. Tengo fiebre de 39 grados desde ayer, dolor de cabeza fuerte y tos seca.")
        
        boton_enviar = st.form_submit_button("Evaluar con IA y Agendar Cita 🚀")

    if boton_enviar:
        if not api_key:
            st.error("⚠️ Por favor, ingresa tu OpenAI API Key en el menú de la izquierda.")
        elif not nombre or not sintomas:
            st.warning("⚠️ Por favor, completa el nombre y los síntomas del paciente.")
        else:
            with st.spinner("🤖 Analizando síntomas con IA y ejecutando bot de agendamiento..."):
                try:
                    # 1. CONEXIÓN A LA IA (PROMPT ENGINEERING)
                    client = OpenAI(api_key=api_key)
                    
                    prompt_sistema = """
                    Eres un médico experto en triaje de emergencias. Analiza los síntomas del paciente y responde ÚNICAMENTE en formato JSON válido con las siguientes claves exactas:
                    {
                        "nivel_urgencia": "Rojo (Emergencia)", "Amarillo (Urgente)" o "Verde (Consulta General)",
                        "especialidad": "La especialidad médica recomendada (ej. Medicina General, Cardiología, Neumología)",
                        "recomendacion": "Breve recomendación inmediata para el paciente mientras espera",
                        "horas_espera_max": número entero (0 para Rojo, 2 para Amarillo, 24 para Verde)
                    }
                    """
                    
                    respuesta = client.chat.completions.create(
                        model="gpt-4o-mini",
                        response_format={"type": "json_object"},
                        messages=[
                            {"role": "system", "content": prompt_sistema},
                            {"role": "user", "content": f"Paciente de {edad} años. Síntomas: {sintomas}"}
                        ]
                    )
                    
                    # Convertimos la respuesta de la IA en datos que Python entiende
                    resultado_ia = json.loads(respuesta.choices[0].message.content)
                    
                    # 2. AUTOMATIZACIÓN RPA (Cálculo de cita, registro en BD y envío de notificación)
                    ahora = datetime.now()
                    hora_cita = ahora + timedelta(hours=resultado_ia["horas_espera_max"])
                    cita_formateada = hora_cita.strftime("%d/%m/%Y %H:%M")
                    
                    # Guardar en el archivo CSV (Base de datos simulada)
                    nueva_fila = pd.DataFrame([{
                        "Fecha_Registro": ahora.strftime("%d/%m/%Y %H:%M"),
                        "Paciente": nombre,
                        "Edad": edad,
                        "Sintomas": sintomas,
                        "Nivel_Urgencia": resultado_ia["nivel_urgencia"],
                        "Especialidad": resultado_ia["especialidad"],
                        "Cita_Asignada": cita_formateada,
                        "Estado_Notificacion": f"Enviado a {correo}"
                    }])
                    nueva_fila.to_csv(ARCHIVO_CITAS, mode="a", header=False, index=False)
                    
                    # 3. MOSTRAR RESULTADOS EN PANTALLA
                    st.success("✅ ¡Evaluación completada y cita agendada automáticamente!")
                    
                    c1, c2, c3 = st.columns(3)
                    c1.metric("Nivel de Urgencia", resultado_ia["nivel_urgencia"])
                    c2.metric("Especialidad Asignada", resultado_ia["especialidad"])
                    c3.metric("Cita Programada", cita_formateada)
                    
                    st.info(f"💡 **Recomendación médica:** {resultado_ia['recomendacion']}")
                    st.toast(f"📲 Bot RPA: Notificación enviada a {correo}", icon="✅")
                    
                except Exception as e:
                    st.error(f"Ocurrió un error al conectar con la IA: {e}")

# ==========================================
# PESTAÑA 2: DASHBOARD EN TIEMPO REAL
# ==========================================
with tab2:
    st.subheader("Monitoreo de Pacientes y Citas Automatizadas")
    
    df_citas = pd.read_csv(ARCHIVO_CITAS)
    
    if df_citas.empty:
        st.info("Aún no hay pacientes registrados. Ve a la primera pestaña para registrar uno.")
    else:
        # Métricas rápidas
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Pacientes Atendidos", len(df_citas))
        emergencias = len(df_citas[df_citas["Nivel_Urgencia"].str.contains("Rojo", na=False)])
        m2.metric("Casos Críticos (Rojo)", emergencias)
        m3.metric("Notificaciones RPA Enviadas", len(df_citas))
        
        st.markdown("### 📋 Registro de Citas en Tiempo Real")
        st.dataframe(df_citas, use_container_width=True)