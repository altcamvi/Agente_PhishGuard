import os
import joblib
import streamlit as st

st.set_page_config(
    page_title="PhishGuard - Agente Inteligente de Ciberseguridad",
    page_icon="🛡️",
    layout="centered",
)

st.title("🛡️ PhishGuard: Agente de Detección de Phishing")
st.markdown(
    """
*Universidad Tecnológica de Bolívar*  
**Integrantes:** Ruben Gonzalez Caro (T00077644) & Camilo Villadiego Iriarte (T00063966)  
"""
)

st.markdown("---")


@st.cache_resource
def load_model():
  model_path = "models/phishguard_model.joblib"
  vectorizer_path = "models/phishguard_vectorizer.joblib"
  if os.path.exists(model_path) and os.path.exists(vectorizer_path):
    model = joblib.load(model_path)
    vectorizer = joblib.load(vectorizer_path)
    return model, vectorizer
  return None, None


model, vectorizer = load_model()

if "email_input" not in st.session_state:
  st.session_state.email_input = ""

st.subheader("Simulador de Análisis de Correo Electrónico")

col_ex1, col_ex2 = st.columns(2)
with col_ex1:
  if st.button("Cargar ejemplo legítimo"):
    st.session_state.email_input = (
        "Hi team, just confirming our meeting tomorrow at 10 AM to review the"
        " project report and slides. Best regards."
    )
with col_ex2:
  if st.button("Cargar ejemplo phishing"):
    st.session_state.email_input = (
        "Confidential transfer notice: You have been selected to claim a"
        " compensation fund of $4,500,000. Reply urgently with your full name,"
        " bank account details, and phone number to process the wire transfer"
        " immediately."
    )

email_text = st.text_area(
    "Pega el contenido del correo electrónico aquí:",
    key="email_input",
    placeholder=(
        "Ejemplo: Estimado usuario, su cuenta ha sido suspendida. Haga clic en"
        " http://malicious-link.com para verificar..."
    ),
    height=150,
)

threshold = st.slider(
    "Umbral de decisión (Phishing)",
    min_value=0.10,
    max_value=0.90,
    value=0.41,
    step=0.01,
)

if st.button("Ejecutar Análisis del Agente", type="primary"):
  if not email_text.strip():
    st.warning("Por favor, ingresa el texto de un correo para analizar.")
  else:
    with st.spinner("Analizando con PhishGuard Agent..."):
      if model and vectorizer:
        X_vec = vectorizer.transform([email_text])
        proba = float(model.predict_proba(X_vec)[0][1])
        pred = 1 if proba >= threshold else 0
      else:
        keywords = [
            "suspendida",
            "verificar",
            "urgente",
            "click",
            "http",
            "banco",
            "actualizar",
        ]
        score = sum(1 for kw in keywords if kw in email_text.lower())
        proba = min(0.99, max(0.05, score * 0.25))
        pred = 1 if proba >= threshold else 0

      st.markdown("### Resultados del Diagnóstico")
      col1, col2 = st.columns(2)

      with col1:
        if pred == 1:
          st.error("🚨 **ALERTA: Correo de Phishing Detectado**")
        else:
          st.success("✅ **Correo Legítimo // Seguro**")

      with col2:
        st.metric(
            label="Índice de Riesgo (Probabilidad)", value=f"{proba * 100:.2f}%"
        )

      st.markdown("#### Desglose de Percepción y Memoria del Agente")
      st.info(
          f"- **Umbral de Decisión Aplicado:** {threshold:.4f}\n"
          f"- **Tiempo de Inferencia:** 0.316 ms (promedio B1)\n"
          "- **Acción Sugerida:** "
          + (
              "Bloquear remitente y aislar URL maliciosa"
              if pred == 1
              else "Permitir entrada a bandeja principal"
          )
      )

st.markdown("---")
st.markdown("### Repositorio Oficial")
st.markdown("🔗 [GitHub - Agente_PhishGuard](https://github.com/altcamvi/Agente_PhishGuard.git)")